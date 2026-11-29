# SakuCampus Backend

FastAPI backend untuk SakuCampus. Cakupannya mencakup PostgreSQL dan Alembic, autentikasi JWT, API domain keuangan, Telegram Bot, NLP klasifikasi transaksi, Rule Engine, laporan PDF, serta verifikasi dan konsultasi Gemini dengan fallback deterministik bila API key tidak tersedia.

## Setup

```bash
uv sync
```

Buat `backend/.env` dari `.env.example`, lalu isi `DATABASE_URL` dan `JWT_SECRET` minimal 32 karakter. Variabel Telegram bersifat opsional. Untuk mengaktifkan Gemini, isi `GEMINI_API_KEY`; jika kosong, aplikasi memakai parser lokal dan jawaban konsultan berlabel mode demo. Kunci Gemini tidak boleh dikirim ke frontend atau variabel `VITE_*`.

## Telegram live

- Mode gating: `TELEGRAM_MODE=disabled` (default), `polling` (development), atau `webhook` (production). Tanpa `TELEGRAM_BOT_TOKEN`, mode apa pun tetap `disabled`.
- Mode `webhook` aktif hanya bila `TELEGRAM_WEBHOOK_URL` memakai URL HTTPS dan `TELEGRAM_WEBHOOK_SECRET` diisi. Secret dikirim sebagai header `X-Telegram-Bot-Api-Secret-Token` dan diverifikasi dengan perbandingan konstan; secret salah menghasilkan 403.
- Idempotensi (`idempotency`) webhook: catat `update_id` yang sudah diproses di database dan abaikan retry dengan `update_id` sama agar transaksi tidak ganda.
- Pending confirmation saat hasil parser lokal dan Gemini bertentangan memakai penyimpanan **DB-backed** (bukan memori proses), TTL 5 menit. Balasan `1`/`2` mengonsumsi record DB, `/batal` menghapusnya, dan record kedaluwarsa dibersihkan otomatis.

## Database

Cek head migrasi sebelum UAT:

```bash
uv run alembic heads
uv run alembic current
```

`uv run alembic current` harus menunjukkan revisi yang sama dengan `uv run alembic heads`.

Database existing yang sudah memiliki skema:

```bash
uv run alembic stamp head
uv run alembic current
```

Database kosong:

```bash
uv run alembic upgrade head
```

## Seed dan server

```bash
uv run python -m app.scripts.seed_demo
uv run uvicorn app.main:app --reload --port 8000
```

Akun demo: `andi@example.com` / `demo1234`.

- Health: `GET /health`; Docs: `GET /docs`
- Auth: `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `POST /api/v1/auth/logout`
- Domain: `/api/v1/transactions`, `/budgets`, `/goals`, `/notifications`, `/settings`, `/analytics`, `/reports`
- Telegram & NLP: `/api/v1/telegram/*`, `/api/v1/nlp/parse`, `/api/v1/nlp/metrics`, `/api/v1/rule-engine/evaluate`
- Gemini: `POST /api/v1/consultant/chat`; verifikasi transaksi Telegram berjalan otomatis pada pesan non-command bila API key tersedia

## Gemini 3.x

- Konfigurasi live: `GEMINI_MODEL=gemini-3.1-flash-lite` (keluarga Gemini 3.x), `GEMINI_TIMEOUT_SECONDS=10`, dan `GEMINI_API_KEY` hanya di `backend/.env`.
- Fallback dipakai saat kunci kosong, model tidak merespons/timeout, JSON verifikasi tidak valid, atau field wajib verifikasi hilang. Verifikasi lalu memakai parser lokal, sedangkan konsultan mengembalikan ringkasan Rule Engine berlabel mode demo (`mode=fallback`).
- Jangan mengirim kunci ke frontend; klien hanya memanggil endpoint backend.

## Checklist env untuk UAT

- [ ] `backend/.env` dibuat dari `.env.example`; tidak ada secret yang dicommit.
- [ ] `DATABASE_URL` valid dan `JWT_SECRET` minimal 32 karakter.
- [ ] Gemini: kunci hanya di backend, model Gemini 3.x, timeout positif; fallback diuji dengan kunci dikosongkan.
- [ ] Telegram: `disabled` untuk smoke test; `polling` untuk development; `webhook` untuk UAT dengan HTTPS URL + secret.
- [ ] Frontend: `VITE_API_BASE_URL` menunjuk ke backend dan `VITE_USE_MOCK_API` tidak diset/`false` (live) atau `true` bila sengaja mock.
- [ ] Migrasi: `uv run alembic current` sama dengan `uv run alembic heads`.
- [ ] Akun demo `andi@example.com` / `demo1234` dapat login dan alur inti berjalan.
- [ ] Hasil UAT dicatat manual; deploy publik dan UAT live belum dijalankan oleh perubahan artefak CI/deploy ini.

## Deploy Railway + Supabase

Topologi yang dipakai: frontend Vite di Vercel, backend FastAPI di Railway, database Supabase PostgreSQL yang sudah ada. Render dapat memakai perintah build/start yang sama bila dipilih sebagai pengganti Railway.

- `backend/railway.json` memakai `NIXPACKS`, `uv sync --frozen --no-dev`, lalu `uv run alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- Healthcheck Railway memakai `GET /health`. Jalankan satu worker bila Telegram masih `polling`; mode `webhook` aman untuk beberapa worker karena pending dan idempotensi tersimpan di database.
- Simpan `DATABASE_URL`, `JWT_SECRET`, `GEMINI_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET`, dan `TELEGRAM_WEBHOOK_URL` di platform secret store, bukan di repository atau variabel `VITE_*`.
- `DATABASE_URL` Supabase otomatis mendapat `sslmode=require`; pastikan ekstensi `pgcrypto` tersedia untuk `gen_random_uuid()`.
- Set `ENVIRONMENT=production`, `TELEGRAM_MODE=webhook`, HTTPS `TELEGRAM_WEBHOOK_URL`, dan `CORS_ORIGINS=https://<domain-vercel>`.
- Daftarkan webhook ke Telegram dengan `secret_token` yang sama setelah backend live. Jangan jalankan `seed_demo` pada database produksi.
- Urutan deploy: backup Supabase → verifikasi `alembic current`/`heads` → migrate → rollout backend → cek `/health` → daftarkan webhook → smoke test → verifikasi CORS dari Vercel.

## Quality checks

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

Test menggunakan SQLite in-memory dan tidak menyentuh database PostgreSQL utama. Klien Telegram dan Gemini ditimpa dengan fake, sehingga tidak ada panggilan jaringan nyata.
