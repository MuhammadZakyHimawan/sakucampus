# SakuCampus

SakuCampus adalah konsultan keuangan proaktif untuk mahasiswa: mencatat transaksi semudah chatting, lalu memantau kondisi keuangan tanpa perhitungan manual.

Repositori ini berisi **website frontend MVP** (React + Vite + TypeScript) dan **backend FastAPI** lengkap dengan JWT, API domain, Telegram Bot, NLP klasifikasi, Rule Engine, laporan PDF, dan integrasi Gemini. Frontend memakai API live secara default; mock/localStorage hanya aktif jika `VITE_USE_MOCK_API=true`. Kunci Gemini hanya dibaca di backend.

Spesifikasi utama proyek: [`SAKUCAMPUS_MASTER_SPEC.md`](./SAKUCAMPUS_MASTER_SPEC.md).

## Status tahap

- Selesai: Tahap 0–7 frontend (audit, fondasi, layout/routing, halaman publik, dashboard, transaksi/anggaran, goals/reports/notifikasi/pengaturan, responsive, dan QA).
- Selesai: database PostgreSQL, 10 tabel (termasuk idempotensi dan pending Telegram), 7 foreign key, trigger `updated_at`, role aplikasi, dan Alembic sampai head `c4d8e7a1f9b2`.
- Selesai: backend autentikasi (register/login/me/logout, JWT Bearer, seed akun demo) dan backend lanjutan (API domain, Telegram Bot, NLP, Rule Engine, PDF, verifikasi/konsultan Gemini dengan fallback).
- **Tahap 8 (integrasi live + UAT) sedang berlangsung**: frontend/backend sudah siap dihubungkan, tetapi pengujian memakai kredensial nyata dan penerimaan pengguna masih perlu dilaksanakan.
- Bagian dokumentasi/env yang sudah dirapikan pada Tahap 8: mode Telegram aman, contoh tanpa secret, dan checklist E2E/UAT. Belum ada commit, deploy, atau CI yang dijalankan untuk pembaruan ini.

## Prasyarat

- Node.js 20+ (Vite 6 membutuhkan Node 18+)
- npm 10+
- Python 3.13+
- `uv` 0.11+
- PostgreSQL 18+ dengan database dan role `sakucampus`

## Menjalankan frontend

```bash
cd frontend
npm install
npm run dev
```

Buka `http://localhost:5173`.

## Menjalankan backend

```bash
cd backend
uv sync
```

Salin `backend/.env.example` menjadi `backend/.env` untuk instalasi baru, lalu isi:

```env
DATABASE_URL=postgresql+psycopg2://sakucampus:PASSWORD@localhost:5432/sakucampus
JWT_SECRET=MINIMAL_32_KARAKTER_ACAK
```

`backend/.env` dan seluruh file `.env` sudah di-ignore oleh Git. Jangan commit password database atau JWT secret.

Untuk database yang sudah berisi skema (kondisi saat ini):

```bash
uv run alembic stamp head
uv run alembic current
```

Untuk database kosong, jalankan migrasi baseline:

```bash
uv run alembic upgrade head
```

Seed akun demo, lalu jalankan server:

```bash
uv run python -m app.scripts.seed_demo
uv run uvicorn app.main:app --reload --port 8000
```

- Health check: `http://localhost:8000/health`
- Dokumentasi OpenAPI: `http://localhost:8000/docs`
- API prefix: `http://localhost:8000/api/v1`

Endpoint autentikasi yang tersedia:

| Method | Endpoint | Keterangan |
| --- | --- | --- |
| POST | `/api/v1/auth/register` | Registrasi dan langsung mendapat token |
| POST | `/api/v1/auth/login` | Login dengan email dan password |
| GET | `/api/v1/auth/me` | Profil user dari Bearer token |
| POST | `/api/v1/auth/logout` | Logout stateless (client membuang token) |
| GET | `/health` | Status API dan koneksi database |

### Akun demo frontend & backend

| Field    | Nilai            |
| -------- | ---------------- |
| Email    | `andi@example.com` |
| Password | `demo1234`       |

Kredensial yang sama dipakai oleh mock frontend dan seed backend. Autentikasi frontend masih simulasi; backend sudah memakai password bcrypt dan JWT. Halaman login frontend menyediakan tombol "Isi otomatis".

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
| `uv run uvicorn app.main:app --reload --port 8000` | Menjalankan API development |
| `uv run pytest` | Menjalankan test |
| `uv run ruff check .` | Lint |
| `uv run ruff format --check .` | Cek format |
| `uv run alembic current` | Melihat revisi migrasi aktif |
| `uv run alembic upgrade head` | Menerapkan migrasi pada database kosong |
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
| `/reports`            | Laporan              |
| `/consultant`         | Konsultan keuangan   |
| `/notifications`      | Notifikasi           |
| `/education`          | Edukasi finansial    |
| `/settings/profile`   | Profil               |
| `/settings/telegram`  | Integrasi Telegram   |
| `/settings/finance`   | Pengaturan keuangan  |

Route student dilindungi `ProtectedRoute`; pengguna tanpa sesi diarahkan ke `/login`.

## Data demo & penyimpanan

- Semua angka adalah **data contoh** dan ditandai di UI sebagai data demo.
- Data transaksi, anggaran, goals, notifikasi, preferensi, dan status Telegram disimpan di `localStorage` agar interaksi bertahan selama sesi/browser.
- Dataset transaksi & anggaran di-seed ulang otomatis setiap bulan agar periode demo tetap relevan.
- Untuk mereset data demo: hapus seluruh data situs (Application → Local Storage) di browser, lalu muat ulang halaman.
- Saldo dihitung dari `initialBalance + total income - total expense` (lihat `src/utils/calculations.ts`).
- Mock data terpusat di `src/mocks/`, diakses melalui lapisan service di `src/services/`.

## Status integrasi

| Fitur                | Kondisi saat ini                                                                       |
| -------------------- | -------------------------------------------------------------------------------------- |
| Autentikasi          | Backend JWT di `/api/v1/auth/*`; frontend menyimpan sesi di localStorage                |
| Transaksi & anggaran | API backend dipakai saat live; mock/localStorage hanya dengan `VITE_USE_MOCK_API=true`  |
| Dashboard & laporan  | Dihitung dari data API backend atau data mock; PDF tersedia                            |
| Notifikasi           | Rule Engine backend atau data mock/localStorage                                        |
| Telegram             | Mode default `disabled`; `polling`/`webhook` aktif bila token diisi                    |
| Gemini               | Verifikasi transaksi + konsultan; fallback demo bila kunci tidak tersedia              |
| Ubah password        | Simulasi di mode mock; backend menyediakan endpoint perubahan password                 |

## Persiapan integrasi backend

- Salin `frontend/.env.example` menjadi `frontend/.env` bila ingin mengatur variabel.
- `VITE_API_BASE_URL` — base URL API (default `http://localhost:8000/api/v1`).
- `VITE_USE_MOCK_API` — hanya `true` yang memakai mock service. Tanpa variabel ini atau dengan nilai `false`, frontend memakai API live; nilai lain ditolak.
- Helper HTTP bertipe tersedia di `frontend/src/services/api-client.ts` (`apiRequest`, `ApiError`).
- Backend dapat dipanggil di `http://localhost:8000/api/v1`, termasuk `/auth/*`, `/transactions`, `/telegram/*`, `/nlp/*`, `/rule-engine/*`, `/reports/*`, dan `/consultant/chat`.
- Service domain memiliki dua mode; penggantian ke HTTP tidak mengubah komponen karena kontrak fungsi dan tipe data sudah dipisahkan.
- Untuk Gemini, isi `GEMINI_API_KEY`, `GEMINI_MODEL` (Gemini 3.x, default `gemini-3.1-flash-lite`), dan `GEMINI_TIMEOUT_SECONDS` di `backend/.env` (lihat `.env.example`). Jangan menaruh kunci di variabel `VITE_*`.
- Tanpa API key, verifikasi memakai hasil parser lokal dan konsultan menampilkan ringkasan deterministik berlabel “mode demo”.

## Checklist E2E/UAT live (Tahap 8)

Jalankan checklist ini manual dengan kredensial nyata dan catat hasilnya. Pembaruan dokumentasi ini tidak menjalankan commit, deploy, maupun CI.

- [ ] `backend/.env` berisi `DATABASE_URL`, `JWT_SECRET` minimal 32 karakter, dan (bila diuji) `GEMINI_API_KEY`; tidak ada secret di Git atau variabel `VITE_*`.
- [ ] `uv run alembic current` sama dengan revisi `uv run alembic heads`; seed demo berhasil.
- [ ] `VITE_API_BASE_URL` mengarah ke backend live dan `VITE_USE_MOCK_API` tidak diset atau `false` untuk mode live.
- [ ] Login dengan `andi@example.com` / `demo1234`; CRUD transaksi, anggaran, goals, notifikasi, laporan, dan PDF berfungsi.
- [ ] `/consultant` menjawab dengan model Gemini 3.x (`mode: gemini`); tanpa kunci, jawaban fallback berlabel demo.
- [ ] Telegram: `disabled` saat tanpa token; `polling` saat development; `webhook` memakai HTTPS + secret dan menolak secret salah.
- [ ] Alur Telegram: `/start <token>`, chat transaksi, konfirmasi benturan (`1`/`2`), `/konsultan`, dan `/batal`.
- [ ] Webhook retry dengan `update_id` sama tidak membuat transaksi ganda; konfirmasi pending tersimpan di DB dan kedaluwarsa sesuai TTL.
- [ ] `npm run lint`, `npm run typecheck`, `npm run test`, `npm run build`, `uv run ruff check .`, `uv run ruff format --check .`, dan `uv run pytest` lolos.

## Struktur folder

```text
backend/
├── app/
│   ├── api/v1/        # Router auth, domain, Telegram, NLP, laporan, konsultan
│   ├── core/          # Security, dependency, JWT, kategori
│   ├── models/        # Model SQLAlchemy
│   ├── modules/       # NLP, rule engine, Telegram, reports, Gemini
│   ├── schemas/       # Pydantic schema camelCase
│   ├── scripts/       # Seed demo
│   ├── services/      # Service domain dan analitik
│   ├── config.py
│   ├── database.py
│   └── main.py
├── migrations/        # Migrasi Alembic
├── tests/
├── alembic.ini
└── pyproject.toml

frontend/
├── public/
├── src/
│   ├── app/          # App, router, providers
│   ├── components/   # UI, layout, charts, feedback
│   ├── features/     # auth, dashboard, transactions, budgets, goals,
│   │                 # reports, consultant, notifications, education, profile,
│   │                 # telegram, finance, landing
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
- Konten Edukasi bersifat statis dan ditandai sebagai contoh.
- Mock auth, penyimpanan localStorage, dan simulasi Telegram **bukan** untuk production; alur live memakai backend API.
- Logout backend bersifat stateless; token tetap valid sampai kedaluwarsa (24 jam).
- Mode live adalah default; mock hanya untuk demo lokal bila `VITE_USE_MOCK_API=true`.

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

Unit test frontend mencakup perhitungan keuangan, periode, format/serialisasi, service transaksi/anggaran/goals/settings/analytics/konsultan, halaman konsultan, komponen loading, api-client, serta smoke test rute dan proteksi login. Test backend mencakup health, autentikasi, API domain, Telegram, NLP, Rule Engine, PDF, dan alur Gemini (validasi JSON, konflik verifikasi, konsultasi, serta fallback tanpa API key).

## Pekerjaan berikutnya

1. Uji integrasi dengan API key Gemini asli dan Telegram live.
2. Uji penerimaan pengguna untuk alur chat transaksi, konfirmasi, dan konsultasi.
3. Tambah opsi penyimpanan riwayat konsultasi bila diperlukan.
4. Siapkan deploy/CI dan dokumentasi operasional.
