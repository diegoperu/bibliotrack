"""Client per il catalogo OPAC SBN (gateway JSON dell'app mobile ICCU).

Sostituisce isbnlib-sbn, che interrogava un URL dismesso (404).
Il gateway non è documentato pubblicamente: ogni campo della risposta è
trattato come opzionale e di tipo non garantito.
"""
import logging
import re
from typing import Optional

import httpx

logger = logging.getLogger("bibliotrack.isbn")

SBN_SEARCH = "https://opac.sbn.it/opacmobilegw/search.json"
SBN_FULL   = "https://opac.sbn.it/opacmobilegw/full.json"

# Codici MARC, gli stessi restituiti da Open Library
_LANGUAGES = {
    "ITALIANO": "ita",
    "INGLESE":  "eng",
    "FRANCESE": "fre",
    "TEDESCO":  "ger",
    "SPAGNOLO": "spa",
}

# SBN racchiude l'articolo iniziale tra caratteri di controllo (\x88Il \x89pacco)
_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f-\x9f]")


def _text(value: object) -> str:
    """Stringa ripulita; vuota se il campo manca o non è testo."""
    if not isinstance(value, str):
        return ""
    return re.sub(r"\s+", " ", _CONTROL_CHARS.sub("", value)).strip()


def _split_title(raw: str) -> tuple[str, str]:
    """Separa titolo e responsabilità: 'Il pacco / Sebastian Fitzek ; trad…'."""
    title, _, responsibility = raw.partition(" / ")
    title = title.strip(" ;,").replace(" : ", ": ")
    first_responsible = responsibility.split(";")[0].strip(" *,.")
    return title, first_responsible


def _split_publication(raw: str) -> tuple[Optional[str], Optional[int]]:
    """Estrae editore e anno da '[Milano] : Nord, ©2026'."""
    _, _, after_place = raw.partition(":")
    # L'anno è nell'ultimo segmento dopo la virgola: può essere '©2026', 'c2014', '[2014]'
    publisher, _, date = after_place.rpartition(",")
    if not re.search(r"\d", date):
        publisher, date = after_place, ""
    publisher = publisher.split(";")[0].strip(" ,[]")
    year = re.search(r"(?<!\d)(\d{4})(?!\d)", date or raw)
    return publisher or None, int(year.group(1)) if year else None


def _clean_name(raw: str) -> str:
    """Toglie ruolo e date: '[Autore]  Eco, Umberto <1932-2016>' → 'Eco, Umberto'."""
    return re.sub(r"^\[[^\]]*\]|<[^>]*>", "", raw).strip()


def _authors(record: dict, fallback: str) -> list[str]:
    candidates = [_text(record.get("autorePrincipale"))]
    names = record.get("nomi")
    if isinstance(names, list):
        candidates += [n for n in map(_text, names) if n.startswith("[Autore]")]
    cleaned = [_clean_name(c) for c in candidates]
    unique = list(dict.fromkeys(c for c in cleaned if c))
    return unique or ([fallback] if fallback else [])


def _pages(raw: str) -> Optional[int]:
    match = re.search(r"(\d{1,5})\]?\s*p\b", raw)
    return int(match.group(1)) if match else None


def _genre(raw: str) -> Optional[str]:
    """'839.738 (23.) NARRATIVA SVEDESE. 2000-' → 'Narrativa svedese'."""
    label = re.sub(r"^[\d.]+\s*(\([^)]*\))?\s*", "", raw)
    label = re.sub(r"[.,]\s*\d{4}.*$", "", label).strip(" .,")
    return label.capitalize() or None


def parse_sbn_record(record: dict, isbn: str) -> Optional[dict]:
    """Converte un record SBN (breve o completo) nel formato interno."""
    title, responsible = _split_title(_text(record.get("titolo")))
    if not title:
        return None
    authors = _authors(record, responsible)
    publisher, year = _split_publication(_text(record.get("pubblicazione")))
    return {
        "title":       title,
        "author":      ", ".join(authors),
        "authors":     authors,
        "publisher":   publisher,
        "year":        year,
        "language":    _LANGUAGES.get(_text(record.get("linguaPubblicazione")).upper()),
        "description": None,
        "pages":       _pages(_text(record.get("descrizioneFisica"))),
        "cover_url":   None,
        "genre":       _genre(_text(record.get("classificazioneDewey"))),
        "isbn":        isbn,
        "source":      "sbn",
    }


async def _get_json(client: httpx.AsyncClient, url: str, params: dict) -> dict:
    resp = await client.get(url, params=params)
    resp.raise_for_status()
    data = resp.json()
    if not isinstance(data, dict):
        raise ValueError("unexpected SBN response shape")
    return data


def _pick_record(records: object) -> Optional[dict]:
    """Un ISBN può avere più record (ristampe, schede povere): preferisce quello con autore."""
    if not isinstance(records, list):
        return None
    valid = [r for r in records if isinstance(r, dict) and _text(r.get("titolo"))]
    return next((r for r in valid if _text(r.get("autorePrincipale"))), valid[0] if valid else None)


async def lookup_sbn(isbn: str, client: httpx.AsyncClient) -> Optional[dict]:
    """Cerca l'ISBN in SBN. None se assente; solleva se il servizio non risponde."""
    found = await _get_json(client, SBN_SEARCH, {"isbn": isbn})
    brief = _pick_record(found.get("briefRecords"))
    if brief is None:
        return None

    record = brief
    record_id = _text(brief.get("codiceIdentificativo")).replace("\\", "")
    if re.fullmatch(r"[A-Z0-9]{5,30}", record_id):
        try:
            record = {**brief, **await _get_json(client, SBN_FULL, {"bid": record_id})}
        except (httpx.HTTPError, ValueError) as exc:
            # La scheda breve basta per importare: mancano solo pagine, lingua e genere
            logger.warning("isbn_lookup sbn full record unavailable isbn=%s: %s", isbn, exc)
    return parse_sbn_record(record, isbn)
