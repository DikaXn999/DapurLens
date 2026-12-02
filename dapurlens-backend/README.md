# DapurLens Backend

Backend API DapurLens menggunakan FastAPI, SQLAlchemy, dan PostgreSQL.

## 1. Persiapan

Buat dan aktifkan virtual environment:

    python -m venv .venv
    .\.venv\Scripts\Activate.ps1

Instal dependensi:

    python -m pip install -r requirements-dev.txt

## 2. Konfigurasi Environment

Jika file app/.env belum tersedia, salin template:

    Copy-Item .\app\.env.example .\app\.env

Jangan jalankan perintah tersebut jika app/.env sudah ada karena konfigurasi lokal akan tertimpa.

Isi app/.env dengan variabel berikut:

- DATABASE_URL: URL koneksi PostgreSQL.
- SECRET_KEY: kunci acak untuk JWT.
- GEMINI_API_KEY: API key Google Gemini.

Buat SECRET_KEY menggunakan:

    python -c "import secrets; print(secrets.token_urlsafe(32))"

Jangan commit atau membagikan file .env. File ini sudah dikecualikan melalui .gitignore.

Aplikasi akan berhenti dengan pesan yang jelas jika DATABASE_URL atau SECRET_KEY belum tersedia.

## 3. Menjalankan API

    python -m uvicorn app.main:app --reload

API tersedia di http://127.0.0.1:8000.

Dokumentasi API tersedia di http://127.0.0.1:8000/docs.

## 4. Pengujian

    python -m pytest -v

## 5. Import Dataset Resep

Dataset awal DapurLens berisi 50 resep khas daerah yang tersedia di file Excel pada root repository:

    DapurLens_50_Resep_Khas-Daerah.xlsx

Pastikan PostgreSQL aktif, database sudah dibuat, dan konfigurasi DATABASE_URL pada app/.env sudah benar.

Jalankan simulasi import terlebih dahulu untuk memeriksa data tanpa menambahkan resep:

    python .\import_excel.py --dry-run

Jika hasil pemeriksaan sudah benar, jalankan import:

    python .\import_excel.py

Script akan:
- Membaca 50 resep dari file Excel.
- Membuat tabel database yang belum tersedia.
- Melewati resep yang slug-nya sudah ada.
- Menambahkan resep yang belum tersedia tanpa menggandakan data.

Untuk memeriksa jumlah resep, jalankan:

    python -c "from app.database import SessionLocal; from app.models import Food; db = SessionLocal(); print('Total resep:', db.query(Food).count()); db.close()"

Import dapat dijalankan kembali dengan aman jika ada resep yang sudah tersimpan. Resep yang sudah ada tidak akan ditambahkan ulang.
