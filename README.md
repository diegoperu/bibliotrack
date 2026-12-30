```
    ____  _ __    ___     ______                __
   / __ )(_) /_  / (_)___/_  __/________ ______/ /__
  / __  / / __ \/ / / __ \/ / / ___/ __ `/ ___/ //_/
 / /_/ / / /_/ / / / /_/ / / / /  / /_/ / /__/ ,<
/_____/_/_.___/_/_/\____/_/ /_/   \__,_/\___/_/|_|
```

# BiblioTrack 📚

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-WAL-003B57?logo=sqlite&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite-646CFF?logo=vite&logoColor=white)
![TailwindCSS](https://img.shields.io/badge/TailwindCSS-3-06B6D4?logo=tailwindcss&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-multi--arch-2496ED?logo=docker&logoColor=white)
![Nginx](https://img.shields.io/badge/Nginx-009639?logo=nginx&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

Web app per catalogare la tua libreria personale. Mobile-first, scansione ISBN da fotocamera, metadati automatici via OPAC SBN (primario per editori italiani) + Open Library + Google Books.

> Ispirata a Calibre-web. Funziona su smartphone e desktop.

---

## Funzionalità

- 📷 **Scansione ISBN** da fotocamera (Chrome/Android nativo, iOS via QuaggaJS)
- 🔍 **Lookup automatico** metadati + copertina — OPAC SBN (editori italiani) → Open Library → Google Books (con chiave API opzionale)
- ✍️ **Inserimento manuale** come alternativa
- 📚 **Libreria personale** con filtri, raggruppamento e ordinamento
- 📤 **Gestione prestiti** — presta libri, traccia chi li ha, storico per persona
- 💾 **Backup export/import** — scarica un ZIP con libri, prestiti e copertine; importalo altrove (dedup automatico)
- 👤 **Gestione utenti** (admin / user)
- 🎨 **4 temi**: Light · Dark · Catppuccin Light · Catppuccin Dark
- 📱 **Responsive**: ottimizzata per smartphone, funziona su desktop
- 🔒 **Autenticazione JWT** con refresh token automatico
- 🏠 **Installabile** come PWA (home screen iOS/Android, standalone)

---

## Stack

| Layer | Tecnologia |
|---|---|
| Backend | Python 3.11+ / FastAPI |
| ORM | SQLAlchemy 2.x + SQLite (WAL) |
| Auth | JWT (PyJWT, HS256) + bcrypt |
| Frontend | React 18 + Vite + TailwindCSS 3 |
| Camera | BarcodeDetector API (Chrome/Android) + QuaggaJS (Firefox/iOS) |
| Metadata | OPAC SBN (IT) · Open Library · Google Books (chiave API opzionale) |
| Server | Nginx + systemd |

---

## Quick start (sviluppo)

```bash
# 1. Clona il repository
git clone https://github.com/tuoutente/bibliotrack.git
cd bibliotrack

# 2. Backend
cd backend
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements-dev.txt   # runtime + pytest (lock con hash, Python 3.11 / Linux)
cp .env.example .env
# Edita .env: imposta SECRET_KEY con `openssl rand -hex 32`
uvicorn main:app --reload --port 8000

# 3. Frontend (nuovo terminale)
cd frontend
npm install
npm run dev
```

- App → `http://localhost:5173` (solo localhost; da un altro dispositivo in LAN: `npm run dev -- --host`)
- API docs → `http://localhost:8000/docs`

**Primo avvio:** crea l'account admin direttamente nel DB (l'endpoint `/auth/register` è rimosso per sicurezza):

```bash
cd backend
source venv/bin/activate    # Windows: venv\Scripts\activate
python3 - <<'EOF'
import os; os.environ.setdefault('SECRET_KEY', 'dev-key-change-me')
from database import engine, Base, SessionLocal
from models.user import User, UserRole
from services.auth_service import hash_password
Base.metadata.create_all(bind=engine)
db = SessionLocal()
db.add(User(username='admin', email='admin@example.com',
            hashed_password=hash_password('tua-password-sicura'),
            role=UserRole.admin, is_active=True))
db.commit(); db.close(); print('Admin creato')
EOF
```

Oppure usa `deploy/setup.sh` che lo fa interattivamente.

---

## Installazione produzione (Linux)

### Requisiti

- Ubuntu 22.04 / Debian 12 (o equivalente con `apt`)
- Python 3.11+
- Node.js 18+ (installato automaticamente se mancante)
- Nginx
- Root / sudo

### Installazione automatica

```bash
# 1. Clona il repository sul server
git clone https://github.com/tuoutente/bibliotrack.git /opt/src/bibliotrack
cd /opt/src/bibliotrack

# 2. Esegui lo script
sudo bash deploy/setup.sh
```

Lo script esegue automaticamente:
1. Installazione dipendenze di sistema
2. Creazione utente sistema `bibliotrack`
3. Copia file in `/opt/bibliotrack/`
4. Creazione virtualenv Python + install dipendenze
5. Build frontend (`npm run build`)
6. Generazione `.env` con `SECRET_KEY` casuale
7. Installazione e avvio servizio systemd
8. Configurazione nginx
9. Setup backup notturno (cron 3:00)
10. (Opzionale) Creazione account admin interattiva

### Struttura produzione

```
/opt/bibliotrack/
├── backend/           ← app Python + DB + copertine
│   ├── .env           ← configurazione (generata da setup.sh)
│   ├── bibliotrack.db ← SQLite database
│   └── static/covers/ ← copertine scaricate
├── frontend/dist/     ← frontend compilato (servito da nginx)
├── venv/              ← Python virtualenv
└── backups/           ← backup automatici database
```

### Configurazione `.env`

```env
# Genera SECRET_KEY con: openssl rand -hex 32
SECRET_KEY=<generata-da-setup.sh>
DATABASE_URL=sqlite:////opt/bibliotrack/backend/bibliotrack.db
ACCESS_TOKEN_EXPIRE_MINUTES=60
REFRESH_TOKEN_EXPIRE_DAYS=30
COVERS_DIR=/opt/bibliotrack/backend/static/covers
```

### HTTPS (Let's Encrypt)

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d tuodominio.it
```

---

## Deploy Docker / Unraid

BiblioTrack viene distribuito come **singolo container** (nginx + uvicorn + supervisor).  
Non richiede docker-compose su Unraid.

### Architettura container

```
Container BiblioTrack  :8080
├── nginx              ← frontend React + reverse proxy /api/
├── uvicorn            ← FastAPI backend (127.0.0.1:8000, interno)
└── /data  (volume)
    ├── db/bibliotrack.db
    └── covers/
```

### Opzione A — Build locale su Unraid (consigliata)

```bash
# 1. Clona il repo su Unraid (SSH o Unraid Terminal)
git clone https://github.com/diegoperu/bibliotrack.git \
    /mnt/user/appdata/bibliotrack-build
cd /mnt/user/appdata/bibliotrack-build

# 2. Build immagine (5-10 min al primo avvio)
docker build -t bibliotrack:latest .

# 3. Crea directory dati
mkdir -p /mnt/user/appdata/bibliotrack/{db,covers}
```

In **Unraid UI → Docker → Add Container → Advanced View**:

| Campo | Valore |
|---|---|
| Name | `BiblioTrack` |
| Repository | `bibliotrack:latest` |
| Network | `bridge` |
| Port (host→container) | `8080:8080/tcp` |
| Path (host→container) | `/mnt/user/appdata/bibliotrack` → `/data` |

**Variabili d'ambiente obbligatorie:**

| Variabile | Valore |
|---|---|
| `SECRET_KEY` | output di `openssl rand -hex 32` |
| `ADMIN_USERNAME` | `admin` (o nome a scelta) |
| `ADMIN_EMAIL` | la tua email |
| `ADMIN_PASSWORD` | password sicura (min 8 caratteri) |

Clicca **Apply** → attendi 20 secondi → apri `http://IP-UNRAID:8080`.

> `ADMIN_*` sono usate **solo al primo avvio** (DB vuoto) per creare l'account admin.  
> Dopo il primo avvio puoi rimuoverle per sicurezza.

### Opzione B — docker-compose (test locale / server Linux)

```bash
# Copia e configura
cp backend/.env.example .env
# Edita .env: imposta SECRET_KEY, ADMIN_PASSWORD

# Avvia
SECRET_KEY=$(openssl rand -hex 32) ADMIN_PASSWORD='<password-lunga-e-unica>' docker-compose up -d
# Senza queste due variabili docker-compose si rifiuta di partire (nessun valore di default)

# Verifica
curl http://localhost:8080/api/health
```

### Verifica installazione

```bash
# Health check
curl http://IP-UNRAID:8080/api/health
# Risposta: {"status": "ok", "version": "1.0.0"}
```

### Aggiornamento container su Unraid

```bash
cd /mnt/user/appdata/bibliotrack-build
git pull
docker build -t bibliotrack:latest .
# Poi in Unraid UI: Docker → BiblioTrack → Force Update
```

### Reverse proxy (NPM / Nginx Proxy Manager)

Se BiblioTrack è dietro NPM o altro reverse proxy che termina SSL:

1. **Scheme upstream**: imposta `http` (non `https`) — il container parla HTTP sulla porta 8080
2. **Force SSL** e **Websockets Support**: attivati su NPM
3. NPM deve passare `X-Forwarded-Proto: https` al container (attivo di default con Force SSL)

### Troubleshooting

```bash
# Log completi (nginx + uvicorn + applicazione Python)
docker logs BiblioTrack
docker logs BiblioTrack --follow    # real-time

# Verifica uvicorn interno
docker exec BiblioTrack curl -s http://127.0.0.1:8000/health

# Fix permessi /data
chmod -R 755 /mnt/user/appdata/bibliotrack

# Reset password admin manuale
docker exec -it BiblioTrack sh -c "
cd /app/backend && python3 -c \"
from database import SessionLocal
from services.auth_service import hash_password
from models.user import User
db = SessionLocal()
u = db.query(User).filter(User.username=='admin').first()
u.hashed_password = hash_password('NUOVA_PASSWORD')
db.commit(); print('OK')
\""
```

> Guida completa con approccio via registry (ghcr.io), NPM reverse proxy, backup Unraid: **[DOCKER-UNRAID.md](DOCKER-UNRAID.md)**

---

## Aggiornamento

```bash
cd /opt/src/bibliotrack
git pull

# Backend
source /opt/bibliotrack/venv/bin/activate
pip install -r backend/requirements.txt   # lock con hash: pip ne verifica l'integrità

# Frontend
cd frontend && npm ci && npm run build
cp -r dist/. /opt/bibliotrack/frontend/dist/
cd ..

# Riavvia
sudo systemctl restart bibliotrack
sudo systemctl reload nginx
```

---

## Gestione servizio

```bash
sudo systemctl status bibliotrack      # stato
sudo systemctl restart bibliotrack     # riavvio
sudo journalctl -u bibliotrack -f      # log in tempo reale
sudo journalctl -u bibliotrack --since "1 hour ago"
```

---

## Backup

Backup automatico ogni notte alle 3:00 in `/opt/bibliotrack/backups/`.  
Mantenuti gli ultimi 30 giorni.

```bash
# Backup manuale
sudo bash /opt/bibliotrack/backup.sh

# Lista backup
ls -lh /opt/bibliotrack/backups/

# Ripristino
gunzip -c /opt/bibliotrack/backups/bibliotrack_20241201_030000.db.gz \
    > /opt/bibliotrack/backend/bibliotrack.db
sudo systemctl restart bibliotrack
```

---

## Utilizzo

### Aggiungere un libro

**Via scansione barcode** (raccomandato su mobile):
1. Tap su **"➕ Aggiungi libro"** nella sidebar
2. Scegli **"Scansiona barcode"** → permetti accesso fotocamera
3. Inquadra il codice a barre del libro
4. Verifica i metadati recuperati automaticamente
5. Aggiungi genere, stato di lettura, valutazione, note
6. **"Aggiungi alla libreria"**

**Via ISBN manuale:**
1. Tap **"➕ Aggiungi libro"** → **"Cerca per ISBN"**
2. Inserisci il codice ISBN (10 o 13 cifre, con o senza trattini)
3. Verifica e salva

**Inserimento manuale** (senza ISBN):
1. Tap **"➕ Aggiungi libro"** → **"Inserimento manuale"**
2. Compila titolo (obbligatorio), autore (obbligatorio) e campi opzionali
3. Salva

### Filtri e ordinamento

Nella libreria:
- **Cerca** — ricerca per titolo o autore
- **Stato** — filtra per letto / in lettura / da leggere / abbandonato
- **Genere / Editore / Lingua** — dropdown popolati automaticamente
- **Ordina** — per data, titolo, autore, anno, valutazione…
- **Raggruppa** — per genere, autore, stato, editore
- **Vista** — griglia (⊞) o lista (≡)

### Prestiti

Nella sidebar: **"📤 Prestiti"**

**Prestare un libro:**
1. Apri il dettaglio del libro
2. Tap **"📤 Presta questo libro"**
3. Digita il nome del destinatario (autocomplete su persone già note)
4. Aggiungi note opzionali e conferma

**Segnare come restituito:**
- Dal dettaglio libro: tap **"✓ Segna come restituito"**
- Dalla pagina Prestiti → tab **"Attivi"**: tap **"✓ Restituito"** sulla card

**Pagina Prestiti:**
- **Tab "Attivi"** — libri attualmente in prestito, ordinati dal più vecchio
- **Tab "Per persona"** — accordion per persona con storico completo (attivi evidenziati)

Il badge **📤 Prestato** appare sulla card del libro nella libreria quando è attivo un prestito.

---

### Backup (Export / Import)

Nella sidebar: **"💾 Backup"**

**Esportare:**
1. Tap **"⬇️ Scarica backup (.zip)"**
2. Lo ZIP contiene `export.json` (libri + prestiti, schema versionato) e le copertine scaricate localmente

**Importare:**
1. Seleziona un file ZIP esportato da BiblioTrack
2. I libri già presenti (stesso ISBN, o stesso titolo+autore) vengono saltati automaticamente — nessuna sovrascrittura
3. Il risultato mostra quanti libri sono stati importati/saltati ed eventuali avvisi

Utile come backup manuale e come base per l'importazione nella futura versione mobile.

---

### Temi

ThemeSwitcher nella sidebar:
- ☀️ **Light** — chiaro brillante
- 🌙 **Dark** — scuro pastello
- ☕ **Latte** — Catppuccin chiaro
- 🌸 **Mocha** — Catppuccin scuro

---

## Gestione utenti (Admin)

Il pannello Admin è accessibile dalla sidebar solo agli utenti con ruolo `admin`.

**Statistiche:** totale libri/utenti, breakdown per stato e genere, libri per utente.

**Utenti:**
- Crea nuovi account (username, email, password, ruolo)
- Attiva / disabilita account
- Cambia ruolo user ↔ admin
- Reimposta password
- Elimina utente

**Tutti i libri:** visualizza e filtra i libri di tutti gli utenti.

---

## API

```
POST /auth/login                    → {access_token, refresh_token}
POST /auth/refresh                  → {access_token}  body: {"token": "<refresh>"}
GET  /auth/me                       → utente corrente

GET    /books/                      → lista libri (propri; admin vede tutti)
POST   /books/                      → crea libro manualmente
GET    /books/{id}                  → dettaglio libro
PATCH  /books/{id}                  → aggiorna libro
DELETE /books/{id}                  → elimina libro

GET  /isbn/{code}                   → lookup metadati ISBN (autenticato)
POST /isbn/{code}/import            → importa libro da ISBN
POST /books/{id}/cover              → cerca e salva la copertina di un libro

GET    /books/{id}/loans            → storico prestiti libro

GET    /loans                       → lista prestiti (propri; admin vede tutti)
GET    /loans/active                → prestiti attivi
POST   /loans                       → crea prestito (find-or-create borrower)
PUT    /loans/{id}/return           → segna restituito
GET    /loans/borrowers             → lista persone (con conteggi)
GET    /loans/borrowers/{id}        → dettaglio persona + storico

GET    /books/export                → scarica ZIP (export.json + covers/) di tutti i propri libri
POST   /books/import                → importa ZIP (multipart, max 50MB) → {imported, skipped, errors}

GET    /users/                      → lista utenti (admin)
POST   /users/                      → crea utente (admin)
PATCH  /users/{id}                  → aggiorna utente
DELETE /users/{id}                  → elimina utente (admin)
POST   /users/{id}/admin-reset-password  → reset password (admin)
```

> **Nota:** `/auth/register` è stato rimosso. Nuovi utenti si creano solo tramite il pannello Admin (autenticato) o lo script `deploy/setup.sh`.

Documentazione interattiva: `http://server/docs`

---

## Sicurezza

- **Nessun endpoint pubblico di registrazione** — `/auth/register` rimosso. Solo l'admin può creare utenti tramite il pannello Admin o `setup.sh`.
- **Password**: minimo 8 caratteri, hashing bcrypt con salt casuale.
- **JWT**: access token (60 min) + refresh token (30 giorni). Refresh inviato nel body JSON, non in URL.
- **SECRET_KEY**: obbligatoria, minimo 32 caratteri. Il server non si avvia senza una chiave sicura.
- **Headers HTTP**: `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, `Content-Security-Policy`, `Permissions-Policy`.
- **HTTPS**: non abilitato di default — attivare con `sudo certbot --nginx -d tuodominio.it` dopo il deploy.
- **Import ZIP**: guard anti-SSRF sulle `cover_url` (rifiutati IP privati/loopback/link-local), limiti su dimensione compressa (50MB) e decompressa (20MB JSON / 10MB per copertina).
- **Vincoli DB**: `PRAGMA foreign_keys=ON` attivo — cascade/restrict su prestiti applicati a livello database, non solo ORM.

---

## Sviluppo

| Step | Descrizione | Stato |
|---|---|---|
| 0 | Scaffolding & Pianificazione | ✅ |
| 1 | Backend Core (FastAPI + Auth + CRUD) | ✅ |
| 2 | ISBN Lookup Service | ✅ |
| 3 | Frontend Base + Auth | ✅ |
| 4 | Libreria & Visualizzazione | ✅ |
| 5 | Scanner ISBN + AddBookModal | ✅ |
| 6 | Admin Panel | ✅ |
| 7 | Deploy & Documentazione | ✅ |
| 8 | Docker + Unraid | ✅ |
| — | Audit sicurezza | ✅ |
| — | ISBN fallback IBS.it (Algolia) + logging cascade | rimosso (STEP 19) |
| — | Fix scanner barcode Android (BarcodeDetector) | ✅ |
| — | Fix scanner barcode Firefox/iOS (QuaggaJS) | ✅ |
| 10 | Icone + PWA manifest (favicon, home screen, Unraid) | ✅ |
| — | Fix libreria admin: owner filter sempre attivo | ✅ |
| — | Predisposizione architettura mobile (Capacitor) | ✅ |
| 11 | Gestione prestiti (borrower autocomplete, storico, badge) | ✅ |
| 12 | Export/Import backend (ZIP: libri + prestiti + copertine) | ✅ |
| 13 | UI Backup su web (export/import da sidebar) | ✅ |
| — | Audit sicurezza profondo (SSRF import, FK SQLite, zip bomb, timing) | ✅ |
| MOBILE-1 | Scaffold Capacitor + SQLite locale + UI components (solo Android) | ✅ |

---

## Roadmap Mobile

La versione mobile (Capacitor, **solo Android** per ora — iOS richiede Mac/Xcode, rimandato) è in sviluppo in [`mobile/`](mobile/), progetto separato che non tocca `backend/`/`frontend/`.  
**MOBILE-1 completato**: scaffold Capacitor + SQLite locale + componenti UI adattati (libreria, dettaglio, aggiunta manuale, temi). Non ancora buildato su device reale (serve Android Studio/SDK).

### Caratteristiche previste

- **Single-user**, nessuna autenticazione
- **SQLite locale** sul device (nessun backend richiesto) — schema include già `borrowers`/`loans`, non solo `books`
- **Scanner nativo** tramite plugin Capacitor (MOBILE-2)
- **Export / Import JSON** versionato per backup (Drive / iCloud) — stesso schema del backend selfhosted (v2, vedi [`shared/export-schema.md`](shared/export-schema.md))
- **Collegamento opzionale** al backend selfhosted con token utente normale, riusando `GET/POST /books/export|import` già esistenti
- Stessi 4 temi CSS e componenti UI della versione web

### Step

| Step | Descrizione | Stato |
|------|-------------|---|
| MOBILE-1 | Setup Capacitor (Android) + SQLite locale + UI components | ✅ |
| MOBILE-2 | Scanner nativo + ISBN cascade lato client | 🔜 |
| MOBILE-3 | Export / Import JSON (vedi [`shared/export-schema.md`](shared/export-schema.md)) | — |
| MOBILE-4 | Cloud backup (Drive / iCloud) | — |
| MOBILE-5 | Collegamento opzionale backend selfhosted | — |

> Documentazione completa: [`shared/MOBILE-ROADMAP.md`](shared/MOBILE-ROADMAP.md)

---

## Licenza

MIT
