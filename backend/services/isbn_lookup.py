import logging
import re
import time
from typing import Awaitable, Callable, Optional

import httpx

from config import settings
from services.sbn_client import lookup_sbn

logger = logging.getLogger("bibliotrack.isbn")

OPENLIBRARY_API    = "https://openlibrary.org/api/books"
OPENLIBRARY_SEARCH = "https://openlibrary.org/search.json"
OPENLIBRARY_COVER  = "https://covers.openlibrary.org/b/isbn/{isbn}-L.jpg"
GOOGLE_BOOKS_API   = "https://www.googleapis.com/books/v1/volumes"
# SBN perde sporadicamente una connessione: meglio rinunciare presto e ritentare
TIMEOUT = httpx.Timeout(12.0, connect=4.0)
CONNECT_RETRIES = 1

# Google usa ISO 639-1, SBN e Open Library codici MARC: senza conversione
# il filtro lingua della libreria mostrerebbe "it" e "ita" come lingue diverse
_GOOGLE_LANGUAGES = {"it": "ita", "en": "eng", "fr": "fre", "de": "ger", "es": "spa"}


class SourcesUnavailableError(Exception):
    """Nessun risultato, ma almeno una fonte era in errore: il libro potrebbe esistere."""


def normalize_isbn(isbn: str) -> str:
    return re.sub(r"[\s\-]", "", isbn).strip()


def is_valid_isbn(isbn: str) -> bool:
    return bool(re.match(r"^\d{10}$|^\d{13}$", isbn))


def _is_italian_isbn(isbn: str) -> bool:
    """Detect Italian publisher ISBNs (978-88-*, 979-12-*, ISBN-10 88-*)."""
    clean = isbn.replace("-", "").replace(" ", "")
    if len(clean) == 13:
        return clean.startswith("97888") or clean.startswith("97912")
    if len(clean) == 10:
        return clean.startswith("88")
    return False


def _extract_year(date_str: str) -> Optional[int]:
    if not date_str:
        return None
    m = re.search(r"\b(\d{4})\b", date_str)
    return int(m.group(1)) if m else None


def _parse_openlibrary(data: dict) -> dict:
    authors = [a.get("name", "") for a in data.get("authors", [])]

    publishers = data.get("publishers", [])
    publisher = publishers[0].get("name") if publishers else None

    languages = data.get("languages", [])
    language = languages[0].get("key", "").split("/")[-1] if languages else None

    cover = data.get("cover", {})
    cover_url = cover.get("large") or cover.get("medium") or cover.get("small")

    subjects = data.get("subjects", [])
    if subjects:
        first = subjects[0]
        genre = first.get("name") if isinstance(first, dict) else first
    else:
        genre = None

    description = data.get("notes") or data.get("description") or None
    if isinstance(description, dict):
        description = description.get("value")

    return {
        "title":     data.get("title", ""),
        "author":    ", ".join(authors) if authors else "",
        "authors":   authors,
        "publisher": publisher,
        "year":      _extract_year(data.get("publish_date", "")),
        "language":  language,
        "description": description,
        "pages":     data.get("number_of_pages"),
        "cover_url": cover_url,
        "genre":     genre,
    }


def _parse_openlibrary_search(doc: dict) -> dict:
    author_names = doc.get("author_name", [])
    publishers   = doc.get("publisher", [])
    languages    = doc.get("language", [])
    subjects     = doc.get("subject", [])

    cover_url = None
    if doc.get("cover_edition_key"):
        cover_url = f"https://covers.openlibrary.org/b/olid/{doc['cover_edition_key']}-L.jpg"

    return {
        "title":     doc.get("title", ""),
        "author":    ", ".join(author_names) if author_names else "",
        "authors":   author_names,
        "publisher": publishers[0] if publishers else None,
        "year":      doc.get("first_publish_year"),
        "language":  languages[0] if languages else None,
        "description": None,
        "pages":     doc.get("number_of_pages_median"),
        "cover_url": cover_url,
        "genre":     subjects[0] if subjects else None,
    }


def _parse_google_books(info: dict) -> dict:
    authors    = info.get("authors", [])
    images     = info.get("imageLinks", {})
    cover_url  = images.get("extraLarge") or images.get("large") or images.get("thumbnail")
    if cover_url:
        # Google restituisce link http, bloccati dalla CSP (img-src https:)
        cover_url = re.sub(r"^http://", "https://", cover_url)
    categories = info.get("categories", [])

    return {
        "title":     info.get("title", ""),
        "author":    ", ".join(authors) if authors else "",
        "authors":   authors,
        "publisher": info.get("publisher"),
        "year":      _extract_year(info.get("publishedDate", "")),
        "language":  _GOOGLE_LANGUAGES.get(info.get("language"), info.get("language")),
        "description": info.get("description"),
        "pages":     info.get("pageCount"),
        "cover_url": cover_url,
        "genre":     categories[0] if categories else None,
    }


def _matches_isbn(info: dict, isbn: str) -> bool:
    """La ricerca Google è approssimata: scarta i volumi che dichiarano altri ISBN."""
    identifiers = {
        i.get("identifier") for i in info.get("industryIdentifiers", [])
        if i.get("type") in ("ISBN_10", "ISBN_13")
    }
    return not identifiers or isbn in identifiers


async def _lookup_openlibrary(isbn: str, client: httpx.AsyncClient) -> Optional[dict]:
    resp = await client.get(
        OPENLIBRARY_API,
        params={"bibkeys": f"ISBN:{isbn}", "jscmd": "data", "format": "json"},
    )
    resp.raise_for_status()
    record = resp.json().get(f"ISBN:{isbn}")
    if not record:
        return None
    return {**_parse_openlibrary(record), "isbn": isbn, "source": "openlibrary"}


async def _lookup_openlibrary_search(isbn: str, client: httpx.AsyncClient) -> Optional[dict]:
    resp = await client.get(OPENLIBRARY_SEARCH, params={"isbn": isbn, "limit": 1})
    resp.raise_for_status()
    docs = resp.json().get("docs", [])
    if not docs:
        return None
    return {**_parse_openlibrary_search(docs[0]), "isbn": isbn, "source": "openlibrary_search"}


async def _lookup_google_books(isbn: str, client: httpx.AsyncClient) -> Optional[dict]:
    resp = await client.get(
        GOOGLE_BOOKS_API,
        params={"q": f"isbn:{isbn}"},
        # Chiave nell'header e non in query string: httpx logga gli URL completi.
        # Niente redirect: l'header verrebbe inoltrato anche ad altri host.
        headers={"X-Goog-Api-Key": settings.GOOGLE_BOOKS_API_KEY.get_secret_value()},
        follow_redirects=False,
    )
    resp.raise_for_status()
    for item in resp.json().get("items", []):
        info = item.get("volumeInfo", {})
        if info.get("title") and _matches_isbn(info, isbn):
            return {**_parse_google_books(info), "isbn": isbn, "source": "google_books"}
    return None


async def _openlibrary_cover(isbn: str, client: httpx.AsyncClient) -> Optional[str]:
    """URL della copertina solo se esiste davvero (default=false → 404 invece di un GIF vuoto)."""
    url = OPENLIBRARY_COVER.format(isbn=isbn)
    resp = await client.get(url, params={"default": "false"})
    if resp.status_code == 404:
        return None
    resp.raise_for_status()
    return url


async def _complete_sbn_result(result: dict, client: httpx.AsyncClient) -> dict:
    """Aggiunge ciò che SBN non fornisce (trama, copertina). Un errore qui non fa fallire la ricerca."""
    isbn = result["isbn"]
    completed = dict(result)
    try:
        completed["cover_url"] = await _openlibrary_cover(isbn, client)
    except Exception as exc:
        logger.warning("isbn_lookup cover check error isbn=%s: %s", isbn, exc)

    if settings.google_books_enabled:
        try:
            extra = await _lookup_google_books(isbn, client) or {}
            for field in ("description", "cover_url", "pages", "language", "genre"):
                completed[field] = completed[field] or extra.get(field)
        except Exception as exc:
            logger.warning("isbn_lookup google_books enrichment error isbn=%s: %s", isbn, exc)
    return completed


Source = tuple[str, Callable[[str, httpx.AsyncClient], Awaitable[Optional[dict]]]]


def _sources_for(isbn: str) -> list[Source]:
    sources: list[Source] = []
    if _is_italian_isbn(isbn):
        sources.append(("sbn", lookup_sbn))
    sources.append(("openlibrary", _lookup_openlibrary))
    sources.append(("openlibrary_search", _lookup_openlibrary_search))
    # Senza chiave la quota di Google è zero: la chiamata fallirebbe sempre (429)
    if settings.google_books_enabled:
        sources.append(("google_books", _lookup_google_books))
    return sources


async def lookup_isbn(isbn: str) -> Optional[dict]:
    """Interroga le fonti in ordine e restituisce il primo risultato.

    None se tutte hanno risposto senza trovare il libro; SourcesUnavailableError
    se non c'è risultato ma almeno una fonte era in errore.
    """
    isbn = normalize_isbn(isbn)
    t0 = time.monotonic()
    outcomes: dict[str, str] = {}

    transport = httpx.AsyncHTTPTransport(retries=CONNECT_RETRIES)
    async with httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=True, transport=transport) as client:
        for name, lookup in _sources_for(isbn):
            try:
                result = await lookup(isbn, client)
            except Exception as exc:
                outcomes[name] = "error"
                logger.warning("isbn_lookup error source=%s isbn=%s: %s: %s",
                               name, isbn, type(exc).__name__, exc)
                continue
            if result:
                if name == "sbn":
                    result = await _complete_sbn_result(result, client)
                logger.info("isbn_lookup success source=%s isbn=%s title=%r elapsed=%.2fs",
                            name, isbn, result.get("title"), time.monotonic() - t0)
                return result
            outcomes[name] = "miss"

    logger.error("isbn_lookup failed isbn=%s outcomes=%s google_enabled=%s elapsed=%.2fs",
                 isbn, outcomes, settings.google_books_enabled, time.monotonic() - t0)
    if "error" in outcomes.values():
        raise SourcesUnavailableError(isbn)
    return None
