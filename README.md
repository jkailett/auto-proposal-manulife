# Auto Proposal Manulife

Bot proposal asuransi berbasis Flask untuk produk Manulife:

- MiUltimate HealthCare (MiUHC) Reguler
- MiUltimate HealthCare (MiUHC) Smart
- Manulife Critical Care Protection (MCCP)

Build ini sudah disiapkan untuk deployment hosted agar aman dibuka dari Safari di iPhone dan bisa dipasang sebagai web app/PWA.

## Fitur

- Dashboard mobile-first
- Input premi dari file JSON
- Simulasi mode bayar:
  - Tahunan
  - Semesteran
  - Triwulan
  - Bulanan
- PDF Ringkas
- PDF Lengkap
- PWA manifest
- Service worker dasar
- Safe area layout untuk iPhone dan Android
- Health check route untuk hosting

## Struktur File

- `app.py` : aplikasi Flask utama
- `db_loader.py` : loader data dan query premi
- `pdf_generator.py` : generator proposal PDF
- `miuhc_2024.json` : data premi MiUHC
- `MCCP_Manulife.json` : data premi MCCP
- `requirements.txt` : dependency deploy
- `Procfile` : start command production
- `render.yaml` : konfigurasi Render Blueprint
- `README_HOSTED_IPHONE.md` : panduan deploy versi panjang
- `DEPLOY_CHECKLIST.md` : checklist singkat deploy

## Quick Start Lokal

Install dependency:

```bash
pip install -r requirements.txt
```

Jalankan lokal:

```bash
python app.py
```

Buka:

```text
http://127.0.0.1:8080
```

## Quick Deploy Ke Render

1. Upload semua file repo ini ke GitHub
2. Buka [Render Dashboard](https://dashboard.render.com/)
3. Pilih `New +`
4. Pilih `Blueprint`
5. Hubungkan repository GitHub
6. Pilih repo ini
7. Deploy dan tunggu status `Live`
8. Tes:

```text
https://nama-app-anda.onrender.com/health
```

Jika hasilnya `ok`, app sudah live.

## Pasang Di iPhone

1. Buka URL app live di `Safari`
2. Tap `Share`
3. Pilih `Tambah ke Layar Utama`
4. Jika ada opsi `Buka sebagai App Web`, aktifkan
5. Tap `Tambah`

## Catatan Penting

- Untuk iPhone, gunakan URL hosting. Jangan gunakan `localhost`.
- Jika fitur PDF gagal, cek log deploy dan pastikan `reportlab` berhasil terinstall.
- Jika app sudah di-update tapi tampilan lama masih muncul di iPhone, hapus web app dari Home Screen lalu tambahkan lagi.
- Route health check tersedia di `/health`.

## Dokumen Pendukung

- [README_HOSTED_IPHONE.md](README_HOSTED_IPHONE.md)
- [DEPLOY_CHECKLIST.md](DEPLOY_CHECKLIST.md)
