# SakuCampus

SakuCampus adalah konsultan keuangan proaktif untuk mahasiswa: mencatat transaksi semudah chatting, lalu memantau kondisi keuangan tanpa perhitungan manual.

Repositori ini berisi frontend website (React + Vite + TypeScript + Tailwind) dan backend FastAPI + SQLAlchemy (SQLite atau PostgreSQL lewat `DATABASE_URL`) dengan JWT, Alembic, API domain, NLP, Telegram Bot, Rule Engine notifikasi, CMS edukasi, dan laporan PDF. Frontend bisa berjalan dengan data mock atau terhubung ke API (`VITE_USE_MOCK_API`).

Spesifikasi utama proyek: [`SAKUCAMPUS_MASTER_SPEC.md`](./SAKUCAMPUS_MASTER_SPEC.md).

## Status tahap

- Tahap 0–7 frontend selesai: audit, fondasi, layout/routing, halaman publik, dashboard, transaksi/anggaran, goals/reports/notifikasi/pengaturan, responsive, dan QA.
- Tahap database selesai: skema via SQLAlchemy, foreign key, trigger `updated_at`, dan migrasi Alembic. Migrasi terbaru `f3b8c1d2e4a7_add_ai_usage_and_security_logs.py` menambah tabel `ai_usage_logs` dan `security_logs`; migrasi `c4d7e9b1a2f3_add_savings_custom_categories_and_cms.py` menambah tipe `savings`, kategori pengeluaran kustom, artikel edukasi, dan tautan kontribusi tabungan ke transaksi.
- Tahap backend selesai: auth JWT, profil/pengaturan, transaksi, anggaran, goals, analytics, notifikasi, NLP dengan fallback Gemini, Telegram, Rule Engine, education CMS, Monitoring AI, Security Log, dan PDF.
- Integrasi frontend selesai: mode mock (`VITE_USE_MOCK_API=true`) dan mode API (`false`). Pratinjau PDF membuka tab browser baru; unduh PDF memakai tombol terpisah. Halaman admin meliputi CMS Edukasi, Monitoring AI, dan Security Log.
- Berikutnya: validasi dataset/akurasi NLP, UAT, dan persiapan deployment.

## Fitur utama

- **Auth & profil**: register/login/me/logout JWT, profil dengan avatar data URL, pengaturan keuangan (saldo awal, batas minimum, toggle notifikasi).
- **Transaksi**: `income`, `expense`, `transfer`, `savings`. `source` di database selalu `manual` dan diberi label **Website** di UI; transaksi dari Telegram juga tersimpan sebagai `manual` (tanpa migrasi sumber). Kategori pengeluaran kustom per user via `/api/v1/expense-categories`.
- **NLP**: parsing banyak item dari satu kalimat (`membeli ketoprak 22k, minuman 4k`), tanggal (`18 November`, `dd/mm`, `kemarin`), perbaikan klasifikasi transportasi. `POST /api/v1/nlp/parse` mengembalikan field `date`.
- **Telegram Bot**: polling atau webhook, tautan akun via `/start` + token sekali pakai, pencatatan bahasa alami, `/nabung`, `/batal` yang sadar batch, laporan PDF, dan notifikasi real-time.
- **Rule Engine**: evaluasi aturan anggaran/saldo/goal dengan dedup berdasarkan pesan, dikontrol toggle di pengaturan keuangan.
- **Education CMS**: `GET /api/v1/education/articles` untuk artikel terbit; `/api/v1/education/admin/articles` untuk CRUD admin. Daftar admin dari `ADMIN_EMAILS`. Rute demo frontend `/admin/cms` hanya tampil untuk admin.
- **Monitoring AI**: admin dapat melihat jumlah request, success rate, pemakaian token, dan estimasi biaya Gemini/NLP lokal; tersedia tombol uji Gemini dan fallback Gemini saat confidence classifier lokal rendah.
- **Security Log**: audit login sukses/gagal dan logout lengkap dengan waktu (jam/menit/detik), actor, email target, status, alamat IP, dan device. Data disimpan 90 hari dan mendukung `X-Forwarded-For` hanya dari proxy tepercaya.
- **Laporan**: pratinjau PDF di tab baru dan tombol unduh terpisah.

## Prasyarat

- Node.js 20+ (Vite 6 membutuhkan Node 18+)
- npm 10+
- Python 3.13+
- `uv` 0.11+
- PostgreSQL 18+ opsional; SQLite juga didukung lewat `DATABASE_URL`

## Menjalankan frontend

```bash
cd frontend
npm install
npm run dev
```

Buka `http://localhost:5173`. Salin `frontend/.env.example` menjadi `frontend/.env` untuk mengatur `VITE_API_BASE_URL` dan `VITE_USE_MOCK_API`.

## Menjalankan backend

```bash
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Salin `backend/.env.example` menjadi `backend/.env` untuk instalasi baru, lalu isi:

```env
DATABASE_URL=sqlite:///./sakucampus.db
JWT_SECRET=MINIMAL_32_KARAKTER_ACAK
TELEGRAM_BOT_TOKEN=
TELEGRAM_WEBHOOK_URL=
ADMIN_EMAILS=admin@example.com
GEMINI_API_KEY=
GEMINI_MODEL=gemini-flash-lite-latest
GEMINI_INPUT_COST_PER_1M=0
GEMINI_OUTPUT_COST_PER_1M=0
NLP_GEMINI_FALLBACK_CONFIDENCE=0.55
SECURITY_LOG_RETENTION_DAYS=90
TRUSTED_PROXIES=
```

`DATABASE_URL` juga bisa berupa `postgresql+psycopg2://sakucampus:PASSWORD@localhost:5432/sakucampus`. Variabel lingkungan utama:

| Variabel | Keterangan |
| --- | --- |
| `DATABASE_URL` | Koneksi SQLite atau PostgreSQL; dipakai SQLAlchemy dan Alembic |
| `SECRET_KEY` / `JWT_SECRET` | Rahasia penandatanganan JWT di backend, minimal 32 karakter (nama variabel di `.env`: `JWT_SECRET`) |
| `TELEGRAM_BOT_TOKEN` | Token bot; kosong berarti bot nonaktif |
| `TELEGRAM_WEBHOOK_URL` | URL publik untuk mode webhook; mode alternatif: `TELEGRAM_MODE=polling` |
| `ADMIN_EMAILS` | Daftar email admin dipisah koma, untuk CMS, Monitoring AI, dan Security Log |
| `GEMINI_API_KEY` | Kunci API Gemini; kosong berarti fallback Gemini nonaktif dan uji Gemini gagal |
| `GEMINI_MODEL` | Model Gemini yang dipakai, default `gemini-flash-lite-latest` |
| `GEMINI_INPUT_COST_PER_1M` / `GEMINI_OUTPUT_COST_PER_1M` | Tarif per 1 juta token untuk estimasi biaya; default `0` (free tier) |
| `NLP_GEMINI_FALLBACK_CONFIDENCE` | Ambang confidence lokal untuk memanggil Gemini, default `0.55` |
| `SECURITY_LOG_RETENTION_DAYS` | Retensi Security Log dalam hari, default `90` |
| `TRUSTED_PROXIES` | Daftar IP proxy tepercaya (koma) yang boleh mengirim `X-Forwarded-For` |
| `VITE_USE_MOCK_API` | Frontend: `true` memakai mock, `false` memakai API HTTP |
| `VITE_API_BASE_URL` | Base URL API frontend, default `http://localhost:8000/api/v1` |

`backend/.env` dan seluruh file `.env` sudah di-ignore oleh Git. Jangan commit password database, JWT secret, atau token bot.

Untuk database yang sudah berisi skema tanpa riwayat Alembic:

```bash
uv run alembic stamp head
uv run alembic current
```

Untuk database kosong, jalankan `uv run alembic upgrade head`. Migrasi `f3b8c1d2e4a7_add_ai_usage_and_security_logs.py` harus ikut terpasang agar Monitoring AI dan Security Log tersedia; migrasi `c4d7e9b1a2f3_add_savings_custom_categories_and_cms.py` memasang tipe `savings`, kategori kustom, dan CMS.

Seed akun demo (opsional), lalu jalankan server:

```bash
uv run python -m app.scripts.seed_demo
```

- Health check: `http://localhost:8000/health`
- Dokumentasi OpenAPI: `http://localhost:8000/docs`
- API prefix: `http://localhost:8000/api/v1`

Endpoint utama:

| Grup | Endpoint contoh |
| --- | --- |
| Auth | `/api/v1/auth/register`, `/login`, `/me`, `/logout` |
| Profil & pengaturan | `PATCH /api/v1/users/me`, `GET|PATCH /api/v1/settings/finance` |
| Transaksi & kategori | `/api/v1/transactions`, `/api/v1/expense-categories` |
| Anggaran & goals | `/api/v1/budgets`, `/api/v1/goals`, `/api/v1/goals/{id}/contributions` |
| Analytics & notifikasi | `/api/v1/analytics/summary`, `/api/v1/analytics/report`, `/api/v1/notifications` |
| NLP & Rule Engine | `POST /api/v1/nlp/parse`, `POST /api/v1/rule-engine/evaluate` |
| Telegram & laporan | `/api/v1/telegram/*`, `GET /api/v1/reports/pdf` |
| Edukasi | `/api/v1/education/articles`, `/api/v1/education/admin/articles` |
| Monitoring AI | `/api/v1/admin/ai/monitoring/summary`, `/logs`, `POST /api/v1/admin/ai/gemini/test` |
| Security Log | `/api/v1/admin/security/summary`, `/api/v1/admin/security/logs` |

### Akun demo frontend & backend

| Field    | Nilai            |
| -------- | ---------------- |
| Email    | `andi@example.com` |
| Password | `demo1234`       |

Kredensial yang sama dipakai oleh mock frontend dan seed backend. Halaman login frontend menyediakan tombol "Isi otomatis". Saat `VITE_USE_MOCK_API=false`, login memakai JWT backend.

## Script frontend

Dijalankan dari folder `frontend`:

| Perintah            | Kegunaan                                      |
| ------------------- | --------------------------------------------- |
| `npm run dev`       | Menjalankan development server (port 5173)    |
| `npm run build`     | Typecheck + build production ke `dist/`       |
| `npm run preview`   | Pratinjau hasil build                         |
| `npm run lint`      | ESLint seluruh proyek                         |
| `npm run typecheck` | TypeScript `--noEmit`                         |
| `npm run test`      | Menjalankan unit test (Vitest)                |
| `npm run test:watch`| Unit test mode watch                          |

## Script backend

Dijalankan dari folder `backend`:

| Perintah | Kegunaan |
| --- | --- |
| `uv sync` | Memasang dependency sesuai `uv.lock` |
| `uv run uvicorn app.main:app --reload` | Menjalankan API development |
| `uv run pytest` | Menjalankan test |
| `uv run ruff check .` | Lint |
| `uv run ruff format --check .` | Cek format |
| `uv run alembic current` | Melihat revisi migrasi aktif |
| `uv run alembic upgrade head` | Menerapkan seluruh migrasi |
| `uv run alembic stamp head` | Menandai database existing sebagai sudah baseline |
| `uv run python -m app.scripts.seed_demo` | Membuat akun demo idempoten |

## Halaman & routing

### Public

| Route             | Halaman         |
| ----------------- | --------------- |
| `/`               | Landing page    |
| `/login`          | Login           |
| `/register`       | Register        |
| `/forgot-password`| Forgot password |

### Student (butuh login)

| Route                 | Halaman              |
| --------------------- | -------------------- |
| `/dashboard`          | Dashboard            |
| `/transactions`       | Transaksi (CRUD)     |
| `/budgets`            | Anggaran             |
| `/goals`              | Target tabungan      |
| `/reports`            | Laporan + PDF        |
| `/notifications`      | Notifikasi           |
| `/education`          | Edukasi finansial    |
| `/settings/profile`   | Profil               |
| `/settings/telegram`  | Integrasi Telegram   |
| `/settings/finance`   | Pengaturan keuangan  |

Route student dilindungi `ProtectedRoute`; pengguna tanpa sesi diarahkan ke `/login`.

### Admin

| Route                   | Halaman                                |
| ----------------------- | -------------------------------------- |
| `/admin/cms`            | Kelola artikel edukasi                 |
| `/admin/ai-monitoring`  | Monitoring Gemini dan NLP lokal        |
| `/admin/security-log`   | Audit login/logout                     |

Rute admin hanya tampil untuk email yang terdaftar di `ADMIN_EMAILS`; seluruh API admin tetap memvalidasi hak akses di backend. Akun admin dibuat lewat register dengan email yang sama persis, lalu backend harus di-restart setelah mengubah `ADMIN_EMAILS` karena `get_settings()` di-cache.

## Data demo & penyimpanan

- Mode mock (`VITE_USE_MOCK_API=true`): angka adalah **data contoh** dan ditandai di UI sebagai data demo.
- Mode mock menyimpan transaksi, anggaran, goals, notifikasi, preferensi, dan status Telegram di `localStorage`; dataset di-seed ulang otomatis setiap bulan.
- Reset data demo: hapus seluruh data situs (Application → Local Storage) di browser, lalu muat ulang halaman.
- Mode API (`VITE_USE_MOCK_API=false`): data berasal dari backend dan tersimpan di database yang ditentukan `DATABASE_URL`.
- Saldo dihitung dari `initialBalance + total income - total expense - total savings`; transfer internal tidak dihitung sebagai pemasukan/pengeluaran konsumtif (lihat `src/utils/calculations.ts` dan perhitungan backend).
- Mock data terpusat di `src/mocks/`, diakses lewat lapisan service di `src/services/`.

## Mode mock dan integrasi API

| Fitur                | Kondisi saat ini                                                        |
| -------------------- | ----------------------------------------------------------------------- |
| Autentikasi          | JWT backend di `/api/v1/auth/*`; frontend memakai JWT saat mode API     |
| Transaksi & anggaran | CRUD via API saat mode API; mock service + localStorage saat mode mock  |
| Dashboard & laporan  | Dihitung dari data backend atau dataset mock yang sama                  |
| Notifikasi           | Dihasilkan Rule Engine dengan dedup; status baca tersimpan di backend    |
| Telegram             | Bot nyata via polling/webhook; mode mock hanya simulasi status tautan   |
| Ubah password        | Dikelola lewat backend pada mode API; simulasi pada mode mock           |
| Monitoring AI        | Halaman admin memakai API `/admin/ai/*`; tidak tersedia di mode mock    |
| Security Log         | Halaman admin memakai API `/admin/security/*`; tidak tersedia di mode mock |

## Konfigurasi frontend

- Salin `frontend/.env.example` menjadi `frontend/.env` bila ingin mengatur variabel.
- `VITE_API_BASE_URL` — base URL API (default `http://localhost:8000/api/v1`).
- `VITE_USE_MOCK_API` — `true` (default) memakai mock service; `false` memakai HTTP API.
- Helper HTTP bertipe tersedia di `frontend/src/services/api-client.ts` (`apiRequest`, `ApiError`).

## Struktur folder

```text
backend/
├── app/
│   ├── api/v1/        # Router auth, domain, nlp, telegram, rule engine, education
│   ├── core/          # Security, dependency, JWT, kategori
│   ├── models/        # Model SQLAlchemy (termasuk artikel & kategori kustom)
│   ├── modules/       # NLP, Telegram, Rule Engine, PDF
│   ├── schemas/       # Schema Pydantic camelCase
│   ├── scripts/       # Seed demo
│   ├── services/      # Service domain
│   ├── config.py
│   ├── database.py
│   └── main.py
├── migrations/        # Riwayat Alembic, termasuk c4d7e9b1a2f3
├── tests/
├── alembic.ini
└── pyproject.toml

frontend/
├── public/
├── src/
│   ├── app/          # App, router, providers
│   ├── components/   # UI, layout, charts, feedback
│   ├── features/     # auth, dashboard, transactions, budgets, goals,
│   │                 # reports, notifications, education, profile, telegram,
│   │                 # finance, landing, admin
│   ├── hooks/        # FinanceDataProvider + context
│   ├── layouts/      # PublicLayout, AppLayout
│   ├── lib/          # config, constants, kategori, navigasi, util kecil
│   ├── mocks/        # data demo terpusat
│   ├── services/     # mock service + api-client
│   ├── styles/       # design tokens & global styles
│   ├── types/        # tipe domain
│   └── utils/        # perhitungan, format mata uang/tanggal, CSV
└── package.json
```

## Asumsi

- Mata uang MVP: IDR dengan format `Rp1.250.000`.
- Ambang status anggaran: 75% (Waspada) dan 100% (Melebihi), dapat diubah di `src/lib/config.ts`.
- Periode default dashboard: 30 hari.
- Saldo awal akun demo: Rp1.000.000; batas saldo minimum: Rp250.000.
- Transfer internal tidak dihitung sebagai pengeluaran konsumtif atau pemasukan baru.
- Setoran tabungan mengurangi saldo dan menambah progres goal yang bersangkutan.
- Konten Edukasi dikelola lewat CMS; artikel terbit tampil di halaman edukasi.
- Mode mock dan data demo bukan untuk production; logout backend bersifat stateless (token valid sampai kedaluwarsa 24 jam).

## Verifikasi kualitas

Frontend:

```bash
cd frontend
npm run lint
npm run typecheck
npm run test
npm run build
```

Backend:

```bash
cd backend
uv run ruff check .
uv run ruff format --check .
uv run pytest
uv run alembic current
```

Unit test frontend mencakup perhitungan keuangan, periode, format/serialisasi, service transaksi/anggaran/goals/settings/analytics, komponen loading, api-client, serta smoke test rute dan proteksi login. Test backend mencakup health, auth, validasi, transaksi, NLP, Telegram, rule engine, laporan PDF, dan CMS.

## Pekerjaan berikutnya

1. Perluas dataset dan evaluasi akurasi klasifikasi NLP.
2. UAT alur website + Telegram dan uji integrasi end-to-end.
3. Siapkan deployment dengan PostgreSQL dan webhook Telegram.
4. Tambahkan pengelolaan konten edukasi produksi di luar rute demo `/admin/cms`.
