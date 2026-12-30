import logging
from pathlib import Path
from typing import NamedTuple, Optional

import httpx

logger = logging.getLogger("bibliotrack.covers")

OPENLIBRARY_COVER = "https://covers.openlibrary.org/b/isbn/{isbn}-L.jpg"
# Indirizzi pubblici ma non API ufficiali: possono smettere di funzionare,
# in quel caso il libro resta semplicemente senza copertina
AMAZON_COVER = "https://images-na.ssl-images-amazon.com/images/P/{isbn10}.01.LZZZZZZZ.jpg"
# zoom=1: ai formati maggiori Google restituisce spesso un segnaposto grande,
# indistinguibile da una copertina
GOOGLE_COVER = "https://books.google.com/books/content?vid=ISBN{isbn}&printsec=frontcover&img=1&zoom=1"

TIMEOUT = httpx.Timeout(15.0, connect=4.0)
MAX_SIZE = 10 * 1024 * 1024
MIN_SIZE = 1000  # bytes — i segnaposto sono più piccoli
# Il segnaposto Google pesa ~1,3 KB e ha misure plausibili (128x190):
# solo il peso lo distingue dalle copertine vere (7-12 KB)
GOOGLE_MIN_SIZE = 3000

_IMAGE_SIGNATURES = (b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n", b"GIF87a", b"GIF89a")


class Cover(NamedTuple):
    url: str
    content: bytes


def isbn13_to_isbn10(isbn: str) -> Optional[str]:
    """Converte un ISBN-13 978 in ISBN-10. I 979 non hanno equivalente."""
    if len(isbn) == 10:
        return isbn
    if len(isbn) != 13 or not isbn.startswith("978"):
        return None
    body = isbn[3:12]
    check = -sum((10 - i) * int(digit) for i, digit in enumerate(body)) % 11
    return body + ("X" if check == 10 else str(check))


def _is_image(content: bytes) -> bool:
    is_webp = content[:4] == b"RIFF" and content[8:12] == b"WEBP"
    return is_webp or content.startswith(_IMAGE_SIGNATURES)


def _candidates(isbn: str, extra_url: Optional[str], retail_sources: bool) -> list[tuple[str, int]]:
    """Coppie (url, peso minimo) in ordine di preferenza."""
    candidates = [(OPENLIBRARY_COVER.format(isbn=isbn), MIN_SIZE)]
    if extra_url:
        candidates.append((extra_url, MIN_SIZE))
    if retail_sources:
        isbn10 = isbn13_to_isbn10(isbn)
        if isbn10:
            candidates.append((AMAZON_COVER.format(isbn10=isbn10), MIN_SIZE))
        candidates.append((GOOGLE_COVER.format(isbn=isbn), GOOGLE_MIN_SIZE))
    return _unique(candidates)


def _unique(candidates: list[tuple[str, int]]) -> list[tuple[str, int]]:
    # A parità di URL vale il peso minimo più severo (es. extra_url già noto come Google)
    strictest: dict[str, int] = {}
    for url, min_size in candidates:
        strictest[url] = max(min_size, strictest.get(url, 0))
    return list(strictest.items())


async def find_cover(
    isbn: str,
    client: httpx.AsyncClient,
    extra_url: Optional[str] = None,
    retail_sources: bool = True,
) -> Optional[Cover]:
    """Prima copertina valida tra le fonti. Un errore su una fonte passa alla successiva."""
    for url, min_size in _candidates(isbn, extra_url, retail_sources):
        try:
            resp = await client.get(url)
        except Exception as exc:
            logger.warning("cover error url=%s: %s: %s", url, type(exc).__name__, exc)
            continue
        size = len(resp.content)
        if resp.status_code == 200 and min_size < size <= MAX_SIZE and _is_image(resp.content):
            logger.info("cover found isbn=%s url=%s size=%d", isbn, url, size)
            return Cover(url, resp.content)
        logger.info("cover skip url=%s status=%s size=%d", url, resp.status_code, size)
    logger.warning("cover not found isbn=%s", isbn)
    return None


async def download_cover(
    isbn: str,
    covers_dir: Path,
    fallback_url: Optional[str] = None,
    retail_sources: bool = True,
) -> Optional[str]:
    """Scarica la copertina. Restituisce 'covers/{isbn}.jpg' oppure None.

    isbn finisce nel nome del file: il chiamante deve averlo già validato.
    """
    async with httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=True) as client:
        cover = await find_cover(isbn, client, fallback_url, retail_sources)
    if cover is None:
        return None
    covers_dir.mkdir(parents=True, exist_ok=True)
    (covers_dir / f"{isbn}.jpg").write_bytes(cover.content)
    return f"covers/{isbn}.jpg"
