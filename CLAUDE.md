# BiblioTrack — Claude Code Master File

> Aggiorna questo file al termine di ogni step completato.
> Questo è il punto di ingresso per ogni nuova sessione Claude Code.
> Dopo ogni step esegui un check di sicurezza per verificare se ci sono criticità riconosciute e correggile prima di passare allo step successivo.

---

## Progetto

**BiblioTrack** — Web app per catalogare libri personali.
- Scansione ISBN da fotocamera (mobile-first, funziona anche su desktop)
- Lookup automatico metadati + copertina via Open Library API (+ fallback)
- Gestione utenti: `admin` (gestisce tutto) / `user` (gestisce solo i propri libri)
- UI ispirata a Calibre-web
- 4 temi: light / dark / catppuccin-light / catppuccin-dark
- Filtra, raggruppa, ordina per: autore, genere, editore, edizione, data inserimento

---

## Stack Tecnologico

| Layer | Tecnologia |
|---|---|
| Backend | Python 3.11+ / FastAPI |
| ORM | SQLAlchemy 2.x |
| Database | SQLite (WAL mode) |
| Auth | JWT (PyJWT, HS256 — python-jose rimosso in STEP 17) + bcrypt (diretto, passlib rimosso) |
| Frontend | React 18 + Vite + TailwindCSS 3 |
| Camera/ISBN | BarcodeDetector API + QuaggaJS (fallback iOS) |
| Metadata ISBN | OPAC SBN gateway JSON (primario IT) + Open Library API + Google Books API (solo con `GOOGLE_BOOKS_API_KEY`) |
| Copertine | Open Library Covers → Amazon (URL immagini, solo ISBN 978) → Google Books (immagine pubblica, senza chiave) |
| Server | Nginx reverse proxy + systemd |
| Python deps | `uv` (package manager consigliato) |

---

## Struttura Directory

```
bibliotrack/
├── CLAUDE.md                  ← questo file (aggiorna ogni step)
├── README.md                  ← istruzioni installazione/uso
├── LICENSE                    ← MIT
├── DOMANDE.md                 ← domande e decisioni (D1–D13)
├── backend/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── book.py
│   │   └── loan.py            ← Borrower + Loan
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── books.py
│   │   ├── users.py
│   │   ├── isbn.py
│   │   └── loans.py           ← GET/POST /loans, GET/PUT /loans/*, GET /loans/borrowers/*
│   ├── services/
│   │   ├── __init__.py
│   │   ├── isbn_lookup.py     ← cascade fonti + completamento Google
│   │   ├── sbn_client.py      ← client e parser OPAC SBN
│   │   ├── cover_download.py      ← ricerca e validazione copertine
│   │   ├── export_service.py      ← export/import ZIP
│   │   ├── auth_service.py
│   │   └── login_limiter.py   ← rate limiting login/change-password (in memoria)
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── book.py
│   │   ├── loan.py            ← BorrowerOut, BorrowerSuggestion, LoanOut, LoanCreate, LoanReturn, BorrowerDetail, loan_to_out()
│   │   └── export.py              ← schema export v2
│   ├── middleware/
│   │   └── auth.py
│   ├── static/
│   │   └── covers/            ← copertine scaricate
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── test_auth.py
│   │   ├── test_books.py
│   │   ├── test_isbn.py
│   │   ├── test_export.py
│   │   ├── test_loans.py
│   │   ├── test_login_limiter.py ← rate limiting
│   │   └── test_tokens.py     ← regressione JWT
│   ├── requirements.in        ← dipendenze dirette runtime (sorgente)
│   ├── requirements.txt       ← lock con hash runtime (uv, py3.11/linux)
│   ├── requirements-dev.in/.txt ← + pytest (solo sviluppo, NON nell'immagine)
│   └── .env.example
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── index.html
│   ├── public/
│   │   ├── favicon.ico            ← 32×32 browser tab
│   │   ├── apple-touch-icon.png   ← 180×180 iOS home screen
│   │   ├── icon-192.png           ← 192×192 PWA Android
│   │   ├── icon-512.png           ← 512×512 PWA splash + sorgente icone
│   │   └── manifest.webmanifest   ← PWA manifest
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       ├── api/
│       │   └── client.js      ← axios instance + interceptors
│       ├── components/
│       │   ├── layout/
│       │   │   ├── Sidebar.jsx
│       │   │   ├── Header.jsx
│       │   │   └── Layout.jsx
│       │   ├── books/
│       │   │   ├── BookCard.jsx
│       │   │   ├── BookGrid.jsx
│       │   │   ├── BookList.jsx
│       │   │   └── AddBookModal.jsx
│       │   ├── loans/
│       │   │   └── LoanModal.jsx      ← modal presta libro + autocomplete borrower
│       │   ├── scanner/
│       │   │   ├── ISBNScanner.jsx   ← camera component
│       │   │   └── ManualEntry.jsx
│       │   └── ui/
│       │       ├── ThemeSwitcher.jsx
│       │       ├── FilterBar.jsx
│       │       ├── SortGroupBar.jsx
│       │       └── StarRating.jsx
│       ├── lib/
│       │   └── bookUtils.js
│       ├── pages/
│       │   ├── Library.jsx
│       │   ├── Login.jsx
│       │   ├── BookDetail.jsx
│       │   ├── AddBook.jsx
│       │   ├── Loans.jsx              ← tab Attivi + tab Per persona
│       │   ├── Backup.jsx             ← export/import ZIP
│       │   └── Admin.jsx
│       ├── stores/
│       │   ├── authStore.js   ← Zustand
│       │   └── themeStore.js
│       └── styles/
│           ├── themes.css     ← CSS variables per 4 temi
│           └── index.css
├── mobile/                    ← app Capacitor Android (STEP MOBILE-1)
├── deploy/
│   ├── bibliotrack.service    ← systemd unit (con hardening)
│   ├── nginx.conf             ← nginx reverse proxy + CSP headers
│   ├── setup.sh               ← script installazione server
│   └── backup.sh              ← backup SQLite giornaliero
├── docker/
│   ├── icon.png               ← 128×128 icona Unraid Docker UI
│   ├── nginx-internal.conf    ← nginx interno container (porta 8080)
│   ├── supervisord.conf       ← process manager (nginx + uvicorn)
│   ├── entrypoint.sh          ← startup: check SECRET_KEY, crea admin, avvia supervisor
│   ├── build-and-push.sh      ← build multi-arch + push ghcr.io
│   └── unraid-template.xml    ← template Unraid Community Apps
├── Dockerfile                 ← multi-stage: node build + python runtime
├── docker-compose.yml         ← test locale
├── DOCKER-UNRAID.md           ← guida deploy Unraid
├── DOCKER-CLAUDECODE.md       ← note operative per Claude Code
├── shared/                        ← contratti condivisi selfhosted/mobile
│   ├── MOBILE-ROADMAP.md          ← architettura e roadmap versione mobile
│   ├── export-schema.md           ← specifica formato export JSON versionato
│   ├── export-schema.v1.json      ← JSON Schema formale v1 (immutabile)
│   └── export-schema.v2.json      ← JSON Schema formale v2 (attuale, con prestiti)
└── .gitignore
```

---

## Step di Sviluppo

### ✅ STEP 0 — Scaffolding & Pianificazione
- [x] Struttura directory definita e creata
- [x] CLAUDE.md creato
- [x] README.md creato
- [x] Directory fisiche create
- [x] Backend: config.py, database.py (WAL mode), models (User + Book), schemas (Pydantic), services (auth, isbn_lookup, cover_download), routers (auth, books, users, isbn), main.py
- [x] Frontend: package.json, vite.config.js, tailwind.config.js, temi CSS (4 temi completi), stores (auth + theme Zustand), api/client.js (axios + JWT interceptors), App.jsx, main.jsx
- [x] Deploy: systemd service, nginx.conf, setup.sh
- [x] .gitignore, .env.example

### ✅ STEP 1 — Backend Core
**Obiettivo:** API funzionante con auth + CRUD libri base

Tasks:
- [x] Setup FastAPI + SQLAlchemy + SQLite WAL
- [x] Modelli DB: User, Book
- [x] Auth: login, JWT, refresh (register rimosso — vedi audit sicurezza)
- [x] CRUD books (con permessi admin/user)
- [x] Schema Pydantic completo
- [x] Endpoint health check

Files creati:
`backend/main.py`, `backend/config.py`, `backend/database.py`,
`backend/models/*`, `backend/routers/auth.py`, `backend/routers/books.py`,
`backend/routers/users.py`, `backend/routers/isbn.py`, `backend/schemas/*`,
`backend/services/auth_service.py`, `backend/middleware/auth.py`,
`backend/requirements.txt`, `backend/pytest.ini`, `backend/tests/*`

Note tecniche:
- passlib rimosso: incompatibile con bcrypt 4.x su Python 3.14 — sostituito con bcrypt diretto
- Test: 35/35 passed post-audit (`cd backend && python -m pytest`)
- Uvicorn: `cd backend && uvicorn main:app --reload`

---

### ✅ STEP 2 — ISBN Lookup Service
**Obiettivo:** Dato un ISBN, ritorna metadati + URL copertina

Tasks:
- [x] `isbn_lookup.py`: Open Library `/api/books` + `/search.json`
- [x] Gestione lingua italiana (campo `language`)
- [x] Fallback Google Books API (no auth, public endpoint)
- [x] `cover_download.py`: scarica copertina, salva in `static/covers/`
- [x] Endpoint `GET /isbn/{code}` → metadati
- [x] Endpoint `POST /isbn/{code}/import` → crea libro nel DB + opzioni (status, rating, notes, genre)

Note tecniche:
- Cascade lookup: SBN (solo ISBN italiani 978-88/979-12) → OpenLibrary /api/books → /search.json → Google Books
- ISBN normalizzato (rimuove trattini/spazi), validato (10 o 13 cifre)
- Cover download: OpenLibrary cover → fallback URL; skip se < 1KB (placeholder)
- Test: 34/34 passed (tutti mockati, nessuna chiamata HTTP reale)

Note API Open Library:
```
# Lookup per ISBN
GET https://openlibrary.org/api/books?bibkeys=ISBN:{isbn}&jscmd=data&format=json

# Covers
GET https://covers.openlibrary.org/b/isbn/{isbn}-L.jpg

# Search (fallback per ISBN non trovati direttamente)
GET https://openlibrary.org/search.json?isbn={isbn}
```

Fallback Google Books (no key):
```
GET https://www.googleapis.com/books/v1/volumes?q=isbn:{isbn}
```

---

### ✅ STEP 3 — Frontend Base + Auth
**Obiettivo:** App React funzionante con login e routing

Tasks:
- [x] Setup Vite + React + TailwindCSS
- [x] Zustand stores (auth, theme)
- [x] 4 temi CSS (light/dark/catppuccin-light/catppuccin-dark)
- [x] Pagina Login
- [x] Layout Calibre-web style (sidebar + header + main)
- [x] Routing: react-router-dom v6
- [x] Axios client con JWT interceptor

Files creati:
`frontend/package.json`, `frontend/vite.config.js`, `frontend/tailwind.config.js`,
`frontend/postcss.config.js`, `frontend/index.html`,
`frontend/src/main.jsx`, `frontend/src/App.jsx`,
`frontend/src/api/client.js`,
`frontend/src/stores/authStore.js`, `frontend/src/stores/themeStore.js`,
`frontend/src/styles/themes.css`, `frontend/src/styles/index.css`,
`frontend/src/pages/Login.jsx`, `frontend/src/pages/Library.jsx`,
`frontend/src/pages/AddBook.jsx`, `frontend/src/pages/BookDetail.jsx`,
`frontend/src/pages/Admin.jsx`,
`frontend/src/components/layout/Layout.jsx`, `frontend/src/components/layout/Sidebar.jsx`,
`frontend/src/components/layout/Header.jsx`,
`frontend/src/components/ui/ThemeSwitcher.jsx`

Note tecniche:
- Build: `cd frontend && npm run build` → 112 modules, clean (no errors)
- Dev: `cd frontend && npm run dev` → proxy Vite → backend :8000
- Anti-FOUC: inline script in index.html legge theme da localStorage prima di React
- Refresh token: interceptor axios con coda per richieste parallele durante refresh
- ProtectedRoute: adminOnly redirect a /library se non admin

---

### ✅ STEP 4 — Libreria & Visualizzazione
**Obiettivo:** Pagina principale con griglia libri

Tasks:
- [x] `Library.jsx`: grid + list view (toggle persistito in localStorage)
- [x] `BookCard.jsx`: copertina 2:3, status badge overlay, genere, rating
- [x] `BookList.jsx`: vista lista con thumbnail + metadati
- [x] `BookGrid.jsx`: grid auto-fill minmax(140px)
- [x] FilterBar: search (title+author client-side), status, genere, editore, lingua
- [x] SortGroupBar: sort select + order toggle + group by + view toggle + contatore
- [x] `BookDetail.jsx`: dettaglio completo + edit inline (status/rating/note auto-save) + form modifica + delete con conferma
- [x] Responsive: sidebar collassabile su mobile (hamburger)

Files creati/modificati:
`frontend/src/lib/bookUtils.js`,
`frontend/src/components/books/BookCard.jsx`,
`frontend/src/components/books/BookList.jsx`,
`frontend/src/components/books/BookGrid.jsx`,
`frontend/src/components/ui/FilterBar.jsx`,
`frontend/src/components/ui/SortGroupBar.jsx`,
`frontend/src/pages/Library.jsx` (rewrite),
`frontend/src/pages/BookDetail.jsx` (rewrite),
`frontend/src/components/layout/Layout.jsx` (mobile sidebar),
`frontend/src/components/layout/Header.jsx` (hamburger)

Note tecniche:
- Fetch 200 libri in singola call, tutto client-side (filtro, sort, group)
- groupBooks: converte status key → label italiana per i group header
- PATCH auto-save su status e rating; note salvo esplicito solo se dirty
- StarRating: click stessa stella = clear (null rating)

---

### ✅ STEP 5 — Scanner ISBN
**Obiettivo:** Scansione camera + inserimento manuale

Tasks:
- [x] `ISBNScanner.jsx`: BarcodeDetector API (Chrome/Edge/Android)
- [x] Fallback `@ericblade/quagga2` per iOS Safari (dynamic import → chunk separato 155KB)
- [x] Permesso camera graceful: requesting / denied / error states
- [x] Preview live + viewfinder overlay + found flash
- [x] `ManualEntry.jsx`: input ISBN con validazione (10/13 cifre, strip trattini)
- [x] `AddBookModal.jsx`: portal modal — flow completo (choose → scan/isbn/manual → lookup → preview → import)
- [x] `StarRating.jsx`: componente shared (usato da AddBookModal e BookDetail)
- [x] Modalità inserimento manuale completa: tutti i campi + status/rating/notes
- [x] `AddBook.jsx`: page che monta il modal, onSaved → /books/:id

Files creati:
`frontend/src/components/ui/StarRating.jsx`,
`frontend/src/components/scanner/ISBNScanner.jsx`,
`frontend/src/components/scanner/ManualEntry.jsx`,
`frontend/src/components/books/AddBookModal.jsx`,
`frontend/src/pages/AddBook.jsx` (rewrite)

Note tecniche:
- Quagga2 dynamic import → Vite auto-split chunk, caricato solo su iOS (no BarcodeDetector)
- createPortal su document.body → modal si attacca fuori dal DOM del layout
- lookupError mostrato inline nello step scan/isbn-search (non interrompe il flusso)
- Back button: scan/isbn-search/manual → choose; preview → prevStep (scan o isbn-search)
- Bottom-sheet su mobile (sm:rounded-modal), border-radius solo top su mobile

---

### ✅ STEP 6 — Admin Panel
**Obiettivo:** Pannello admin per gestione utenti e contenuti

Tasks:
- [x] `Admin.jsx`: 3 tab (Statistiche | Utenti | Tutti i libri)
- [x] Lista utenti + toggle active/inactive + toggle role user↔admin
- [x] Vista "tutti i libri" con filtro per utente (reusa FilterBar/SortGroupBar/BookGrid)
- [x] Creazione utente da admin (modal porta con form)
- [x] Reset password utente (modal — POST /users/{id}/admin-reset-password)
- [x] Statistiche: stat card 6 metriche + bar chart generi + bar chart per utente
- [x] Backend: aggiunto endpoint `POST /users/{id}/admin-reset-password` (admin-only)

Files modificati:
`frontend/src/pages/Admin.jsx` (full rewrite),
`backend/routers/users.py` (aggiunto admin-reset-password endpoint)

---

### ✅ STEP 7 — Deploy
**Obiettivo:** Setup server pronto per produzione

Tasks:
- [x] `deploy/setup.sh`: installazione automatica (apt/dnf, venv, build, systemd, nginx, cron backup, admin interattivo)
- [x] `deploy/bibliotrack.service`: systemd unit con hardening (NoNewPrivileges, PrivateTmp, ProtectSystem)
- [x] `deploy/nginx.conf`: reverse proxy + cache copertine + SPA fallback + gzip + security headers
- [x] `deploy/backup.sh`: sqlite3 .backup hot-copy, keep 30gg, cron automatico
- [x] `backend/.env.example`: variabili documentate
- [x] Build frontend produzione: `npm run build` (già testato, 126 moduli)
- [x] README.md: completo — quick start, installazione prod, gestione servizio, backup, utilizzo, API

---

### ✅ STEP 8 — Dockerizzazione + Unraid
**Obiettivo:** Container Docker single-image pronto per Unraid

File creati/aggiornati:
- `Dockerfile` — multi-stage: node:20-alpine build + python:3.11-slim runtime + nginx; VITE_API_URL=/api
- `docker-compose.yml` — test locale con volume ./data e env vars
- `docker/nginx-internal.conf` — nginx porta 8080; /api/ → uvicorn:8000/ (strip prefix); covers da /data/covers
- `docker/supervisord.conf` — supervisor gestisce nginx + uvicorn in foreground
- `docker/entrypoint.sh` — mkdir /data/db|covers; check SECRET_KEY; crea admin se ADMIN_PASSWORD+DB nuovo
- `docker/build-and-push.sh` — buildx multi-arch (amd64+arm64) push su ghcr.io
- `docker/unraid-template.xml` — template Community Apps Unraid
- `DOCKER-UNRAID.md` — guida utente completa
- `frontend/src/pages/Login.jsx` — bugfix: `axios` → `client` (serve per VITE_API_URL=/api)

Note tecniche:
- VITE_API_URL bake-in build-time: dev='' (vite proxy), Docker='/api' (nginx strip)
- entrypoint.sh crea admin via Python inline su primo avvio (DB vuoto + ADMIN_PASSWORD set)
- COVERS_DIR e DATABASE_URL defaultano a /data/ in entrypoint se non overridden
- Unraid: 1 volume /data, porta 8080, SECRET_KEY obbligatoria

---

### ✅ AUDIT SICUREZZA — Post STEP 8
**Obiettivo:** Verifica standard minimi di sicurezza per uso in produzione

Vulnerabilità trovate e corrette:

| Gravità | Problema | Fix applicato |
|---|---|---|
| 🔴 CRITICO | `/auth/register` aperto — chiunque poteva creare admin | Endpoint **rimosso**; utenti creati solo via admin panel o entrypoint |
| 🔴 CRITICO | `role` settabile da client non autenticato nel payload register | Rimosso con l'endpoint |
| 🟠 ALTO | Refresh token passato come query param URL → loggato in nginx | `POST /auth/refresh` ora accetta `{ "token": "..." }` nel body JSON |
| 🟠 ALTO | Nessun minimo lunghezza password → password vuote accettate | Validator Pydantic: min 8 caratteri su `UserCreate`, `PasswordChange`, `AdminPasswordReset` |
| 🟠 ALTO | `SECRET_KEY` default non validata a runtime | Config validator: rifiuta chiavi < 32 char; `main.py` logga warning se default insicuro |
| 🟠 ALTO | `axios.post('/auth/refresh')` usava URL assoluto senza `VITE_API_URL` → 502 in Docker | `client.js`: usa `${API_BASE}/auth/refresh` con `API_BASE = import.meta.env.VITE_API_URL \|\| ''` |
| 🟡 MEDIO | Security headers mancanti in nginx Docker | CSP, Permissions-Policy aggiunti a `docker/nginx-internal.conf` e `deploy/nginx.conf` |
| 🟡 MEDIO | CORS origins hardcoded a localhost | `config.py`: `CORS_ORIGINS` configurabile via env var |

Accettabili (non corretti — app domestica):
- Token in `localStorage` (XSS vector teorico; fix richiederebbe httpOnly cookies)
- No rate limiting su `/auth/login` (brute force; richiederebbe Redis) — **superato da STEP 14 (2026-10-23)**, in memoria senza Redis
- No HTTPS di default (documentato — attivare con certbot)

Files modificati:
`backend/routers/auth.py` (rimosso /register, /refresh → body),
`backend/schemas/user.py` (password validator min 8),
`backend/routers/users.py` (password validator su AdminPasswordReset),
`backend/config.py` (CORS_ORIGINS, SECRET_KEY validator),
`backend/main.py` (CORS da config, warning SECRET_KEY default),
`frontend/src/api/client.js` (refresh usa API_BASE + body),
`docker/nginx-internal.conf` (CSP + security headers),
`deploy/nginx.conf` (CSP + security headers),
`deploy/setup.sh` (admin creation via Python, non curl /register),
`backend/tests/*` (35/35 pass — test aggiornati, rimosso test /register, aggiunto test refresh body)

---

## Modello Dati

### User
```python
id: int (PK)
username: str (unique)
email: str (unique)
hashed_password: str
role: enum('admin', 'user')
is_active: bool
created_at: datetime
last_login: datetime
```

### Book
```python
id: int (PK)
isbn: str (nullable, indexed)
title: str
author: str              # "Cognome, Nome" o multipli
authors: JSON            # lista autori strutturata
publisher: str
edition: str
year: int
language: str
genre: str
description: text
cover_path: str          # path locale o URL esterno
pages: int
rating: int (1-5, nullable)  # valutazione personale
notes: text              # note private utente
status: enum('read', 'reading', 'to_read', 'abandoned')
added_at: datetime
updated_at: datetime
owner_id: int (FK → User)
loans: relationship(Loan)  # derivato, non campo DB
```

### Borrower
```python
id: int (PK)
name: str (lowercase+strip, unique per owner)  # usato per dedup
display_name: str                               # come inserito dall'utente
owner_id: int (FK → User, CASCADE)
created_at: datetime
# indice unico: (name, owner_id)
```

### Loan
```python
id: int (PK)
book_id: int (FK → Book, CASCADE)    # eliminazione libro → elimina loan
borrower_id: int (FK → Borrower, RESTRICT)  # non si elimina borrower con loan
owner_id: int (FK → User, CASCADE)
loaned_at: datetime
returned_at: datetime (nullable)     # NULL = prestito attivo
notes: text (nullable)
```

---

## Permessi

| Azione | admin | user |
|---|---|---|
| CRUD propri libri | ✅ | ✅ |
| CRUD libri altrui | ✅ | ❌ |
| Gestione utenti | ✅ | ❌ |
| Vista tutti i libri | ✅ | ❌ |
| Cambio tema | ✅ | ✅ |

---

## Temi CSS (variabili root)

### Light (brillante)
```css
--bg-primary: #ffffff
--bg-secondary: #f0f4f8
--accent: #2563eb
--text-primary: #1e293b
```

### Dark (pastello)
```css
--bg-primary: #1e1e2e
--bg-secondary: #181825
--accent: #89b4fa
--text-primary: #cdd6f4
```

### Catppuccin Light (Latte)
```css
--bg-primary: #eff1f5
--bg-secondary: #e6e9ef
--accent: #1e66f5
--text-primary: #4c4f69
```

### Catppuccin Dark (Mocha)
```css
--bg-primary: #1e1e2e
--bg-secondary: #181825
--accent: #cba6f7
--text-primary: #cdd6f4
```

---

### ✅ STEP 9 — ISBN Lookup: fallback IBS.it + logging cascade
**Obiettivo:** Coprire ISBN italiani non presenti in SBN/OpenLibrary/Google Books

Tasks:
- [x] Level 5 cascade: query Algolia di IBS.it (chiavi pubbliche embedded nel loro frontend JS)
- [x] Parser `_parse_ibs_algolia_hit`: titolo, autori, editore, anno, copertina 400px, genere
- [x] Match esatto per EAN (la query Algolia è fuzzy — filtro anti falsi positivi)
- [x] Logging dettagliato a ogni livello del cascade (livello, source, hit/miss/error, elapsed)
- [x] Log ERROR finale con sommario di tutti i livelli se lookup fallisce
- [x] Messaggio errore 404 frontend aggiornato: cita solo Open Library e Google Books
- [x] 40/40 test pass

Files modificati:
`backend/services/isbn_lookup.py` (Level 5 Algolia, logging cascade completo),
`backend/routers/isbn.py` (log 404 esplicito, detail message coerente),
`frontend/src/components/books/AddBookModal.jsx` (errore 404 aggiornato)

Note tecniche:
- IBS.it è SPA React: il contenuto ricerca è caricato via Algolia, non nell'HTML iniziale → JSON-LD scraping inutile
- Algolia AppID: `FBVFK8AIGY`, API key: `460ca8aeaa21b30a35784e7125bfca37`, index: `prd_IBS`
- Cover URL pattern IBS: `https://www.ibs.it/images/{isbn}_0_0_400_0_0.jpg`
- Language hardcoded a `ita` per tutti i risultati IBS (catalogo solo italiano)
- IBS non è citato nell'UI — se trova il libro appare normalmente; se fallisce l'utente vede solo "Open Library / Google Books"
- Filter Algolia: `productType:ITBOOK` per escludere ebook e accessori

### ✅ FIX — Scanner barcode Android (BarcodeDetector)
**Problema:** Camera si avviava ma non rilevava mai barcode; nessun autofocus al cambiamento distanza.

Root cause e fix:

| Causa | Fix |
|---|---|
| Nessun autofocus continuo | `track.applyConstraints({ advanced: [{ focusMode: 'continuous' }] })` dopo stream acquisito |
| `BarcodeDetector.detect(<video>)` inaffidabile su Android | Canvas off-screen: `drawImage(video)` → `detect(canvas)` (frame statico più affidabile) |
| RAF a 60fps: detect() flood impedisce focus | Throttle 250ms + `scanActiveRef` per evitare detect() sovrapposti |
| `facingMode: 'environment'` hard fallisce su alcuni device | Cambiato in `{ ideal: 'environment' }` |
| `play()` chiamato prima di `loadedmetadata` | Attende evento `loadedmetadata` → videoWidth/videoHeight validi all'avvio loop |

Files modificati:
`frontend/src/components/scanner/ISBNScanner.jsx` (solo path BarcodeDetector; QuaggaJS invariato)

Note tecniche:
- Canvas ref aggiunto (`canvasRef`) — nascosto nell'UI, usato solo per snapshot
- `scanActiveRef` previene chiamate detect() post-cleanup (race condition su unmount)
- Build: 126 moduli, no errori

---

### ✅ FIX — Scanner barcode Firefox/iOS (QuaggaJS)
**Problema:** Stessi sintomi del fix BarcodeDetector — camera attiva ma nessuna detection, nessun autofocus.

Root cause e fix:

| Causa | Fix |
|---|---|
| Nessun autofocus continuo | Dopo `Quagga.start()`: trova `<video>` iniettato da Quagga in `containerRef` → `applyConstraints({ focusMode: continuous })` sul track |
| Scan a framerate nativo (30-60fps) → CPU flood, no focus | `frequency: 5` nella config Quagga → ~5 frame/sec |
| `numOfWorkers: 0` → main thread bloccato ad ogni frame | `Math.min(navigator.hardwareConcurrency, 2)` worker quando disponibili |

Files modificati:
`frontend/src/components/scanner/ISBNScanner.jsx` (solo path QuaggaJS; BarcodeDetector invariato)

Note tecniche:
- Autofocus applicato tramite DOM (`containerRef.querySelector('video')`) — non dipende da API interne Quagga
- Aggiunti `width/height: { ideal: 1280/720 }` ai constraints Quagga per compatibilità camera Android
- Build: 126 moduli, no errori

### ✅ FIX — Scanner barcode: misread prima cifra + ISBN in messaggio errore
**Problema:** Scanner leggeva barcode errato (prima cifra sbagliata, es. 9→7, 9→0). ISBN non visibile nel messaggio di errore 404.

Root cause e fix:

| Causa | Fix |
|---|---|
| Frame mosso/sfocato produce prima cifra errata | Validazione checksum EAN-13/EAN-8/ISBN-10 — un digit sbagliato rompe quasi sempre il checksum → scartato subito |
| Singolo frame scorretto supera checksum | 2 letture consecutive identiche (`CONFIRM_NEEDED=2`) richieste prima di accettare |
| ISBN non visibile in caso di errore lookup | Messaggio 404 aggiornato: `"ISBN {isbn} non trovato…"` per verifica manuale |

Verifica: `_validateEAN13('7788809935358')` → `false`, `_validateEAN13('9788809935358')` → `true`

Files modificati:
`frontend/src/components/scanner/ISBNScanner.jsx` (checksum + confirm, entrambi i path),
`frontend/src/components/books/AddBookModal.jsx` (ISBN nel messaggio 404)

Note tecniche:
- `isValidChecksum()`: dispatcher su EAN-13 / EAN-8 / ISBN-10 in base alla lunghezza
- `lastCodeRef` + `confirmRef` resettati in cleanup per evitare stato stale
- Delay aggiunto: ~500ms BarcodeDetector (2×250ms), ~400ms Quagga (2×200ms a 5fps)
- Build: 126 moduli, no errori

### ✅ STEP 10 — Icone + PWA Manifest
**Obiettivo:** Favicon browser, icona home screen iOS/Android, PWA manifest, icona Docker Unraid

Tasks:
- [x] Resize icone da sorgente 1024×512px con Pillow (ImageMagick non disponibile su Windows)
- [x] `frontend/public/icon-512.png` — 512×512 PWA splash + sorgente
- [x] `frontend/public/icon-192.png` — 192×192 PWA Android
- [x] `frontend/public/apple-touch-icon.png` — 180×180 iOS home screen
- [x] `frontend/public/favicon.ico` — 32×32 browser tab
- [x] `frontend/public/manifest.webmanifest` — PWA standalone, theme_color #cba6f7, background #1e1e2e
- [x] `docker/icon.png` — 128×128 icona Unraid Docker UI
- [x] `frontend/index.html` — meta description, theme-color, favicon, apple-touch-icon, manifest link
- [x] `docker/unraid-template.xml` — `<Icon>` URL aggiornato a `diegoperu/bibliotrack`
- [x] Build: 126 moduli, no errori; tutti i file presenti in `dist/`

Files creati/modificati:
`frontend/public/favicon.ico`, `frontend/public/icon-192.png`, `frontend/public/icon-512.png`,
`frontend/public/apple-touch-icon.png`, `frontend/public/manifest.webmanifest`,
`docker/icon.png`, `frontend/index.html`, `docker/unraid-template.xml`

Note tecniche:
- ImageMagick assente su Windows → usato Pillow (`pip install Pillow` su Python 3.14 locale)
- Anti-FOUC script in `index.html` preservato intatto
- `manifest.webmanifest`: `purpose: maskable` su icon-512 per Android adaptive icons
- Unraid template: `<Icon>` punta a raw GitHub `diegoperu/bibliotrack/main/docker/icon.png`

### ✅ AUDIT SICUREZZA — Post Step 10

| Gravità | Problema | Esito |
|---|---|---|
| 🟡 BASSO | Algolia keys hardcoded in `isbn_lookup.py` | **Accettabile** — chiavi read-only pubbliche embedded nel JS di IBS.it, visibili a ogni browser. Non sono segreti BiblioTrack. Documentato nel codice. |
| 🟡 BASSO | `manifest.webmanifest` senza Cache-Control esplicito in nginx | **Fixato** — aggiunto `location = /manifest.webmanifest { add_header Cache-Control "no-cache"; }` in entrambi i nginx (Docker + deploy) |
| ✅ OK | Anti-FOUC script `localStorage` → `setAttribute('data-theme', t)` | `setAttribute` non esegue codice. Safe. |
| ✅ OK | ISBN nel messaggio 404 (template literal) | Testo puro, non innerHTML. Nessun XSS. |
| ✅ OK | ISBN → Algolia (JSON body) dopo validazione `\d{13}` | Nessun SSRF — URL hardcoded, ISBN solo nel body. |
| ✅ OK | CSP e manifest | `manifest-src` fallback su `default-src 'self'` copre `/manifest.webmanifest`. |
| ✅ OK | `connect-src 'self'` in CSP | Copre chiamate API anche in modalità standalone PWA (stessa origine). |

Nessuna vulnerabilità critica o alta introdotta. Un solo fix applicato (`manifest.webmanifest` cache).

Files modificati:
`docker/nginx-internal.conf`, `deploy/nginx.conf`

### ✅ FIX — Libreria admin mostrava libri di tutti gli utenti
**Problema:** Admin vedeva i libri di tutti gli utenti nella propria libreria personale.

Root cause e fix:

| Causa | Fix |
|---|---|
| `GET /books/` saltava `owner_id` filter per admin → restituiva tutti i libri | Filtro `owner_id` sempre attivo; aggiunto param `all_users=true` (admin-only) per pannello admin |
| Admin panel chiamava `GET /books/` senza distinzione | `Admin.jsx`: aggiunto `all_users: true` nei params del fetch "tutti i libri" |

Files modificati:
`backend/routers/books.py` (logica filtro), `frontend/src/pages/Admin.jsx` (param fetch)

Note tecniche:
- `all_users=true` ignorato se chiamato da utente non-admin (condizione `and current_user.role == UserRole.admin`)
- Libreria personale (`Library.jsx`) non passa `all_users` → admin vede solo i propri libri
- 40/40 test pass

### ✅ STEP 11 — Gestione Prestiti
**Obiettivo:** Sistema completo di prestiti libri a persone

Tasks:
- [x] `backend/models/loan.py`: tabelle `borrowers` (unico per name+owner) e `loans` (CASCADE su book, RESTRICT su borrower)
- [x] `backend/schemas/loan.py`: BorrowerOut, BorrowerSuggestion, LoanOut, LoanCreate, LoanReturn, BorrowerDetail, `loan_to_out()` helper
- [x] `backend/schemas/book.py`: aggiunto `is_on_loan: Optional[bool]` a BookResponse, `BookDetailResponse` con `active_loan`
- [x] `backend/routers/loans.py`: GET /loans, GET /loans/active, GET /loans/borrowers, GET /loans/borrowers/{id}, POST /loans, PUT /loans/{id}/return
- [x] `backend/routers/books.py`: GET /books/{id} aggiornato con `active_loan`, GET /books/{id}/loans (storico), `with_loan_status` param su lista
- [x] `backend/main.py`: registrato `loans.router`
- [x] `backend/tests/test_loans.py`: 18 test (58/58 totali pass)
- [x] `frontend/src/components/loans/LoanModal.jsx`: modal presta + autocomplete borrower (debounce 300ms)
- [x] `frontend/src/pages/Loans.jsx`: tab Attivi (più vecchio prima) + tab Per persona (accordion, ordinato per attivi desc)
- [x] `frontend/src/pages/BookDetail.jsx`: sezione prestiti — badge attivo + "Segna restituito" + storico + "Presta questo libro"
- [x] `frontend/src/components/books/BookCard.jsx`: badge "📤 Prestato" se `book.is_on_loan`
- [x] `frontend/src/components/books/BookList.jsx`: badge "📤 Prestato" se `book.is_on_loan`
- [x] `frontend/src/components/layout/Sidebar.jsx`: voce "Prestiti" con icona 📤
- [x] `frontend/src/App.jsx`: route `/loans`
- [x] `shared/export-schema.md`: versione 2 documentata (LoanExport)
- [x] `shared/export-schema.v2.json`: JSON Schema draft-07 (v1 invariato)

Note tecniche:
- Borrower normalizzato lowercase+strip → deduplicazione case-insensitive
- `ondelete="CASCADE"` su book_id: eliminazione libro elimina storico prestiti (documentato nel codice)
- `ondelete="RESTRICT"` su borrower_id: non si può eliminare Borrower con loan associati
- Loan immutabile via API: nessun DELETE endpoint esposto
- `GET /loans/borrowers` ritorna `BorrowerOut` (con conteggi) — usato sia da autocomplete che da tab Per persona
- Conteggi borrower calcolati con batch query (2 query totali, non N+1)
- `with_loan_status=true` su `GET /books`: batch subquery per `is_on_loan`, 0 N+1
- `joinedload(Loan.book, Loan.borrower)` su tutte le query loan principali
- `GET /loans/borrowers`: ordinato per display_name; frontend "Per persona" ri-ordina per active_loan_count desc
- Build: 128 moduli, no errori

### ✅ STEP 12 — Export/Import Backend Selfhosted (ZIP)
**Obiettivo:** Backup/portabilità libreria — endpoint indipendenti da mobile, riusabili da STEP MOBILE-5

Tasks:
- [x] `backend/schemas/export.py`: `BookExport`, `LoanExport`, `ExportBundle`, `ImportResult` (schema v2, coerente con `shared/export-schema.v2.json`)
- [x] `backend/services/export_service.py`: `build_export_zip()` + `import_export_zip()`
- [x] `backend/routers/books.py`: `GET /books/export` (streaming zip), `POST /books/import` (multipart upload)
- [x] `backend/tests/test_export.py`: 8 test (66/66 totali pass)

Decisioni:
- **Formato: ZIP** (`export.json` + `covers/{isbn}.ext`), non solo URL — backup self-contained, funziona offline, non dipende da Open Library/IBS ancora online in futuro
- `cover_url` sempre presente nel JSON come fallback (derivato da OpenLibrary se cover locale non disponibile), usato se lo zip non contiene l'immagine
- Dedup import: stesse regole di `export-schema.md` (isbn match, altrimenti title+author case-insensitive) → skip silenzioso
- `schema_version` sconosciuto/futuro → warning in `errors[]`, importa comunque i campi noti
- Root-level `borrowers[]` NON incluso (derivabile dai `loans[]` dei libri, come da schema v2 — coerente con `additionalProperties: false` in `export-schema.v2.json`)

Audit sicurezza (durante implementazione, non a posteriori):
| Gravità | Problema | Fix |
|---|---|---|
| 🔴 ALTO | `isbn` dal JSON importato passato non validato a `download_cover()` → `covers_dir / f"{isbn}.jpg"` → **path traversal / arbitrary file write** se isbn contiene `../` | `isbn` normalizzato + validato con `is_valid_isbn()` (stesso validator di `services/isbn_lookup.py`); se non valido, trattato come `None` (libro importato comunque, senza isbn) |
| 🟡 MEDIO | Nessun limite dimensione upload → DoS con file enorme | Cap 50MB su `POST /books/import`, HTTP 413 se superato |
| ✅ OK | Nome file cover nello zip (`covers/{isbn}.*`) scritto su disco con `Path(cover_entry).name` | `.name` scarta sempre i componenti di directory — zip-slip non sfruttabile anche se il nome entry contenesse `../` |
| ✅ OK | Route ordering `/books/export`, `/books/import` prima di `/books/{book_id}` | Evita che `book_id: int` intercetti erroneamente il path letterale |

Files creati/modificati:
`backend/schemas/export.py` (nuovo), `backend/services/export_service.py` (nuovo),
`backend/routers/books.py` (route export/import + guardia dimensione),
`backend/tests/test_export.py` (nuovo, 8 test incl. 2 di regressione sicurezza)

---

### ✅ STEP MOBILE-1 — Scaffold Capacitor + SQLite locale
**Obiettivo:** Progetto Capacitor separato in `mobile/`, non tocca `backend/`/`frontend/`. Vedi `shared/MOBILE-ROADMAP.md`.

Decisioni prese prima di partire:
- Piattaforme: solo Android per ora (`npx cap add android`) — iOS rimandato (serve Mac/Xcode, non nel focus attuale)
- Schema SQLite include già `borrowers`/`loans` (non solo `books`) — evita una migrazione futura quando arriverà la UI prestiti su mobile; export-schema v2 le prevede già
- MOBILE-1 = solo scaffold + SQLite + UI components + inserimento manuale. Niente scanner, niente cascade ISBN (MOBILE-2), niente export/import/backup (MOBILE-3/4), niente UI prestiti (schema pronto, UI rimandata)

Tasks:
- [x] `mobile/package.json`, `vite.config.js`, `tailwind.config.js`, `postcss.config.js`, `index.html` — stessa toolchain di `frontend/` (Vite 5, React 18, Tailwind 3, Zustand 4)
- [x] `mobile/capacitor.config.json` — appId `it.diegoperu.bibliotrack`, webDir `dist`
- [x] `npm install` + `npx cap add android` + `npx cap sync android` — eseguiti, funzionanti (Node 26, npm 11)
- [x] `mobile/src/db/schema.js` + `database.js` — tabelle `books`, `borrowers`, `loans` (stessa forma del modello backend, senza `owner_id`), `SQLiteConnection` singleton
- [x] `mobile/src/stores/bookStore.js` — CRUD via SQLite (init/addBook/updateBook/deleteBook), whitelist colonne aggiornabili
- [x] `mobile/src/stores/themeStore.js` — identico al web, storage key separata (`bibliotrack-mobile-theme`)
- [x] `mobile/src/lib/bookUtils.js` — identico al web; `getCoverUrl` adattato (solo URL http(s) diretti, no proxy `/static/`)
- [x] Componenti copiati verbatim (nessuna dipendenza da `api/client.js`): `StarRating`, `ThemeSwitcher`, `FilterBar`, `SortGroupBar`, `BookCard`, `BookGrid`, `BookList`
- [x] `mobile/src/components/books/AddBookModal.jsx` — riscritto: solo inserimento manuale (no step scan/isbn-search), scrive su `bookStore.addBook()`
- [x] `mobile/src/pages/Library.jsx`, `BookDetail.jsx` (senza sezione prestiti), `Settings.jsx` (tema + info) — riscritti su `bookStore`
- [x] `mobile/src/components/layout/Layout.jsx` — header minimale (titolo + link impostazioni), niente sidebar/admin
- [x] `mobile/src/App.jsx` — `HashRouter` (non `BrowserRouter`: necessario per webview Capacitor su reload)
- [x] Build verificata: `npm run build` → 71 moduli, no errori

Audit sicurezza:
| Gravità | Problema | Fix |
|---|---|---|
| 🟡 BASSO | `bookStore.updateBook()` costruiva `SET col = ?` da `Object.keys(fields)` non filtrate | Whitelist `UPDATABLE_COLUMNS` — chiamanti attuali passano solo chiavi fisse, ma chiude la porta a futuri usi con chiavi non controllate |
| ✅ OK | `npm audit`: 4 vuln (esbuild via vite, tar via `@capacitor/cli`) | Entrambe dev/build-tooling, mai in bundle prod; stesso esbuild/vite già accettato in `frontend/` — nessun nuovo rischio |
| ✅ OK | Cover da URL utente (`cover_path`) renderizzata in `<img src>` | Non è innerHTML, nessun XSS; stesso comportamento già accettato nel form manuale web |
| ✅ OK | SQLite locale non cifrato (`androidIsEncryption: false`) | Coerente con selfhosted (nessuna cifratura a livello campo); sandboxing per-app di Android è la protezione esistente |

Non fatto (limite ambiente): build/run reale su emulatore/device — richiede Android Studio + SDK (`ANDROID_HOME`) non presenti in questo ambiente. Scaffold e `android/` generati e sincronizzati; verifica reale rimandata a quando l'utente apre il progetto in Android Studio.

Files creati: intero albero `mobile/` (nuovo), nessuna modifica a `backend/` o `frontend/`.

---

### ✅ STEP 13 — UI Export/Import su web (Backup)
**Obiettivo:** Esporre `GET /books/export` / `POST /books/import` (STEP 12) con una pagina web — decisione presa di farla prima di continuare col mobile (MOBILE-2 messo in coda), per dare backup reale subito e validare il contratto zip con uso vero.

Tasks:
- [x] `frontend/src/pages/Backup.jsx`: sezione Esporta (bottone → blob download, filename da `Content-Disposition`) + sezione Importa (file input zip → multipart POST, mostra imported/skipped/errors)
- [x] `frontend/src/App.jsx`: route `/backup` (protetta, non admin-only — ogni utente esporta/importa solo i propri libri)
- [x] `frontend/src/components/layout/Sidebar.jsx`: voce nav "Backup" con icona 💾
- [x] `frontend/src/components/layout/Header.jsx`: titolo pagina per `/backup`
- [x] Build verificata: 129 moduli, no errori
- [x] Verifica end-to-end reale (non solo unit test): backend avviato su porta di test, utente/libro creati, `GET /books/export` → zip valido con header `Content-Disposition` nel formato atteso dal parsing regex di `Backup.jsx`, `POST /books/import` → stesso zip due volte → `{imported:0, skipped:1, errors:[]}` la seconda volta (dedup corretto). Dati di test rimossi a fine verifica, DB dev locale ripulito.

Non verificato: il click reale in browser (nessun tool di browser automation disponibile in questo ambiente) — solo il contratto HTTP che la pagina consuma è stato validato end-to-end.

Files modificati: `frontend/src/pages/Backup.jsx` (nuovo), `frontend/src/App.jsx`, `frontend/src/components/layout/Sidebar.jsx`, `frontend/src/components/layout/Header.jsx`. Nessuna modifica backend (STEP 12 già completo).

---

### ✅ AUDIT SICUREZZA PROFONDO — Post STEP 13
**Scope:** intero progetto (backend, frontend, mobile, nginx, Docker). Ogni fix verificato con test.

| Gravità | Problema | Fix |
|---|---|---|
| 🔴 ALTO | **SSRF via import**: `cover_url` dal JSON caricato passato a `download_cover()` → il server faceva GET verso URL arbitrari (rete interna, 169.254.169.254, ecc.) e salvava la risposta come cover scaricabile → primitiva di lettura della rete interna | `_is_safe_cover_url()` in `export_service.py`: solo http/https + risoluzione DNS + reject IP non globali (privati/loopback/link-local). Residuo noto: TOCTOU DNS-rebinding tra check e fetch — accettato per app domestica |
| 🔴 ALTO | **Delete libro con storico prestiti → 500**: `Book.loans` senza cascade ORM → `UPDATE loans SET book_id=NULL` → NOT NULL violation. Il CASCADE dichiarato nel modello non è mai scattato perché **SQLite non applica FK senza `PRAGMA foreign_keys=ON`** (mai attivato). Stessa causa: delete utente con prestiti falliva; RESTRICT su borrower mai applicato | `database.py`: `PRAGMA foreign_keys=ON` per connessione; `Book.loans`: `cascade="all, delete-orphan"`. Verificato empiricamente: delete libro → loans rimossi; delete utente → books+loans+borrowers rimossi, zero orfani |
| 🟠 MEDIO | **Zip bomb su import**: cap 50MB solo sulla dimensione compressa; `zf.read()` senza limite sul decompresso → esaurimento RAM/disco con zip artigianale | Cap decompresso da header zip (`getinfo().file_size`, applicato da Python in lettura): 20MB per `export.json`, 10MB per cover; cover oversize → skip con fallback |
| 🟠 MEDIO | **Admin vedeva prestiti di tutti in /loans** (pagina personale) — stessa classe del bug libreria admin già fixato (c649fa1); comportamento era pure codificato in un test | `_base_loan_query` filtra sempre per owner; admin mantiene accesso ai singoli prestiti altrui via `_get_loan_or_403` / `GET /books/{id}/loans`. Test invertito |
| 🟠 MEDIO | **nginx `client_max_body_size 10M`** vs cap import 50MB → upload zip >10MB respinti dal proxy con 413 prima di arrivare al backend | 60M in entrambi i config (docker + deploy) |
| 🟠 MEDIO | **`/loans` assente dal regex API in `deploy/nginx.conf`** → su deploy bare-metal tutte le chiamate loans ricevevano index.html (SPA fallback) — feature prestiti rotta | Aggiunto `loans` al location regex. (Docker non affetto: usa prefix `/api/`) |
| 🟡 BASSO | **Header sicurezza persi su asset**: `add_header` in un location nginx cancella quelli ereditati dal server block → covers/JS/CSS/manifest serviti senza `nosniff` (il commento nel config affermava il contrario) | `X-Content-Type-Options nosniff` ripetuto nei 3 location interessati di entrambi i config |
| 🟡 BASSO | **User enumeration via timing su login**: username inesistente → risposta ~200ms più rapida (bcrypt saltato) | Confronto con hash dummy quando l'utente non esiste (`_DUMMY_HASH` in `auth.py`) |

Verificati e OK (nessuna azione): JWT `algorithms` pinnata (no alg confusion), token type check access/refresh, permessi users.py (no privilege escalation via PATCH: role/is_active bloccati per non-admin), path traversal import già mitigato (STEP 12), StaticFiles no traversal, CORS con bearer token (no cookie → CSRF non applicabile), mobile bookStore parametrizzato + whitelist colonne, entrypoint non logga password, Algolia keys pubbliche (già documentato).

Accettati (invariati, app domestica): token in localStorage, no rate limiting login, no rotazione refresh token, HTTPS opzionale via certbot, `unsafe-inline`/`unsafe-eval` in CSP (richiesti da Vite/React), DNS rebinding TOCTOU su SSRF guard.

Nota deploy: DB esistenti creati con FK off possono contenere righe orfane pregresse — il pragma non le valida retroattivamente, le nuove operazioni sì.

Files modificati:
`backend/database.py` (FK pragma), `backend/models/book.py` (cascade ORM),
`backend/services/export_service.py` (SSRF guard + cap decompressi),
`backend/routers/loans.py` (owner filter), `backend/routers/auth.py` (timing),
`docker/nginx-internal.conf`, `deploy/nginx.conf` (body size, loans regex, nosniff),
`backend/tests/test_loans.py` (+2 test), `backend/tests/test_export.py` (+2 test)
Test: **69/69 pass**

---

### 🔍 CHECK CVE — 2026-10-23
**Scope:** dipendenze Python (backend), npm (frontend, mobile), immagini base Docker. Fonti: `npm audit` sui lockfile, OSV.dev (`querybatch`) sulle versioni Python installate localmente, endoflife.date. Nessuna modifica al codice — solo report; decisioni in `DOMANDE.md` D1–D7.

| Gravità nel contesto | Componente | CVE / advisory | Raggiungibile? | Fix |
|---|---|---|---|---|
| 🟠 MEDIO | starlette 1.2.0 + python-multipart 0.0.29 | CVE-2026-54283 (limiti form urlencoded ignorati), CVE-2026-53540/53539/53538/53537 | **Sì**, non autenticato: `/auth/login` usa `OAuth2PasswordRequestForm` (urlencoded). Mitigato in parte da nginx `client_max_body_size 60M` | fastapi 0.161.1 (starlette 1.9.0), multipart 0.0.32 — D2 |
| 🟠 MEDIO | certifi 2026.5.20 | GHSA-6q48-6c7w-9gw2 (root emSign con intermedie compromesse) | Sì: fetch in uscita (ISBN, copertine, SSRF guard non c'entra) | 2026.10.19 — D2 |
| 🟠 MEDIO (solo dev) | vite 5.4.21 / esbuild 0.21.5 | GHSA-fx2h-pf6j-xcff (fs.deny bypass Windows), GHSA-67mh-4wv8-2f99, launch-editor | Sì su macchina dev: `host: true` espone dev server in LAN. Mai in produzione | Vite 8 (major) o `host` localhost — D5 |
| 🟡 BASSO (oggi) / 🔴 CRITICO (a rilascio) | @capacitor/android 6.2.1 | CVE-2026-103922 | No: nessun APK distribuito | 6.2.2 — D6 |
| 🟡 BASSO | python-jose 3.5.0 (+ ecdsa, pyasn1, rsa) | CVE-2024-33663/CVE-2026-85394, CVE-2024-23342, CVE-2026-59884/5/6 | No: HS256 simmetrico, `algorithms` pinnato, nessuna chiave asimmetrica/ASN.1 | nessun fix jose/ecdsa → PyJWT — D3 |
| 🟡 BASSO | axios 1.16.1 (bundle) | ~20 GHSA (proto-pollution gadget, Node adapter, HTTP/2, proxy, ReDoS) | Quasi no: in browser usa XHR; nessuna sorgente di prototype pollution nota | 1.20.0 — D4 |
| 🟡 BASSO | react-router-dom 6.30.3 (bundle) | CVE-2026-53668, GHSA-2j2x/-wrjc/-337j | No: navigate solo verso path costanti/ID numerici, no SSR | 6.30.6 (2 advisory solo v7) — D4 |
| 🟡 BASSO | anyio 4.13.0, urllib3 2.7.0, cryptography 48.0.0, pydantic-settings 2.14.1 | CVE-2026-63374, CVE-2026-97687/8/9, OpenSSL wheel + CVE-2026-69247/8/9, CVE-2026-58203 | No/marginale: no TLSStream diretto, urllib3 solo via requests (non usato dall'app), no PKCS#7/X.509, no `secrets_dir` | D2 |
| 🟡 BASSO | Build tooling (tailwind 3/braces/micromatch, postcss, browserslist, nanoid, sharp via quagga2, tar/xmldom via @capacitor/cli) | vari DoS/path traversal | No: solo build, input fidati; sharp non entra nel bundle browser | `npm audit fix` non-breaking — D4/D6 |
| 🟡 BASSO | `node:20-alpine` (build stage) | EOL 2026-04-30 | Solo build | `node:22-alpine` — D7 |

Problemi strutturali emersi:
- `backend/requirements.txt` con `>=` → nessun lockfile Python; locale e Docker hanno versioni diverse (D1)
- Pacchetti OS dell'immagine Docker non scansionati (Docker/trivy assenti in questo ambiente) (D7)

Nessuna vulnerabilità critica/alta raggiungibile in produzione.

**Correzione 2026-10-23 (info utente):** l'istanza è **già online su internet** con dominio proprio, protetta solo dal login dell'app (Authelia previsto ma non ancora operativo). Conseguenze:
- DoS non autenticato su `/auth/login` (starlette/multipart) è raggiungibile da internet → D2 diventa prioritario
- I rischi "accettati per app domestica" (no rate limiting login, token in localStorage, no rotazione refresh) vanno rivalutati per esposizione pubblica → D8
- Versioni effettive nel container sconosciute (dipendono dalla data del build, `>=`) → D9
- Hostname pubblico volutamente NON scritto in questo file (repo pubblico su GitHub)
- **Produzione (D9, `pip freeze` container `BiblioTrack`, immagine buildata 2026-07-09):** starlette 1.3.1 e python-multipart 0.0.32 già fixati → DoS login NON presente. Vuln residue: certifi 2026.6.17 (emSign, fix 2026.10.19), anyio 4.14.1 (CVE-2026-63349/64847/63374, non raggiungibili: no `run_process`, no TLSStream diretto), cryptography 49.0.0 (CVE-2026-69247 PKCS#7, non usato), python-jose/ecdsa (non sfruttabili con HS256). Frontend: lockfile invariato dal 2026-05-29 → bundle con axios 1.16.1 / react-router 6.30.3 (basso). `pytest` installato nell'immagine runtime (dipendenza dev in produzione). Pacchetti OS immagine non scansionati. → Redeploy urgente non necessario; rischio principale = D8 (brute force login)
- TLS: terminato da Nginx Proxy Manager con redirect HTTPS + HSTS (D10). Catena: NPM → nginx interno container :8080 → uvicorn :8000. Immagine in uso `bibliotrack:latest` buildata localmente sull'Unraid (id `3141151a1eae`), non da ghcr.io

---

### ✅ STEP 14 — Rate limiting login (D8)
**Obiettivo:** proteggere il login esposto su internet da brute force finché Authelia non è operativo (e anche dopo, come difesa in profondità).

Decisioni (2026-10-23, DOMANDE.md D8): limiter interno senza nuove dipendenze; per IP 10 fallimenti/15 min, per username 5/15 min (anche username inesistenti → nessuna enumeration), blocco 15 min, risposta 429 + `Retry-After`; esteso a change-password (5/15 min per user id).

Implementazione:
- `services/login_limiter.py`: `FailureLimiter` (finestra mobile, blocco temporaneo, lock per threadpool, max 10k chiavi con eviction prima delle scadute poi LRU, chiavi troncate a 128 char). Stato in memoria: valido solo con `--workers 1` (attuale)
- `/auth/login`: controllo blocco PRIMA di bcrypt; fallimento → conta IP e username; successo → azzera solo username (non IP); log `login_blocked`/`login_failed` con solo IP (`%r`, niente username)
- `change-password`: stesso schema, chiave = user id
- IP client: da uvicorn (`proxy_headers` attivo di default) + env `FORWARDED_ALLOW_IPS` (nativa uvicorn, supporta CIDR). Verificato col middleware reale: XFF falsificato dal client ignorato. Aggiunta a `docker/unraid-template.xml`, `docker-compose.yml`, guida in `DOCKER-UNRAID.md`

Bug trovato e corretto nello stesso step: bcrypt 5 solleva `ValueError` per password > 72 byte → `/auth/login` dava 500 (non autenticato) e il tentativo sfuggiva al conteggio. `verify_password` ora ritorna False oltre 72 byte; `_validate_password` rifiuta > 72 byte (422 invece di 500 su create/change/reset).

Test: **85/85 pass** (+16: 8 unit limiter con clock finto, 8 integrazione login/change-password/72 byte).

Residui noti: stato perso al riavvio container (il blocco riparte da zero); un attaccante può tenere bloccato un account noto a cicli di 15 min (accettato, D8); se `FORWARDED_ALLOW_IPS` non è impostato dietro NPM, il limite IP diventa globale → D11.

Decisioni D1–D7 (2026-10-23): tutte opzione A, vedi `DOMANDE.md`. Piano esecuzione: (1) D1 lockfile uv + requirements-dev; (2) D2 upgrade backend; (3) D3 PyJWT [Opus]; (4) D4 frontend; (5) D5 Vite host; (6) D6 Capacitor 6.2.2; (7) D7 Docker. Ancora aperte: D12, D13.

Verifica in produzione (2026-10-23): con `FORWARDED_ALLOW_IPS=127.0.0.1,172.17.0.1` il log `login_failed` mostra l'IP pubblico reale del client → catena proxy corretta (prima della variabile mostrava `172.17.0.1`).

Bug frontend trovato durante la verifica (preesistente, non causato dal limiter): in `frontend/src/api/client.js` l'interceptor impostava `isRefreshing = true` e poi usciva con `return` (nessun refresh token) prima del `try/finally` → flag bloccato a true; dopo il primo 401 di login ogni richiesta successiva finiva in `failedQueue` mai risolta → UI ferma su "accesso in corso" fino al reload. Fix: il flag si imposta dopo il controllo del refresh token; 401 su `/auth/login` non passa dal refresh. Build 129 moduli ok. Non verificato in browser reale.

Deploy (D11, 2026-10-23): NPM arriva dal gateway docker0 `172.17.0.1` → sul container `FORWARDED_ALLOW_IPS=127.0.0.1,172.17.0.1`. Pre-deploy: suite eseguita anche con le ultime versioni PyPI (quelle che il rebuild installerà con `>=`: fastapi 0.161.1, starlette 1.9.0, SQLAlchemy 2.1.6, uvicorn 0.54.0, certifi 2026.10.19) → 85/85 pass (Python 3.14 locale; container usa 3.11).

Files: `backend/services/login_limiter.py` (nuovo), `backend/routers/auth.py`, `backend/routers/users.py`, `backend/services/auth_service.py`, `backend/schemas/user.py`, `backend/tests/conftest.py` (fixture reset limiter), `backend/tests/test_login_limiter.py` (nuovo), `docker/unraid-template.xml`, `docker-compose.yml`, `DOCKER-UNRAID.md`

### ✅ STEP 15 — D1+D2: lockfile Python con hash + upgrade backend
**Obiettivo:** build riproducibili e dipendenze backend aggiornate (CVE check 2026-10-23, D1/D2).

- `backend/requirements.in` (dirette) → `requirements.txt` lock con hash, 39 pacchetti, compilato con `uv 0.13.5` per Python 3.11 / Linux (= container). `requirements-dev.in/.txt` aggiunge pytest/pytest-asyncio; il Dockerfile installa solo il runtime → `pytest` esce dall'immagine di produzione
- `Dockerfile`: `pip install --require-hashes`
- Versioni: fastapi 0.161.1, starlette 1.9.0, SQLAlchemy 2.1.6 (salto 2.0→2.1), uvicorn 0.54.0, python-multipart 0.0.32, certifi 2026.10.19, cryptography 50.0.2, anyio 4.15.1, pydantic 2.14.1, pydantic-settings 2.16.1; nuova transitiva `opentelemetry-api` (dipendenza fastapi)
- Test: **85/85 pass** su Python 3.11 con le versioni del lock (escluso `uvloop`, solo Linux, non installabile su Windows)
- Rigenerare il lock: comando in testa a `requirements.in`. `deploy/setup.sh` usa lo stesso file (pip entra in hash-checking mode da solo); il lock è per cp311/Linux → su Python diverso può fallire
- python-jose/ecdsa restano (CVE non sfruttabili, vedi D3 → PyJWT, step separato con Opus)

### ✅ STEP 16 — D4/D5/D6/D7: frontend, Vite, Capacitor, Docker
**Obiettivo:** chiudere i fix del check CVE 2026-10-23 che non richiedono un major.

- **D4 frontend:** axios 1.16.1→1.20.0, react-router-dom 6.30.3→6.30.6, postcss→8.5.31, `npm audit fix` (follow-redirects, form-data, nanoid, browserslist, source-map-js, quagga2 1.13.0/sharp). Build 132 moduli ok. Residuo: tailwind 3 (braces/chokidar), vite 5 + esbuild (solo dev), react-router (2 advisory solo v7, non applicabili: no SSR, no redirect dinamici) → tutti richiedono major (Tailwind 4, Vite 8, React Router 7), rimandati
- **D5:** `host: true` rimosso da `frontend/vite.config.js` e `mobile/vite.config.js` → dev server solo localhost; LAN con `npm run dev -- --host`
- **D6 mobile:** `@capacitor/core|android|cli` 6.2.1→6.2.2 (CVE-2026-103922 critica chiusa), react-router-dom/postcss come D4, `cap sync android` ok. Residuo: `tar` via `@capacitor/cli` (fix solo CLI 8.x; tooling locale che estrae solo template ufficiali) → Capacitor 8 con MOBILE-2
- **D7 Docker:** `node:20-alpine`(EOL) → `node:22-alpine`; entrambe le immagini base fissate per digest (letti dal registry il 2026-10-23); `npm ci` verificato da lockfile pulito. Procedura di aggiornamento digest + scan `trivy` in `DOCKER-UNRAID.md`. Pacchetti OS dell'immagine ANCORA non scansionati (Docker assente in questo ambiente) → da fare sull'Unraid dopo il rebuild
- **Scan trivy 0.76 sull'immagine ricostruita (2026-10-23, `--severity HIGH,CRITICAL --ignore-unfixed`):** Debian 13.7 (137 pacchetti OS): **0 vulnerabilità**; pacchetti Python dell'app (lock hash, fastapi 0.161.1 / starlette 1.9.0 / certifi 2026.10.19 …): **0**. Unici 2 riscontri: `jaraco.context 5.3.0` e `wheel 0.45.1`, entrambi *vendorizzati dentro setuptools 79.0.1* (preinstallato nell'immagine base `python:3.11-slim`, non nel lock dell'app). CVE-2026-23949 (jaraco.context, path traversal da tar malevoli, fix 6.1.0) e CVE-2026-24049 (wheel, esecuzione da file wheel malevoli, fix 0.46.2): l'app non estrae tar né installa wheel → non raggiungibili, **accettate**. **NON rimuovere setuptools** dall'immagine: `isbnlib.meta()` importa `pkg_resources` a runtime (`isbnlib/_metadata.py` → `registry.py`); senza, il lookup SBN (fonte primaria ISBN italiani) fallisce con `ModuleNotFoundError`. Verificato in un venv senza setuptools. I test non lo rilevano (isbnlib mockato). **Rischio futuro:** setuptools ≥ 81 non include più `pkg_resources` → aggiornando il digest di `python:3.11-slim`, dopo il rebuild fare una ricerca ISBN italiana reale
- Non verificato: scanner ISBN con quagga2 1.13.0 in browser reale (nessuna browser automation); controllare dopo il deploy

### ✅ STEP 17 — D3: python-jose → PyJWT
**Obiettivo:** togliere una libreria di autenticazione con CVE aperte senza fix (python-jose CVE-2024-33663/CVE-2026-85394, ecdsa CVE-2024-23342) anche se non sfruttabili con HS256.

- `services/auth_service.py`: `import jwt` (PyJWT 2.15.1); `decode_token` con `algorithms` pinnato + `options={"require": ["exp","sub","type"]}` (irrobustimento: un token senza scadenza/soggetto/tipo è rifiutato; tutti i token emessi li hanno sempre); eccezione `jwt.InvalidTokenError`. Nessun altro file usava jose
- **Compatibilità verificata prima della modifica** (venv con entrambe le librerie): token access/refresh emessi da python-jose decodificati da PyJWT e viceversa → le sessioni attive in produzione restano valide al deploy, nessun logout forzato
- Lock: -8 pacchetti (`python-jose`, `ecdsa`, `rsa`, `pyasn1`, `cryptography`, `cffi`, `pycparser`, `six`, inclusi quelli con codice nativo), +1 (`pyjwt`); nessun'altra versione cambiata. 33 pacchetti totali
- Test: `tests/test_tokens.py` (+8: alg none, chiave errata, HS512 non ammesso, scaduto, claim mancanti, refresh usato come access, malformati, roundtrip). **93/93 pass** su Python 3.11 da lock pulito (senza jose installato)
- PyJWT avvisa (`InsecureKeyLengthWarning`) se la chiave HMAC è sotto 32 byte per HS256: il validator `SECRET_KEY` impone già ≥ 32 caratteri

Files: `backend/services/auth_service.py`, `backend/requirements.in`, `backend/requirements.txt`, `backend/requirements-dev.txt`, `backend/tests/test_tokens.py` (nuovo), `README.md`

### ✅ STEP 18 — D12/D13: default insicuri nel compose, guida CORS
- **D12:** `docker-compose.yml` non ha più default per `SECRET_KEY` (il vecchio `change-me-set-SECRET_KEY-env-var` era lungo 36 caratteri → superava il validator ≥ 32 ed era una chiave nota) né per `ADMIN_PASSWORD` (`changeme123`): `${VAR:?msg}` → compose rifiuta di partire se mancano. Esempio in `README.md` senza password debole. Il deploy Unraid non cambia (template senza default)
- **D13 (B):** tolto il passo `CORS_ORIGINS` da `DOCKER-UNRAID.md` (same-origin, non serve; il formato indicato era comunque errato). Corretta la nota analoga in `DOCKER-CLAUDECODE.md` §8.3
- Nota: `ADMIN_PASSWORD` nel compose ora è obbligatoria anche dopo il primo avvio (l'entrypoint la usa solo a DB vuoto); chi non vuole tenerla in `.env` può passare un valore qualsiasi dopo la creazione dell'admin
- Nessun codice applicativo toccato; test non rieseguiti (solo config/doc)
- Messaggio blocco login (429) in italiano: `frontend/src/pages/Login.jsx` legge `Retry-After` e mostra «Troppi tentativi di accesso falliti. Riprova tra N minuti.» (fallback senza minuti se l'header manca). Backend invariato (detail in inglese, come tutte le API). Build 132 moduli ok; non provato in browser. Richiede rebuild frontend

### ✅ STEP 19 — Fonti ISBN: nuovo client SBN + Google Books con chiave (2026-12-30)
**Problema:** ISBN italiani presenti nei cataloghi (9788842937883, 9791259678874, 9788830463776) mai trovati.

Diagnosi (riprodotta sulle fonti reali): isbnlib-sbn 0.0.1 → 404 (URL dismesso); Google Books senza chiave → 429 (quota anonima 0/giorno); IBS Algolia → 403 (chiave revocata). Restava solo Open Library. I test, tutti mockati, non potevano accorgersene.

Decisioni (approvate dal lead):
- SBN via `opac.sbn.it/opacmobilegw` (`search.json` → `full.json`), senza chiave. Endpoint non documentato: può cambiare, ogni campo è trattato come opzionale. Scartata una nuova chiave IBS (fragile)
- Google Books solo con `GOOGLE_BOOKS_API_KEY` (opzionale): completa trama/copertina dei risultati SBN ed è fonte finale per gli altri libri
- Rimossi `isbnlib`, `isbnlib-sbn` e il livello IBS → **superato il vincolo «NON rimuovere setuptools» di STEP 16** (serviva solo a isbnlib)
- 404 (non trovato) distinto da 503 (fonti in errore); log con esito reale per fonte
- Connessione: timeout 4 s + 1 tentativo in più (SBN perde sporadicamente connessioni)

Sicurezza:
- `GET /isbn/{isbn}` era pubblico (README lo dava già per autenticato) → ora richiede login, altrimenti chiunque consumerebbe la quota Google
- Chiave Google solo in header (httpx logga gli URL), senza redirect, `SecretStr`; assente, vuota o malformata → fonte disattivata (solo warning), l'app parte comunque; `hide_input_in_errors` su Settings
- Lock: dnspython → 2.9.2 (CVE-2026-128089), opentelemetry-api → 1.46.2 (CVE-2026-126360)

Test: 126/126 pass (Python 3.11 dal lock, escluso uvloop); i 3 ISBN verificati sulle fonti reali. **Non verificato:** Google Books con una chiave valida; UI in browser reale.

Files: `backend/services/sbn_client.py` (nuovo), `backend/services/isbn_lookup.py`, `backend/routers/isbn.py`, `backend/config.py`, `backend/requirements*`, `backend/tests/test_isbn.py`, `backend/.env.example`, `frontend/src/components/books/AddBookModal.jsx`, `docker-compose.yml`, `docker/unraid-template.xml`, `DOCKER-UNRAID.md`, `README.md`

### ✅ STEP 20 — Copertine senza chiave Google (2026-12-30)
**Motivo:** SBN non fornisce copertine e Open Library non copre molte edizioni italiane.

- `cover_download.py`: `find_cover()` prova in ordine Open Library → URL dai metadati → Amazon (ISBN-10, quindi non per i 979) → Google `books/content?vid=ISBN…&zoom=1`. Decisione del lead; Amazon e Google qui NON sono API ufficiali: possono sparire, il libro si salva comunque. Condizioni d'uso non verificate
- Validazione: firma JPEG/PNG/GIF/WEBP, max 10 MB, peso minimo. Il segnaposto Google ha misure plausibili (128×190) ma pesa ~1,3 KB → soglia 3 KB. Non usare `zoom` > 1: restituisce spesso lo stesso segnaposto da 246 KB
- `POST /books/{id}/cover` (proprietario o admin; ISBN validato perché diventa nome file) + pulsante «Cerca copertina» in `BookDetail.jsx`, visibile se la copertina manca o non si carica
- Import ZIP invariato (`retail_sources=False`): cercare altrove rallenterebbe gli import grandi
- Trama: nessuna fonte affidabile senza chiave Google (librerie online rispondono 403/429)

Test: 147/147 pass; copertine dei 3 ISBN scaricate davvero via server reale. **Non verificato:** pulsante in browser reale.

Files: `backend/services/cover_download.py`, `backend/services/isbn_lookup.py`, `backend/services/export_service.py`, `backend/routers/books.py`, `backend/tests/test_isbn.py`, `frontend/src/pages/BookDetail.jsx`, `README.md`, `DOCKER-UNRAID.md`

### ✅ DOC — Riallineamento documentazione (2026-12-30)
**Motivo:** README e guide non seguivano gli STEP 14–20 e contenevano comandi non funzionanti.

- `README.md`: snippet admin (chiave di 17 caratteri, rifiutata dal validator), aggiornamento bare-metal (il codice backend non veniva copiato), compose, installazione su Windows (`uvloop`), permessi admin su `/books` e `/loans`, `/docs` non esposto in produzione, `SECRET_KEY` di default, rate limiting, `FORWARDED_ALLOW_IPS`, chiave Google, copertine, tabella step
- `DOCKER-UNRAID.md`: `build-and-push.sh` vuole `GITHUB_USER`, non `REGISTRY`; `DOCKER-CLAUDECODE.md`: login via form, non JSON
- `shared/*`, `docker/unraid-template.xml`: versione schema attuale, fonti ISBN

Difetti di codice trovati e corretti (via del lead, 2026-12-30):
- `frontend/vite.config.js`: mancava il proxy `/loans` → prestiti non funzionanti con `npm run dev` (produzione non affetta). `bypass` per le richieste HTML: `/loans` è anche una pagina React
- `deploy/setup.sh`: dati admin interpolati nel sorgente Python (un apice rompeva lo script o eseguiva codice) → passati via ambiente con heredoc quotato, fuori dagli argomenti di processo; password oltre 72 byte rifiutata; Node 20 (EOL) → 22; tolto il riferimento a `/docs` con `DEBUG` (inesistente)
- Aggiunto `LICENSE` (MIT)

Verificato: creazione admin con apici, virgolette e `$()` nei valori; proxy con server Vite reale; build frontend. **Non verificato:** `setup.sh` completo su un server Linux (incluso `sudo --preserve-env`).

---

## Sessione Corrente

**Ultimo step completato:** STEP 20 — copertine ✅. STEP 19 — fonti ISBN ✅. Entrambi su GitHub e in produzione con chiave Google (confermato dal lead, 2026-12-30). Precedente: STEP 18 — D12/D13 ✅ (commit locale). Tutte le domande DOMANDE.md D1–D13 risposte. STEP 14–17 in produzione e verificati. Prossimo: MOBILE-2 (con Capacitor 8) o nuove feature
**Stato:** Selfhosted completo con backup web funzionante (pagina + endpoint, verificati end-to-end). `mobile/` scaffoldato (STEP MOBILE-1), in pausa — MOBILE-2 in coda.
**Prossimi step previsti:**
- STEP MOBILE-2: scanner nativo + cascade ISBN lato client — vedi shared/MOBILE-ROADMAP.md
- STEP MOBILE-3: export/import JSON su mobile — riusa formato di `export_service.py`, contratto già validato dalla UI web
- Deploy Docker: GIÀ online su internet con dominio proprio (login app; Authelia non ancora operativo) — vedi CHECK CVE 2026-10-23
- **Trama da Google Books nella web GUI** (richiesta 2026-12-30, da fare) — solo se `GOOGLE_BOOKS_API_KEY` è impostata e Google ha la trama; altrimenti nessun errore e nessuna sezione vuota
  - Già presente: il backend salva la trama all'import (STEP 19) e `BookDetail.jsx` la mostra se il libro ce l'ha
  - Manca: trama nell'anteprima di `AddBookModal.jsx`; recupero per i libri già salvati senza trama (sul modello di `POST /books/{id}/cover` + pulsante), senza sovrascrivere una trama scritta a mano
  - Manca: per i libri trovati su Open Library senza trama Google non viene interrogato (oggi solo per i risultati SBN)
  - Prerequisito soddisfatto: chiave attiva sull'istanza Unraid, funzionante (confermato dal lead, 2026-12-30)
- Nuove feature selfhosted (aggiungere qui quando definite)
**Note tecniche:**
- `/auth/register` rimosso — creazione utenti solo via admin panel o entrypoint Docker
- Refresh token: body JSON (non query param) — breaking change rispetto a versioni precedenti
- Cascade lookup ISBN: SBN (solo IT) → OpenLibrary /api/books → /search.json → Google Books (solo con chiave). IBS e isbnlib rimossi in STEP 19
- Lookup: 404 = nessuna fonte ha il libro; 503 = almeno una fonte in errore e nessun risultato
- Scanner BarcodeDetector (Chrome/Android): canvas off-screen + autofocus + throttle 250ms + checksum + 2 confirm
- Scanner QuaggaJS (Firefox/iOS): autofocus via DOM track + frequency:5 + workers + checksum + 2 confirm
- QuaggaJS necessario per iOS (no BarcodeDetector nativo su Safari < 17)
- Icone: sorgente 512×512 in `frontend/public/`, resize con Pillow (ImageMagick non disponibile su Windows)
- PWA manifest: `manifest.webmanifest` con theme_color Catppuccin Mocha (#cba6f7), background #1e1e2e
- Unraid: `docker/icon.png` 128×128, URL raw GitHub `diegoperu` in `unraid-template.xml`
- SQLite in WAL mode: `PRAGMA journal_mode=WAL` su ogni connessione
- Deploy target finale: Docker su Unraid (vedi DOCKER-UNRAID.md + DOCKER-CLAUDECODE.md)
- Deploy alternativo: Linux server con Nginx disponibile, dominio proprio (vedi deploy/)
- 1 admin, pochi utenti (< 10)
- Container: porta 8080, volume unico /data (db + covers), supervisor gestisce nginx+uvicorn
- SECRET_KEY: minimo 32 caratteri, genera con `openssl rand -hex 32`
- Export schema v1 definito in shared/export-schema.md + shared/export-schema.v1.json
- Export schema v2 (con prestiti): shared/export-schema.v2.json — v1 immutabile
- Export/import backend: `GET /books/export` (zip: export.json + covers/), `POST /books/import` (multipart, max 50MB) — filtrati per owner, no `all_users`
- Export/import UI web: `frontend/src/pages/Backup.jsx` — nav "Backup" in Sidebar, non admin-only, ogni utente vede solo i propri
- Prestiti: Borrower normalizzato lowercase+strip (dedup case-insensitive), Loan immutabile via API
- `GET /books/{id}` ritorna `BookDetailResponse` con `active_loan` (null se disponibile)
- `GET /books?with_loan_status=true` aggiunge `is_on_loan: bool` via batch subquery
- Mobile: SQLite locale device, single-user, no auth, export/import JSON versionato
- Mobile: opzionalmente collegabile al backend selfhosted con token utente normale
- Mobile: NON in sviluppo — roadmap in shared/MOBILE-ROADMAP.md
- Nuove feature selfhosted che aggiungono campi a Book → aggiornare anche export-schema.md
