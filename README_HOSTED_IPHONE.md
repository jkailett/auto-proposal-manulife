# Auto Proposal Manulife Hosted iPhone Ready

Paket ini ditujukan untuk deployment ke hosting agar aman dibuka dari Safari dan bisa dipasang sebagai web app di iPhone.

## Isi Paket

- `app.py`
- `db_loader.py`
- `pdf_generator.py`
- `miuhc_2024.json`
- `MCCP_Manulife.json`
- `requirements.txt`
- `Procfile`
- `render.yaml`
- `.gitignore`

## Kenapa Paket Ini Lebih Cocok Untuk iPhone

- Sudah ada `manifest.json`, `service worker`, dan `apple-touch-icon`
- Sudah ada route `/health` untuk health check hosting
- Sudah ada header keamanan dasar untuk mode hosted
- `requirements.txt` sudah menambahkan `gunicorn`
- Bisa langsung dipakai di Render dengan `render.yaml`

## Cara Deploy Paling Aman Untuk iPhone

Rekomendasi alur:

1. Upload folder ini ke GitHub
2. Deploy ke Render
3. Buka URL hasil deploy di Safari iPhone
4. Tambahkan ke Home Screen

## Step By Step Deploy Ke Render

### A. Siapkan Repo GitHub

1. Buat repository baru di GitHub, misalnya `auto-proposal-manulife`
2. Upload seluruh isi folder ini ke root repository
3. Pastikan file utama ada di root repo:
   - `app.py`
   - `requirements.txt`
   - `render.yaml`

### B. Deploy Di Render

1. Buka [Render Dashboard](https://dashboard.render.com/)
2. Login
3. Pilih `New +`
4. Pilih `Blueprint`
5. Hubungkan ke repository GitHub Anda
6. Pilih repo `auto-proposal-manulife`
7. Render akan membaca `render.yaml` otomatis
8. Lanjutkan deploy
9. Tunggu hingga status service menjadi `Live`

Build command yang dipakai:

```text
pip install -r requirements.txt
```

Start command yang dipakai:

```text
gunicorn app:app --workers 2 --threads 4 --timeout 120
```

Health check:

```text
/health
```

### C. Tes Setelah Deploy

Setelah service live, buka URL Render Anda lalu cek:

- `/`
- `/mccp`
- `/manifest.json`
- `/health`

Contoh:

```text
https://nama-app-anda.onrender.com/health
```

Jika hasilnya `ok`, app sudah sehat.

## Step By Step Pasang Di iPhone

Setelah URL live:

1. Buka `Safari` di iPhone
2. Buka URL app yang sudah live
3. Pastikan halaman utama tampil normal
4. Tap tombol `Share`
5. Pilih `Tambah ke Layar Utama`
6. Aktifkan `Buka sebagai App Web` jika opsi itu muncul
7. Tap `Tambah`

Setelah itu ikon app akan muncul di Home Screen iPhone dan terbuka seperti aplikasi.

## Jika Ingin Deploy Tanpa Laptop

Paling realistis:

1. Simpan folder ini di cloud drive
2. Upload ke GitHub lewat browser atau aplikasi GitHub
3. Buka dashboard Render dari Safari
4. Hubungkan repo dan deploy

Tetapi untuk upload file dalam jumlah banyak, laptop atau PC tetap lebih aman dan lebih cepat.

## Catatan Penting

- Untuk iPhone, gunakan URL hosting. Jangan gunakan `localhost`.
- Jika PDF gagal di server, cek log deploy dan pastikan `reportlab` berhasil terinstall.
- Jika setelah update file app tidak berubah di iPhone, hapus web app dari Home Screen lalu tambahkan lagi.
- Jika ingin domain sendiri, pasang custom domain setelah deploy Render selesai.
