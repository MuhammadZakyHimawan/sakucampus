# SakuCampus Backend

FastAPI backend untuk SakuCampus: SQLAlchemy dengan SQLite/PostgreSQL lewat `DATABASE_URL`, migrasi Alembic, autentikasi JWT, API domain, NLP dengan fallback Gemini, Telegram Bot, Rule Engine notifikasi, education CMS, Monitoring AI, Security Log, dan laporan PDF.

## Setup

```bash
uv sync
```

Buat `backend/.env` dari `.env.example`, lalu isi variabel utama:

| Variabel | Keterangan |
| --- | --- |
| `DATABASE_URL` | `sqlite:///./sakucampus.db` atau `postgresql+psycopg2://...` |
| `JWT_SECRET` | Rahasia JWT (disebut juga `SECRET_KEY`), minimal 32 karakter |
| `TELEGRAM_BOT_TOKEN` | Token bot; kosong = bot nonaktif |
| `TELEGRAM_MODE` | `polling`, `webhook`, atau `disabled` |
| `TELEGRAM_WEBHOOK_URL` | URL publik saat memakai mode webhook; pasangkan `TELEGRAM_WEBHOOK_SECRET` |
| `ADMIN_EMAILS` | Daftar email admin dipisah koma, mis. `admin@example.com,staff@example.com` |
| `NLP_MODEL_PATH` | Path artifact classifier, default `ml/artifacts/category_classifier.joblib` |
| `GEMINI_API_KEY` | Kunci API Gemini; kosong = fallback dan uji Gemini nonaktif |
| `GEMINI_MODEL` | Model Gemini, default `gemini-flash-lite-latest` |
| `GEMINI_INPUT_COST_PER_1M` / `GEMINI_OUTPUT_COST_PER_1M` | Tarif estimasi per 1 juta token; default `0` |
| `NLP_GEMINI_FALLBACK_CONFIDENCE` | Ambang confidence lokal sebelum fallback ke Gemini, default `0.55` |
| `SECURITY_LOG_RETENTION_DAYS` | Retensi Security Log, default `90` hari |
| `TRUSTED_PROXIES` | IP proxy tepercaya yang boleh mengirim `X-Forwarded-For`, dipisah koma |

## Database

Database existing yang sudah memiliki skema:

```bash
uv run alembic stamp head
uv run alembic current
```

Database kosong:

```bash
uv run alembic upgrade head
```

Migrasi `f3b8c1d2e4a7_add_ai_usage_and_security_logs.py` (turunan `c4d7e9b1a2f3`) menambah tabel `ai_usage_logs` dan `security_logs`. Migrasi `c4d7e9b1a2f3_add_savings_custom_categories_and_cms.py` menambah tipe transaksi `savings`, tabel `expense_categories` dan `education_articles`, serta kolom `goal_contributions.transaction_id`. Pastikan keduanya ikut terpasang.

## Seed dan server

```bash
uv run python -m app.scripts.seed_demo
uv run uvicorn app.main:app --reload --port 8000
```

Akun demo: `andi@example.com` / `demo1234`.

- Health: `GET /health`
- Docs: `GET /docs`
- API prefix: `/api/v1`

## Ringkasan API

Semua rute di bawah ini memakai prefix `/api/v1` dan (kecuali auth register/login) memerlukan header `Authorization: Bearer <token>`.

| Grup | Endpoint | Keterangan |
| --- | --- | --- |
| Auth | `POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `POST /auth/logout` | JWT, logout stateless |
| Profil | `PATCH /users/me` | Nama dan avatar data URL |
| Pengaturan | `GET\|PATCH /settings/finance` | Saldo awal, batas minimum, toggle notifikasi |
| Transaksi | `GET\|POST /transactions`, `GET\|PATCH\|DELETE /transactions/{id}` | Filter tipe, kategori, source, rentang tanggal |
| Kategori kustom | `GET\|POST /expense-categories`, `DELETE /expense-categories/{id}` | Kategori pengeluaran per user |
| Anggaran | `GET\|POST /budgets`, `PATCH\|DELETE /budgets/{id}` | Pemakaian anggaran kategori |
| Goals | `GET\|POST /goals`, `PATCH\|DELETE /goals/{id}`, `GET\|POST /goals/{id}/contributions` | Target tabungan dan setoran |
| Analytics | `GET /analytics/summary`, `GET /analytics/report` | Dashboard dan analitik laporan |
| Notifikasi | `GET /notifications`, `PATCH /notifications/{id}/read`, `POST /notifications/read-all`, `DELETE /notifications/{id}` | Notifikasi Rule Engine |
| Rule Engine | `POST /rule-engine/evaluate` | Evaluasi aturan + notifikasi baru |
| NLP | `POST /nlp/parse`, `GET /nlp/metrics` | Parsing transaksi dan metrik model |
| Telegram | `GET /telegram/status`, `POST /telegram/link-token`, `DELETE /telegram/unlink`, `POST /telegram/webhook` | Tautan akun, webhook, status |
| Laporan | `GET /reports/pdf` | PDF `application/pdf` dengan `Content-Disposition: attachment` |
| Edukasi | `GET /education/articles` | Daftar artikel terbit (butuh token user) |
| CMS edukasi | `GET\|POST /education/admin/articles`, `PATCH\|DELETE /education/admin/articles/{id}` | CRUD khusus admin |
| Monitoring AI | `GET /admin/ai/monitoring/summary`, `GET /admin/ai/monitoring/logs`, `POST /admin/ai/gemini/test` | Statistik request, token, biaya; uji Gemini |
| Security Log | `GET /admin/security/summary`, `GET /admin/security/logs` | Audit login/logout khusus admin |

Contoh parsing NLP: `membeli ketoprak 22k, minuman 4k` menghasilkan beberapa item; tanggal seperti `18 November`, `dd/mm`, dan `kemarin` dikembalikan sebagai field `date`. Endpoint `/nlp/metrics` mengembalikan 404 bila artifact metrik belum tersedia.

Setiap `POST /nlp/parse` mencatat satu baris `ai_usage_logs` untuk classifier lokal. Jika confidence lokal di bawah `NLP_GEMINI_FALLBACK_CONFIDENCE` dan `GEMINI_API_KEY` tersedia, backend memanggil Gemini untuk mengklasifikasi ulang dan mencatat baris `gemini` (`operation=nlp_fallback`) beserta token dan estimasi biayanya. Kegagalan Gemini tidak menggagalkan parsing; error type tetap tercatat.

Security Log mencatat `login_success`, `login_failed`, dan `logout` dengan actor, email target, status, IP, dan User-Agent. IP diambil dari `request.client.host`; `X-Forwarded-For` hanya dipercaya bila IP peer ada di `TRUSTED_PROXIES`. Baris lebih tua dari `SECURITY_LOG_RETENTION_DAYS` dihapus saat startup.

## Admin allow-list

Hak admin tidak disimpan di tabel terpisah. `ADMIN_EMAILS` di `.env` berisi daftar email yang dipisah koma; `get_admin_user` membandingkan email user yang login (case-insensitive) dengan daftar tersebut dan mengembalikan 403 bila tidak cocok. Daftar ini mengunci akses ke `/api/v1/education/admin/articles`, `/api/v1/admin/ai/*`, `/api/v1/admin/security/*`, dan menentukan visibilitas rute frontend `/admin/*`. Restart backend setelah mengubah `ADMIN_EMAILS`; register akun dengan email tersebut sebelum login sebagai admin.

## Semantics tabungan

- Setoran lewat `POST /goals/{id}/contributions` atau perintah Telegram `/nabung 100k NamaTarget` membuat transaksi `type=savings`, `category=Tabungan`, dan `GoalContribution` yang terhubung melalui `goal_contributions.transaction_id`.
- Efeknya: saldo berkurang, `saved_amount` goal bertambah, dan Rule Engine dievaluasi ulang.
- `/batal` membatalkan seluruh transaksi dari pesan Telegram terakhir dalam jendela 15 menit (sadar batch), menghapus kontribusi terkait, lalu mengevaluasi ulang saldo.
- Nilai `source` di database adalah `manual` (label UI: **Website**); transaksi dari Telegram juga tersimpan sebagai `manual` tanpa migrasi sumber terpisah.

## Telegram dan notifikasi

- Mode `polling` atau `webhook` dipilih lewat `TELEGRAM_MODE`; tanpa token, mode otomatis `disabled`.
- `/start <token>` menautkan akun dengan token sekali pakai dari `POST /telegram/link-token`.
- Pesan bahasa alami dicatat sebagai transaksi; perintah lain: `/saldo`, `/ringkasan`, `/budget`, `/goals`, `/nabung`, `/pdf`, `/batal`, `/bantuan`.
- Webhook dilindungi `TELEGRAM_WEBHOOK_SECRET` lewat header `X-Telegram-Bot-Api-Secret-Token`.
- Rule Engine membuat notifikasi dengan dedup berdasarkan `rule_code`/`dedup_key` dan isi pesan, serta mengirimkannya ke Telegram bila user sudah menautkan akun.

## Quality checks

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest
uv run alembic current
```

Test menggunakan SQLite in-memory dan tidak menyentuh database PostgreSQL utama.
