# Deploy Checklist

## Sebelum Upload Ke GitHub

- Pastikan file ini ada di root repo:
  - `app.py`
  - `db_loader.py`
  - `pdf_generator.py`
  - `miuhc_2024.json`
  - `MCCP_Manulife.json`
  - `requirements.txt`
  - `render.yaml`
  - `Procfile`
- Pastikan tidak ada folder `__pycache__`

## Saat Deploy Di Render

- Pilih `Blueprint`
- Repo berhasil terbaca
- Build command menggunakan `pip install -r requirements.txt`
- Start command menggunakan `gunicorn app:app --workers 2 --threads 4 --timeout 120`
- Health check path adalah `/health`

## Setelah Deploy

- Cek `/health`
- Cek halaman `/`
- Cek halaman `/mccp`
- Cek `/manifest.json`
- Cek tombol `PDF Ringkas`

## Saat Memasang Di iPhone

- Gunakan `Safari`
- Buka URL hasil deploy
- Pastikan halaman tampil penuh
- Tambahkan ke `Layar Utama`
- Jika ada cache lama, hapus web app lalu tambahkan ulang
