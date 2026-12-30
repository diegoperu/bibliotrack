import pytest
from unittest.mock import patch, MagicMock
import httpx
from pydantic import SecretStr
from config import Settings, settings

# --- helpers ---

JPEG = b"\xff\xd8\xff" + b"x" * 5000

OPEN_LIBRARY_DATA = {
    "ISBN:9788845268038": {
        "title": "Il nome della rosa",
        "authors": [{"name": "Umberto Eco"}],
        "publishers": [{"name": "Bompiani"}],
        "publish_date": "1980",
        "languages": [{"key": "/languages/ita"}],
        "number_of_pages": 502,
        "cover": {"large": "https://covers.openlibrary.org/b/id/12345-L.jpg"},
        "subjects": [{"name": "Romanzo storico"}],
    }
}

SEARCH_DATA = {
    "docs": [{
        "title": "Dune",
        "author_name": ["Frank Herbert"],
        "publisher": ["Ace Books"],
        "first_publish_year": 1965,
        "language": ["eng"],
        "number_of_pages_median": 412,
        "subject": ["Science fiction"],
    }]
}

GOOGLE_DATA = {
    "items": [{
        "volumeInfo": {
            "title": "Foundation",
            "authors": ["Isaac Asimov"],
            "publisher": "Gnome Press",
            "publishedDate": "1951",
            "language": "en",
            "pageCount": 255,
            "categories": ["Science Fiction"],
            "imageLinks": {"thumbnail": "https://books.google.com/cover.jpg"},
        }
    }]
}

# Risposte reali del gateway SBN (2026-12-30), ridotte ai campi usati
SBN_BRIEF = {
    "numFound": 1,
    "briefRecords": [{
        "codiceIdentificativo": "IT\\ICCU\\UBO\\4988372",
        "isbn": "9791259678874",
        "autorePrincipale": "Fitzek, Sebastian",
        "titolo": "Il pacco / Sebastian Fitzek ; traduzione di Sveva Lizza",
        "pubblicazione": "Roma : Fazi, 2026",
    }],
}
SBN_FULL = {
    "codiceIdentificativo": "IT\\ICCU\\UBO\\4988372",
    "autorePrincipale": "Fitzek, Sebastian",
    "classificazioneDewey": "833.92 (23.) NARRATIVA TEDESCA, 1990-",
    "titolo": "\x88Il \x89pacco / Sebastian Fitzek ; traduzione di Sveva Lizza",
    "descrizioneFisica": "322 p. ; 22 cm",
    "pubblicazione": "Roma : Fazi, 2026",
    "nomi": ["[Autore]  Fitzek, Sebastian", "[Traduttore]  Lizza, Sveva"],
    "linguaPubblicazione": "ITALIANO",
}
SBN_ISBN = "9791259678874"
SBN_EMPTY = {"numFound": 0, "briefRecords": []}
GOOGLE_KEY = "test-key-0123456789abcdef"


class _MockResp:
    def __init__(self, json_data=None, status_code=200, content=JPEG):
        self._json = json_data or {}
        self.status_code = status_code
        self.content = content

    def json(self):
        return self._json

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("err", request=MagicMock(), response=self)


class _MockClient:
    def __init__(self, url_map):
        self._map = url_map
        self.calls = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        pass

    async def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        for fragment, resp in self._map.items():
            if fragment in url:
                if isinstance(resp, Exception):
                    raise resp
                return resp
        return _MockResp(status_code=404)


    def called(self, fragment):
        return [kw for url, kw in self.calls if fragment in url]


@pytest.fixture(autouse=True)
def _no_google_key(monkeypatch):
    """I test non devono dipendere da una chiave presente nel .env locale."""
    monkeypatch.setattr(settings, "GOOGLE_BOOKS_API_KEY", SecretStr(""))


@pytest.fixture
def google_key(monkeypatch, _no_google_key):
    monkeypatch.setattr(settings, "GOOGLE_BOOKS_API_KEY", SecretStr(GOOGLE_KEY))


async def _lookup(isbn, url_map):
    from services.isbn_lookup import lookup_isbn
    mock = _MockClient(url_map)
    with patch("httpx.AsyncClient", return_value=mock):
        return await lookup_isbn(isbn), mock


# --- SBN tests ---

async def test_lookup_sbn_primary():
    result, _ = await _lookup(SBN_ISBN, {
        "search.json": _MockResp(SBN_BRIEF),
        "full.json": _MockResp(SBN_FULL),
    })
    assert result == {
        "title": "Il pacco", "author": "Fitzek, Sebastian", "authors": ["Fitzek, Sebastian"],
        "publisher": "Fazi", "year": 2026, "language": "ita", "description": None,
        "pages": 322, "cover_url": None, "genre": "Narrativa tedesca",
        "isbn": SBN_ISBN, "source": "sbn",
    }


async def test_lookup_sbn_record_id_sent_without_backslashes():
    _, mock = await _lookup(SBN_ISBN, {"search.json": _MockResp(SBN_BRIEF), "full.json": _MockResp(SBN_FULL)})
    assert mock.called("full.json")[0]["params"] == {"bid": "ITICCUUBO4988372"}


async def test_lookup_sbn_full_record_unavailable_uses_brief():
    result, _ = await _lookup(SBN_ISBN, {
        "search.json": _MockResp(SBN_BRIEF),
        "full.json": _MockResp(status_code=500),
    })
    assert result["title"] == "Il pacco"
    assert result["publisher"] == "Fazi"
    assert result["pages"] is None


async def test_lookup_sbn_prefers_record_with_author():
    poor = {"titolo": "Il pacco;  / * Fitzek", "autorePrincipale": None, "codiceIdentificativo": "X"}
    result, _ = await _lookup(SBN_ISBN, {
        "search.json": _MockResp({"briefRecords": [poor, SBN_BRIEF["briefRecords"][0]]}),
    })
    assert result["author"] == "Fitzek, Sebastian"


@pytest.mark.parametrize("sbn", [
    _MockResp(status_code=404),
    _MockResp(SBN_EMPTY),
    _MockResp({"briefRecords": "garbage"}),
    _MockResp([1, 2]),
    httpx.ConnectTimeout("timeout"),
])
async def test_lookup_sbn_failure_falls_through_to_openlibrary(sbn):
    result, _ = await _lookup("9788845268038", {
        "opac.sbn.it": sbn,
        "openlibrary.org/api/books": _MockResp(OPEN_LIBRARY_DATA),
    })
    assert result["source"] == "openlibrary"


async def test_lookup_sbn_skipped_for_non_italian():
    result, mock = await _lookup("9780441172719", {
        "openlibrary.org/api/books": _MockResp({}),
        "openlibrary.org/search.json": _MockResp(SEARCH_DATA),
    })
    assert not mock.called("opac.sbn.it")
    assert result["source"] == "openlibrary_search"


@pytest.mark.parametrize("raw, expected", [
    ("[Milano] : Nord, ©2026", ("Nord", 2026)),
    ("Milano : Bompiani, [2014]", ("Bompiani", 2014)),
    ("Bari : Laterza, c1998", ("Laterza", 1998)),
    ("Torino;  :  Giulio Einaudi Editore; ,  1977", ("Giulio Einaudi Editore", 1977)),
    ("Milano : Mondadori", ("Mondadori", None)),
    ("", (None, None)),
])
def test_sbn_publication_parsing(raw, expected):
    from services.sbn_client import _split_publication
    assert _split_publication(raw) == expected


def test_sbn_parser_edge_cases():
    from services.sbn_client import parse_sbn_record
    record = {
        "titolo": "Medusa : romanzo / di Lars Kepler ; traduzione",
        "autorePrincipale": "Kepler, Lars <1966- >",
        "nomi": ["[Autore]  Kepler, Lars", "[Autore]  Rossi, Anna", None, 3],
        "classificazioneDewey": "839.738 (23.) NARRATIVA SVEDESE. 2000-",
        "descrizioneFisica": "XII, 565 p., [48] c. di tav. ; 23 cm",
    }
    parsed = parse_sbn_record(record, "x")
    assert parsed["title"] == "Medusa: romanzo"
    assert parsed["authors"] == ["Kepler, Lars", "Rossi, Anna"]
    assert parsed["genre"] == "Narrativa svedese"
    assert parsed["pages"] == 565
    assert parse_sbn_record({"titolo": None}, "x") is None


# --- copertina e completamento da Google ---

SBN_OK = {"search.json": _MockResp(SBN_BRIEF), "full.json": _MockResp(SBN_FULL)}


def _google_volume(isbn=SBN_ISBN):
    return _MockResp({"items": [{"volumeInfo": {
        "title": "Il pacco", "description": "Trama", "language": "it", "pageCount": 999,
        "industryIdentifiers": [{"type": "ISBN_13", "identifier": isbn}],
        "imageLinks": {"thumbnail": "http://books.google.com/c.jpg"},
    }}]})


async def test_sbn_uses_existing_openlibrary_cover():
    result, _ = await _lookup(SBN_ISBN, {**SBN_OK, "covers.openlibrary.org": _MockResp()})
    assert result["cover_url"] == f"https://covers.openlibrary.org/b/isbn/{SBN_ISBN}-L.jpg"


async def test_sbn_result_completed_by_google(google_key):
    result, _ = await _lookup(SBN_ISBN, {**SBN_OK, "googleapis.com": _google_volume()})
    assert result["source"] == "sbn"
    assert result["description"] == "Trama"
    assert result["cover_url"] == "https://books.google.com/c.jpg"  # https: richiesto dalla CSP
    assert result["pages"] == 322  # il dato SBN non viene sovrascritto


async def test_google_volume_with_other_isbn_ignored(google_key):
    result, _ = await _lookup(SBN_ISBN, {**SBN_OK, "googleapis.com": _google_volume("9788800000000")})
    assert result["description"] is None


async def test_google_failure_does_not_break_sbn_result(google_key):
    result, _ = await _lookup(SBN_ISBN, {**SBN_OK, "googleapis.com": _MockResp(status_code=429)})
    assert result["title"] == "Il pacco"


async def test_google_not_called_without_key():
    _, mock = await _lookup(SBN_ISBN, SBN_OK)
    assert not mock.called("googleapis.com")


async def test_google_key_sent_only_in_header(google_key):
    _, mock = await _lookup(SBN_ISBN, {**SBN_OK, "googleapis.com": _google_volume()})
    (call,) = mock.called("googleapis.com")
    assert call["headers"] == {"X-Goog-Api-Key": GOOGLE_KEY}
    assert GOOGLE_KEY not in str(call["params"])
    assert call["follow_redirects"] is False


def test_google_key_is_optional(monkeypatch):
    monkeypatch.delenv("GOOGLE_BOOKS_API_KEY", raising=False)
    assert Settings(_env_file=None).google_books_enabled is False


@pytest.mark.parametrize("key, enabled", [
    ("", False), ("  ", False), ("none", False), ("bad key\nX-Evil: 1", False), (GOOGLE_KEY, True),
])
def test_google_key_malformed_is_ignored(key, enabled, caplog):
    assert Settings(GOOGLE_BOOKS_API_KEY=key).google_books_enabled is enabled
    assert "X-Evil" not in caplog.text


async def test_not_found_without_google_key_is_a_plain_miss():
    result, mock = await _lookup(SBN_ISBN, {"opac.sbn.it": _MockResp(SBN_EMPTY), **OL_EMPTY})
    assert result is None  # 404, non 503: la chiave assente non è un errore
    assert not mock.called("googleapis.com")


# --- fonti copertina ---

GOOGLE_PLACEHOLDER = JPEG[:1301]


async def _find_cover(isbn, url_map, **kwargs):
    from services.cover_download import find_cover
    mock = _MockClient(url_map)
    return await find_cover(isbn, mock, **kwargs), mock


@pytest.mark.parametrize("isbn, expected", [
    ("9788842937883", "8842937886"),
    ("9780441172719", "0441172717"),
    ("9780804429573", "080442957X"),
    ("8842937886", "8842937886"),
    ("9791259678874", None),
])
def test_isbn13_to_isbn10(isbn, expected):
    from services.cover_download import isbn13_to_isbn10
    assert isbn13_to_isbn10(isbn) == expected


async def test_cover_sources_order():
    _, mock = await _find_cover("9788842937883", {}, extra_url="https://extra.example/c.jpg")
    hosts = [httpx.URL(url).host for url, _ in mock.calls]
    assert hosts == ["covers.openlibrary.org", "extra.example",
                     "images-na.ssl-images-amazon.com", "books.google.com"]


async def test_cover_979_skips_amazon_and_uses_google():
    cover, mock = await _find_cover(SBN_ISBN, {"books.google.com": _MockResp()})
    assert not mock.called("amazon")
    assert cover.url.startswith("https://books.google.com/")


async def test_cover_source_error_moves_to_next():
    cover, _ = await _find_cover("9788842937883", {
        "covers.openlibrary.org": httpx.ConnectTimeout("t"), "amazon": _MockResp(),
    })
    assert "8842937886" in cover.url


@pytest.mark.parametrize("content", [
    GOOGLE_PLACEHOLDER,                      # segnaposto Google
    b"<html>" + b"x" * 5000,                 # pagina di errore con status 200
    JPEG + b"x" * (10 * 1024 * 1024),        # oltre il limite
    b"",
], ids=["google-placeholder", "html", "too-big", "empty"])
async def test_cover_invalid_content_rejected(content):
    cover, _ = await _find_cover(SBN_ISBN, {"books.google.com": _MockResp(content=content)})
    assert cover is None


async def test_google_placeholder_rejected_even_as_extra_url():
    from services.cover_download import GOOGLE_COVER
    cover, _ = await _find_cover(SBN_ISBN, {"books.google.com": _MockResp(content=GOOGLE_PLACEHOLDER)},
                                 extra_url=GOOGLE_COVER.format(isbn=SBN_ISBN))
    assert cover is None


async def test_cover_retail_sources_can_be_disabled():
    _, mock = await _find_cover("9788842937883", {}, retail_sources=False)
    assert len(mock.calls) == 1


# --- fonti in errore vs libro non trovato ---

OL_EMPTY = {
    "openlibrary.org/api/books": _MockResp({}),
    "openlibrary.org/search.json": _MockResp({"docs": []}),
}


@pytest.mark.parametrize("status_code", [403, 404, 429, 500])
async def test_source_error_without_result_raises(status_code):
    from services.isbn_lookup import SourcesUnavailableError
    with pytest.raises(SourcesUnavailableError):
        await _lookup(SBN_ISBN, {"opac.sbn.it": _MockResp(status_code=status_code), **OL_EMPTY})


async def test_all_sources_miss_returns_none(google_key):
    result, _ = await _lookup(SBN_ISBN, {
        "opac.sbn.it": _MockResp(SBN_EMPTY), **OL_EMPTY, "googleapis.com": _MockResp({"totalItems": 0}),
    })
    assert result is None


# --- existing lookup tests (Italian ISBNs need SBN mocked to fail) ---

async def test_lookup_openlibrary_primary():
    from services.isbn_lookup import lookup_isbn

    mock = _MockClient({"openlibrary.org/api/books": _MockResp(OPEN_LIBRARY_DATA)})
    with patch("httpx.AsyncClient", return_value=mock):
        result = await lookup_isbn("9788845268038")

    assert result["title"] == "Il nome della rosa"
    assert result["author"] == "Umberto Eco"
    assert result["language"] == "ita"
    assert result["year"] == 1980
    assert result["pages"] == 502
    assert result["source"] == "openlibrary"
    assert result["isbn"] == "9788845268038"


async def test_lookup_openlibrary_search_fallback():
    from services.isbn_lookup import lookup_isbn

    mock = _MockClient({
        "openlibrary.org/api/books": _MockResp({}),
        "openlibrary.org/search.json": _MockResp(SEARCH_DATA),
    })
    with patch("httpx.AsyncClient", return_value=mock):
        result = await lookup_isbn("9780441172719")  # non-Italian, no SBN mock needed

    assert result["title"] == "Dune"
    assert result["author"] == "Frank Herbert"
    assert result["source"] == "openlibrary_search"
    assert result["year"] == 1965


async def test_lookup_google_books_fallback(google_key):
    from services.isbn_lookup import lookup_isbn

    mock = _MockClient({
        "openlibrary.org/api/books": _MockResp({}),
        "openlibrary.org/search.json": _MockResp({"docs": []}),
        "googleapis.com": _MockResp(GOOGLE_DATA),
    })
    with patch("httpx.AsyncClient", return_value=mock):
        result = await lookup_isbn("9780553293357")  # non-Italian

    assert result["title"] == "Foundation"
    assert result["author"] == "Isaac Asimov"
    assert result["source"] == "google_books"
    assert result["year"] == 1951


async def test_lookup_not_found():
    from services.isbn_lookup import lookup_isbn

    mock = _MockClient({
        "openlibrary.org/api/books": _MockResp({}),
        "openlibrary.org/search.json": _MockResp({"docs": []}),
        "googleapis.com": _MockResp({"items": []}),
    })
    with patch("httpx.AsyncClient", return_value=mock):
        result = await lookup_isbn("9999999999999")

    assert result is None


async def test_lookup_isbn_normalization():
    from services.isbn_lookup import lookup_isbn

    mock = _MockClient({"openlibrary.org/api/books": _MockResp(OPEN_LIBRARY_DATA)})
    with patch("httpx.AsyncClient", return_value=mock):
        result = await lookup_isbn("978-88-45-268038")

    assert result["isbn"] == "9788845268038"


def test_normalize_isbn():
    from services.isbn_lookup import normalize_isbn
    assert normalize_isbn("978-88-452-6803-8") == "9788845268038"
    assert normalize_isbn("0 306 40615 2") == "0306406152"


def test_is_valid_isbn():
    from services.isbn_lookup import is_valid_isbn
    assert is_valid_isbn("9788845268038") is True
    assert is_valid_isbn("0306406152") is True
    assert is_valid_isbn("123") is False
    assert is_valid_isbn("abcdefghijklm") is False


def test_is_italian_isbn():
    from services.isbn_lookup import _is_italian_isbn
    assert _is_italian_isbn("9788845268038") is True   # 978-88
    assert _is_italian_isbn("9791234567890") is True   # 979-12
    assert _is_italian_isbn("8845268038") is True       # ISBN-10 88
    assert _is_italian_isbn("9780441172719") is False  # English
    assert _is_italian_isbn("9780553293357") is False  # English


# --- cover download unit tests ---

async def test_download_cover(tmp_path):
    from services.cover_download import download_cover

    big_content = JPEG

    mock = _MockClient({"covers.openlibrary.org": _MockResp(content=big_content, status_code=200)})
    with patch("httpx.AsyncClient", return_value=mock):
        path = await download_cover("9788845268038", tmp_path / "covers")

    assert path == "covers/9788845268038.jpg"
    assert (tmp_path / "covers" / "9788845268038.jpg").exists()


async def test_download_cover_too_small_uses_fallback(tmp_path):
    from services.cover_download import download_cover

    small = b"x" * 100
    big   = JPEG
    call_count = 0

    class SequentialMock:
        async def __aenter__(self): return self
        async def __aexit__(self, *_): pass
        async def get(self, url, **kwargs):
            nonlocal call_count
            call_count += 1
            if "covers.openlibrary.org" in url:
                return _MockResp(content=small, status_code=200)
            return _MockResp(content=big, status_code=200)

    with patch("httpx.AsyncClient", return_value=SequentialMock()):
        path = await download_cover("9788845268038", tmp_path / "covers", fallback_url="https://example.com/cover.jpg")

    assert path == "covers/9788845268038.jpg"


# --- endpoint integration tests ---

@pytest.fixture
def auth_headers(client):
    from tests.conftest import create_test_user, get_token
    create_test_user("isbnuser", "isbn@example.com")
    token = get_token(client, "isbnuser")
    return {"Authorization": f"Bearer {token}"}


def test_get_isbn_metadata_endpoint(client, auth_headers):
    mock = _MockClient({"openlibrary.org/api/books": _MockResp(OPEN_LIBRARY_DATA)})
    with patch("httpx.AsyncClient", return_value=mock):
        resp = client.get("/isbn/9788845268038", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["title"] == "Il nome della rosa"
    assert data["isbn"] == "9788845268038"


def test_get_isbn_invalid_format(client, auth_headers):
    resp = client.get("/isbn/123", headers=auth_headers)
    assert resp.status_code == 400


def test_get_isbn_not_found(client, auth_headers):
    mock = _MockClient({
        "openlibrary.org/api/books": _MockResp({}),
        "openlibrary.org/search.json": _MockResp({"docs": []}),
        "googleapis.com": _MockResp({"items": []}),
    })
    with patch("httpx.AsyncClient", return_value=mock):
        resp = client.get("/isbn/9999999999999", headers=auth_headers)
    assert resp.status_code == 404


def test_import_isbn_endpoint(client, auth_headers):
    ol_mock    = _MockClient({"openlibrary.org/api/books": _MockResp(OPEN_LIBRARY_DATA)})
    cover_mock = _MockClient({"covers.openlibrary.org": _MockResp(content=JPEG)})

    with patch("httpx.AsyncClient", side_effect=[ol_mock, cover_mock]):
        resp = client.post("/isbn/9788845268038/import", headers=auth_headers)

    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "Il nome della rosa"
    assert data["isbn"] == "9788845268038"
    assert data["owner_id"] is not None


def test_import_isbn_with_options(client, auth_headers):
    ol_mock    = _MockClient({"openlibrary.org/api/books": _MockResp(OPEN_LIBRARY_DATA)})
    cover_mock = _MockClient({"covers.openlibrary.org": _MockResp(content=JPEG)})

    with patch("httpx.AsyncClient", side_effect=[ol_mock, cover_mock]):
        resp = client.post(
            "/isbn/9788845268038/import",
            json={"status": "read", "rating": 5, "notes": "Capolavoro"},
            headers=auth_headers,
        )

    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "read"
    assert data["rating"] == 5
    assert data["notes"] == "Capolavoro"


def test_import_isbn_requires_auth(client):
    resp = client.post("/isbn/9788845268038/import")
    assert resp.status_code == 401


def test_get_isbn_metadata_requires_auth(client):
    # Pubblico, permetterebbe a chiunque di consumare la quota della chiave Google
    assert client.get("/isbn/9788845268038").status_code == 401


def test_isbn_endpoints_return_503_when_sources_fail(client, auth_headers):
    mock = _MockClient({"opac.sbn.it": _MockResp(status_code=500), **OL_EMPTY})
    with patch("httpx.AsyncClient", return_value=mock):
        lookup = client.get(f"/isbn/{SBN_ISBN}", headers=auth_headers)
        imported = client.post(f"/isbn/{SBN_ISBN}/import", headers=auth_headers)
    assert lookup.status_code == imported.status_code == 503
    assert "Riprova" in lookup.json()["detail"]


# --- POST /books/{id}/cover ---

@pytest.fixture
def covers_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "COVERS_DIR", tmp_path)
    return tmp_path


def _create_book(client, headers, isbn):
    resp = client.post("/books/", json={"title": "T", "author": "A", "isbn": isbn}, headers=headers)
    assert resp.status_code == 201
    return resp.json()["id"]


def _fetch_cover(client, book_id, headers, url_map):
    mock = _MockClient(url_map)
    with patch("httpx.AsyncClient", return_value=mock):
        return client.post(f"/books/{book_id}/cover", headers=headers), mock


def test_fetch_cover_saves_and_updates_book(client, auth_headers, covers_dir):
    book_id = _create_book(client, auth_headers, "978-88-429-3788-3")
    resp, _ = _fetch_cover(client, book_id, auth_headers, {"amazon": _MockResp()})
    assert resp.status_code == 200
    assert resp.json()["cover_path"] == "covers/9788842937883.jpg"
    assert (covers_dir / "9788842937883.jpg").read_bytes() == JPEG


def test_fetch_cover_not_found_keeps_book_unchanged(client, auth_headers, covers_dir):
    book_id = _create_book(client, auth_headers, SBN_ISBN)
    resp, _ = _fetch_cover(client, book_id, auth_headers, {})
    assert resp.status_code == 404
    assert client.get(f"/books/{book_id}", headers=auth_headers).json()["cover_path"] is None


@pytest.mark.parametrize("isbn", [None, "", "123", "../../../etc/passwd"])
def test_fetch_cover_invalid_isbn_makes_no_request(client, auth_headers, covers_dir, isbn):
    book_id = _create_book(client, auth_headers, isbn)
    resp, mock = _fetch_cover(client, book_id, auth_headers, {"": _MockResp()})
    assert resp.status_code == 400
    assert mock.calls == [] and list(covers_dir.iterdir()) == []


def test_fetch_cover_permissions(client, auth_headers, covers_dir):
    from tests.conftest import auth_header, create_test_user, get_token
    book_id = _create_book(client, auth_headers, SBN_ISBN)
    create_test_user("coverother", "coverother@example.com")
    other = auth_header(get_token(client, "coverother"))
    assert client.post(f"/books/{book_id}/cover").status_code == 401
    resp, mock = _fetch_cover(client, book_id, other, {"": _MockResp()})
    assert resp.status_code == 403 and mock.calls == []
