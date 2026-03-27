# =============================================================================
# app.py — Auto Proposal Manulife | Pydroid 3 Edition  v3.0
# Produk   : MiUHC (Reguler & Smart), MCCP
# Arsitektur: Flask + db_loader + pdf_generator
# FIX v3.0 : href &amp; bug, tambah route PDF Lengkap, form nama nasabah/agen
# =============================================================================

from flask import Flask, Response, abort, redirect, request, render_template_string
import importlib.util
import json
import os
import sys


# ---------------------------------------------------------------------------
# LOADER: db_loader  (aman di Pydroid saat dijalankan via exec)
# ---------------------------------------------------------------------------
def _load_module(name, filename):
    """
    Loader aman untuk Pydroid 3.
    Pydroid menjalankan script via exec() sehingga __file__ tidak tersedia
    dan sys.argv[0] mengarah ke iiec_run.py, bukan app.py.
    Solusi: prioritaskan os.getcwd() + scan call stack.
    """
    # 1. Coba import biasa dulu (jika sudah di sys.path)
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        if getattr(exc, "name", "") != name:
            raise

    # 2. Kumpulkan kandidat folder
    candidates = []

    # os.getcwd() = folder aktif Pydroid saat script dijalankan (PRIORITAS)
    candidates.append(os.getcwd())

    # __file__ tersedia di mode normal (bukan exec)
    if "__file__" in globals():
        candidates.append(os.path.dirname(os.path.abspath(__file__)))

    # sys.argv[0] bisa iiec_run.py — coba foldernya & parent
    if sys.argv and sys.argv[0]:
        argv_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
        candidates.append(argv_dir)
        candidates.append(os.path.dirname(argv_dir))

    # Scan call stack — temukan .py yang sebenarnya memanggil kita
    import traceback as _tb
    for frame in _tb.extract_stack():
        fn = frame.filename
        if fn and fn != "<string>" and fn.endswith(".py"):
            candidates.append(os.path.dirname(os.path.abspath(fn)))

    # Deduplicate, pertahankan urutan
    seen, unique = set(), []
    for c in candidates:
        if c and c not in seen:
            seen.add(c)
            unique.append(c)

    for base in unique:
        path = os.path.join(base, filename)
        if not os.path.exists(path):
            continue
        spec = importlib.util.spec_from_file_location(name, path)
        if not spec or not spec.loader:
            continue
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        return mod

    # 3. Fallback Android: scan storage umum hingga kedalaman terbatas
    android_roots = [
        "/storage/emulated/0",
        "/sdcard",
        "/storage/self/primary",
    ]
    skip_dirs = {
        "android", "dcim", "movies", "music", "pictures", "whatsapp",
        "telegram", "snapchat", "downloads_cache",
    }
    for root in android_roots:
        if not os.path.isdir(root):
            continue
        base_depth = root.rstrip(os.sep).count(os.sep)
        for dirpath, dirnames, filenames in os.walk(root):
            depth = dirpath.rstrip(os.sep).count(os.sep) - base_depth
            if depth > 5:
                dirnames[:] = []
                continue
            dirnames[:] = [
                d for d in dirnames
                if not d.startswith(".") and d.lower() not in skip_dirs
            ]
            if filename not in filenames:
                continue
            path = os.path.join(dirpath, filename)
            spec = importlib.util.spec_from_file_location(name, path)
            if not spec or not spec.loader:
                continue
            mod = importlib.util.module_from_spec(spec)
            sys.modules[name] = mod
            spec.loader.exec_module(mod)
            return mod

    searched = "\n  ".join(unique)
    raise ModuleNotFoundError(
        f"\n[ERROR] {filename} tidak ditemukan.\n"
        f"Folder yang dicari:\n  {searched}\n\n"
        f"SOLUSI: Pastikan semua file ada di SATU FOLDER yang sama:\n"
        f"  app.py | db_loader.py\n"
        f"  miuhc_2024.json | MCCP_Manulife.json\n\n"
        f"Catatan: pdf_generator.py hanya dibutuhkan saat fitur PDF dipakai."
    )


_db   = _load_module("db_loader", "db_loader.py")
_pdfg = None

dm = _db.dm
AUTO_CLEAN_EVERY = _db.AUTO_CLEAN_EVERY
CACHE_MAX_SIZE   = _db.CACHE_MAX_SIZE


def _get_pdf_generator():
    """Load pdf_generator saat dibutuhkan saja."""
    global _pdfg
    if _pdfg is not None:
        return _pdfg
    try:
        _pdfg = _load_module("pdf_generator", "pdf_generator.py")
        return _pdfg
    except ModuleNotFoundError as exc:
        missing_name = getattr(exc, "name", "") or ""
        if missing_name and missing_name != "pdf_generator":
            raise RuntimeError(
                "Library PDF belum siap. Module "
                f"'{missing_name}' belum terpasang. "
                "Install dependency server: pip install -r requirements.txt"
            ) from exc

        msg = str(exc)
        if "tidak ditemukan" in msg or missing_name == "pdf_generator":
            raise RuntimeError(
                "pdf_generator.py tidak ditemukan. Pastikan file ini berada "
                "di folder yang sama dengan app.py."
            ) from exc

        raise RuntimeError(
            "Gagal memuat modul PDF. Periksa file pdf_generator.py dan "
            "dependency reportlab di Pydroid."
        ) from exc
    except ImportError as exc:
        raise RuntimeError(
            "Library PDF belum siap. Install dependency server: "
            "pip install -r requirements.txt"
        ) from exc

app = Flask(__name__)
app.config["PREFERRED_URL_SCHEME"] = "https"

APP_TITLE = "Auto Proposal Manulife"
APP_SHORT_NAME = "Proposal"
APP_THEME_COLOR = "#004d2e"
APP_BACKGROUND_COLOR = "#f5f7fb"
APP_ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <defs>
    <linearGradient id="bg" x1="0" x2="1" y1="0" y2="1">
      <stop offset="0%" stop-color="#006c40"/>
      <stop offset="100%" stop-color="#003b24"/>
    </linearGradient>
  </defs>
  <rect width="512" height="512" rx="120" fill="url(#bg)"/>
  <rect x="74" y="74" width="364" height="364" rx="48" fill="#ffffff" opacity="0.1"/>
  <path d="M160 152h124c56 0 92 30 92 82 0 51-36 82-92 82h-56v74h-68V152zm116 111c21 0 34-11 34-29 0-19-13-29-34-29h-48v58h48z" fill="#ffffff"/>
  <path d="M160 368h192" stroke="#f6c453" stroke-width="24" stroke-linecap="round"/>
</svg>"""
PWA_CACHE_NAME = "auto-proposal-manulife-v1"
APP_HOST = os.environ.get("HOST", "0.0.0.0")
APP_PORT = int(os.environ.get("PORT", "8080"))


@app.after_request
def add_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault(
        "Permissions-Policy",
        "camera=(), microphone=(), geolocation=()",
    )
    if response.mimetype == "text/html":
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; "
            "img-src 'self' data:; "
            "style-src 'self' 'unsafe-inline'; "
            "script-src 'self' 'unsafe-inline'; "
            "connect-src 'self'; "
            "manifest-src 'self'; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "frame-ancestors 'none'; "
            "form-action 'self'"
        )
    return response


# ===========================================================================
# HELPER FUNCTIONS
# ===========================================================================

def format_rp(angka, satuan="ribu"):
    try:
        n = int(angka)
        full = n * 1000 if satuan == "ribu" else n
        if full >= 1_000_000:
            val = full / 1_000_000
            return f"Rp {val:,.2f} Jt".replace(",","X").replace(".",",").replace("X",".")
        return f"Rp {full:,}".replace(",",".")
    except (ValueError, TypeError):
        return str(angka)


def format_rp_juta(angka_juta):
    try:
        n = float(angka_juta)
        return f"Rp {n:,.1f} Jt".replace(",","X").replace(".",",").replace("X",".")
    except (ValueError, TypeError):
        return str(angka_juta)


def format_rp_full(angka):
    try:
        n = int(round(float(angka)))
        return f"Rp {n:,}".replace(",",".")
    except (ValueError, TypeError):
        return str(angka)


def rupiah_value(angka, unit="ribu"):
    if unit == "ribu":
        return int(angka) * 1000
    return int(round(float(angka) * 1_000_000))


def format_pct(angka, signed=False):
    try:
        n = float(angka) * 100
        fmt = f"{n:+.1f}" if signed else f"{n:.1f}"
        return fmt.replace(".", ",") + "%"
    except (ValueError, TypeError):
        return str(angka)


# ---------------------------------------------------------------------------
# Label & badge
# ---------------------------------------------------------------------------
LABEL_MIUHC = {
    "regular": {
        "Sapphire":   "Sapphire",
        "Jade_Indo":  "Jade Indo",
        "Jade":       "Jade Asia",
        "Topaz_Indo": "Topaz Indo",
        "Topaz":      "Topaz Asia",
        "Emerald":    "Emerald",
        "Ruby":       "Ruby",
        "Diamond":    "Diamond",
    },
    "smart": {
        "Jade":    "Jade (Smart)",
        "Topaz":   "Topaz (Smart)",
        "Emerald": "Emerald (Smart)",
        "Ruby":    "Ruby (Smart)",
        "Diamond": "Diamond (Smart)",
    }
}

COVERAGE_TEXT = {
    "Indonesia":        "Indonesia",
    "Asia ex. SJH":     "Asia (excl. SJH)",
    "Worldwide ex. US": "Worldwide (excl. US)",
}

COVERAGE_BADGE = {
    "Indonesia":        "ID Indonesia",
    "Asia ex. SJH":     "Asia (excl. SJH)",
    "Worldwide ex. US": "Worldwide (excl. US)",
}

PLAN_COLOR = {
    "Sapphire":   "#1565c0",
    "Jade_Indo":  "#2e7d32",
    "Jade":       "#388e3c",
    "Topaz_Indo": "#0277bd",
    "Topaz":      "#0288d1",
    "Emerald":    "#00695c",
    "Ruby":       "#c62828",
    "Diamond":    "#4a148c",
}

PLAN_COLOR_SMART = {
    "Jade":    "#388e3c",
    "Topaz":   "#0288d1",
    "Emerald": "#00695c",
    "Ruby":    "#c62828",
    "Diamond": "#4a148c",
}

def gender_label_miuhc(g): return "Pria" if g == "M" else "Wanita"
def gender_label_mccp(g):  return "Pria" if g == "pria" else "Wanita"


# ---------------------------------------------------------------------------
# Payment mode
# ---------------------------------------------------------------------------
PAYMENT_MODES = {
    "annual":     {"label": "Tahunan",   "payments_per_year": 1,  "description": "1x per tahun"},
    "semiannual": {"label": "Semesteran","payments_per_year": 2,  "description": "2x per tahun"},
    "quarterly":  {"label": "Triwulan",  "payments_per_year": 4,  "description": "4x per tahun"},
    "monthly":    {"label": "Bulanan",   "payments_per_year": 12, "description": "12x per tahun"},
}
PAYMENT_MODE_ORDER = ["annual", "semiannual", "quarterly", "monthly"]
PAYMENT_FACTORS    = {"annual": 1.0, "semiannual": 0.525, "quarterly": 0.275, "monthly": 0.095}
PAYMENT_NOTE       = (
    "Simulasi cicilan menggunakan modal faktor terhadap premi tahunan dasar. "
    "Faktor: Tahunan 100% / Semesteran 52,5% / Triwulan 27,5% / Bulanan 9,5%. "
    "Jika quotation resmi tersedia, faktor ini perlu disesuaikan."
)


def build_payment_schedule(angka, unit="ribu"):
    base = rupiah_value(angka, unit)
    rows = []
    for key in PAYMENT_MODE_ORDER:
        meta   = PAYMENT_MODES[key]
        factor = PAYMENT_FACTORS[key]
        per    = base * factor
        total  = per * meta["payments_per_year"]
        delta  = total - base
        pct    = (total / base - 1) if base else 0
        rows.append({
            "key":               key,
            "label":             meta["label"],
            "description":       meta["description"],
            "factor_fmt":        format_pct(factor),
            "per_payment_rp":    int(round(per)),
            "per_payment_fmt":   format_rp_full(per),
            "base_annual_rp":    base,
            "base_annual_fmt":   format_rp_full(base),
            "annual_total_rp":   total,
            "annual_total_fmt":  format_rp_full(total),
            "delta_rp":          int(round(delta)),
            "delta_fmt":         format_rp_full(delta),
            "delta_pct":         pct,
            "delta_pct_fmt":     format_pct(pct, signed=True),
        })
    return rows


def get_payment_option(schedule, mode):
    for row in schedule:
        if row["key"] == (mode if mode in PAYMENT_MODES else "annual"):
            return row
    return schedule[0]


def build_payment_compare_text(schedule):
    parts = []
    for row in schedule:
        if row["key"] == "annual":
            parts.append(f"{row['label']} {row['per_payment_fmt']}")
        else:
            parts.append(f"{row['label']} {row['per_payment_fmt']} ({row['delta_pct_fmt']})")
    return " | ".join(parts)


# ---------------------------------------------------------------------------
# PDF URL builder — menggunakan string biasa, bukan url_for
# FIX: url_for menghasilkan & yang di-escape Jinja2 jadi &amp; → URL rusak
# ---------------------------------------------------------------------------
def _pdf_url(**params):
    """Bangun URL /proposal/pdf atau /proposal/full tanpa Jinja2 escaping."""
    from urllib.parse import urlencode, quote_plus
    base  = params.pop("_base", "/proposal/pdf")
    parts = urlencode({k: str(v) for k, v in params.items()}, quote_via=quote_plus)
    return f"{base}?{parts}"


# ===========================================================================
# HTML TEMPLATES
# ===========================================================================

_BASE_CSS = """
<style>
:root {
  --safe-top: env(safe-area-inset-top, 0px);
  --safe-bottom: env(safe-area-inset-bottom, 0px);
}
* { box-sizing:border-box; margin:0; padding:0; }
body {
  font-family:'Segoe UI',Arial,sans-serif; background:#eef2f0; color:#222;
  min-height:100vh; padding-bottom:var(--safe-bottom);
}
a { color:inherit; text-decoration:none; }

.header {
  background:linear-gradient(135deg,#004d2e 0%,#00824b 100%);
  color:white; padding:calc(16px + var(--safe-top)) 20px 12px; text-align:center;
  box-shadow:0 3px 10px rgba(0,0,0,.2);
}
.header h1 { font-size:1.35em; letter-spacing:.3px; }
.header p  { font-size:.77em; opacity:.82; margin-top:3px; }

.nav-tabs { display:flex; background:#fff; border-bottom:2px solid #00824b; overflow-x:auto; }
.nav-tab  {
  flex:1; min-width:80px; text-align:center; padding:10px 4px;
  font-size:.8em; font-weight:600; color:#555; border-bottom:3px solid transparent;
  white-space:nowrap; transition:background .2s;
}
.nav-tab.active { color:#00824b; border-bottom-color:#00824b; background:#f0faf5; }
.nav-tab:hover  { background:#f5f5f5; }

.container {
  max-width:480px; margin:0 auto;
  padding:14px 14px calc(18px + var(--safe-bottom));
}

.card {
  background:#fff; border-radius:12px; padding:16px; margin-bottom:14px;
  box-shadow:0 2px 8px rgba(0,0,0,.08);
}
.card-title {
  font-size:.88em; font-weight:700; color:#00824b;
  margin-bottom:12px; border-bottom:1px solid #e0ede8; padding-bottom:7px;
}

.form-row { margin-bottom:11px; }
label { display:block; font-size:.79em; font-weight:600; color:#444; margin-bottom:4px; }
.hint { font-size:.73em; color:#777; margin-top:3px; line-height:1.4; }
input[type=text], input[type=number], select {
  width:100%; padding:10px 12px; border:1.5px solid #ddd;
  border-radius:8px; font-size:.93em; background:#fafafa;
  transition:border .2s; -webkit-appearance:none;
}
input:focus, select:focus { outline:none; border-color:#00824b; background:#fff; }

.btn {
  display:block; width:100%; padding:12px; text-align:center;
  font-size:.98em; font-weight:700; border:none; border-radius:8px;
  cursor:pointer; margin-top:6px; letter-spacing:.2px;
}
.btn-green {
  background:linear-gradient(135deg,#00824b,#00a35c); color:white;
  box-shadow:0 3px 8px rgba(0,130,75,.3);
}
.btn-pdf {
  background:linear-gradient(135deg,#004d2e,#00824b); color:white;
  box-shadow:0 3px 8px rgba(0,77,46,.35); margin-top:10px;
}
.btn-red  { background:linear-gradient(135deg,#c62828,#e53935); color:white; }
.btn:active { transform:scale(.98); }

.result-header {
  background:linear-gradient(135deg,#00824b,#00a35c); color:white;
  border-radius:10px 10px 0 0; padding:12px 16px; margin:-16px -16px 0;
}
.result-header .rh-title { font-size:.98em; font-weight:700; }
.result-header .rh-sub   { font-size:.76em; opacity:.88; margin-top:2px; }
.result-body { padding-top:12px; }

.plan-table { width:100%; border-collapse:collapse; }
.plan-table th {
  background:#f0faf5; color:#00824b; font-size:.76em;
  padding:8px 9px; text-align:left; font-weight:700;
}
.plan-table td { padding:8px 9px; font-size:.83em; border-bottom:1px solid #f0f0f0; }
.plan-table tr:last-child td { border-bottom:none; }
.plan-table tr:hover td { background:#f8fdf9; }

.dot { display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:5px; }
.premi-val { font-weight:700; color:#00824b; white-space:nowrap; }
.cell-sub  { display:block; margin-top:3px; color:#757575; font-size:.73em; line-height:1.3; }
.compare-txt { color:#636363; font-size:.7em; line-height:1.35; margin-top:4px; }

.badge-cov {
  display:inline-block; font-size:.68em; padding:2px 7px;
  border-radius:10px; background:#e8f5ef; color:#005f36;
}

.page-sel { display:flex; gap:8px; margin-bottom:12px; }
.page-sel a {
  flex:1; text-align:center; padding:9px; border-radius:8px;
  font-size:.8em; font-weight:600; border:1.5px solid #ddd; color:#555;
}
.page-sel a.active { background:#00824b; border-color:#00824b; color:white; }

.info-strip {
  background:#fff8e1; border-left:3px solid #ffc107;
  padding:8px 11px; font-size:.76em; color:#5d4800;
  border-radius:0 6px 6px 0; margin-top:10px;
}
.note-box {
  background:#f5fbf7; border:1px solid #d9ece2; border-radius:8px;
  padding:9px 11px; margin-top:10px; color:#295d43;
  font-size:.74em; line-height:1.42;
}
.error-box {
  background:#fff0f0; border-left:3px solid #e53935;
  padding:10px 13px; border-radius:0 8px 8px 0;
  color:#c62828; font-size:.83em;
}
.stats-bar {
  background:#f0faf5; border:1px solid #c8e6d5; border-radius:8px;
  padding:8px 11px; font-size:.71em; color:#3a7d5a;
  display:flex; justify-content:space-between; flex-wrap:wrap; gap:4px;
}
.sec-lbl {
  font-size:.7em; font-weight:700; text-transform:uppercase;
  letter-spacing:1px; color:#888; margin:14px 0 7px;
}
.sep { border:none; border-top:1px solid #eee; margin:12px 0; }
</style>
"""

TEMPLATE_MAIN = """
<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Auto Proposal Manulife</title>
<meta name="theme-color" content="#004d2e">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="apple-mobile-web-app-title" content="Proposal Manulife">
<meta name="format-detection" content="telephone=no">
<link rel="manifest" href="/manifest.json">
<link rel="icon" type="image/svg+xml" href="/app-icon.svg">
<link rel="apple-touch-icon" href="/app-icon.svg">
""" + _BASE_CSS + """
<script>
if ('serviceWorker' in navigator) {
  window.addEventListener('load', function () {
    navigator.serviceWorker.register('/sw.js').catch(function () {});
  });
}
</script>
</head>
<body>
<div class="header">
  <h1>&#128203; Auto Proposal Manulife</h1>
  <p>Hitung premi otomatis &mdash; MiUHC &amp; MCCP</p>
</div>
<div class="nav-tabs">
  <a href="/" class="nav-tab {% if hal=='miuhc' %}active{% endif %}">&#127973; MiUHC</a>
  <a href="/mccp" class="nav-tab {% if hal=='mccp' %}active{% endif %}">&#128138; MCCP</a>
  <a href="/info" class="nav-tab {% if hal=='info' %}active{% endif %}">&#8505;&#65039; Info</a>
</div>
<div class="container">{{ konten | safe }}</div>
</body>
</html>
"""

# ── MiUHC template ──────────────────────────────────────────────────────────
TMPL_MIUHC = """
<div class="card">
  <div class="card-title">&#127973; MiUltimate HealthCare (MiUHC)</div>
  <div class="page-sel">
    <a href="/?plan_type=regular" class="{% if plan_type=='regular' %}active{% endif %}">
      Reguler (8 Plan)</a>
    <a href="/?plan_type=smart" class="{% if plan_type=='smart' %}active{% endif %}">
      Smart Plan (5 Plan)</a>
  </div>
  <form method="POST" action="/">
    <input type="hidden" name="plan_type" value="{{ plan_type }}">
    <div class="form-row">
      <label>&#128221; Nama Nasabah <span style="font-weight:400;color:#999">(opsional)</span></label>
      <input type="text" name="nama_nasabah" value="{{ nama_nasabah }}"
             placeholder="Contoh: Budi Santoso" maxlength="80">
    </div>
    <div class="form-row">
      <label>&#129309; Nama Agen <span style="font-weight:400;color:#999">(opsional)</span></label>
      <input type="text" name="nama_agen" value="{{ nama_agen }}"
             placeholder="Contoh: Andi Wijaya" maxlength="80">
    </div>
    <div class="form-row">
      <label>&#128100; Umur Tertanggung (0 &ndash; 70 Tahun)</label>
      <input type="number" name="umur" value="{{ umur }}" min="0" max="70"
             placeholder="Contoh: 35" required>
    </div>
    <div class="form-row">
      <label>Jenis Kelamin</label>
      <select name="gender">
        <option value="M" {% if gender=='M' %}selected{% endif %}>Pria (M)</option>
        <option value="F" {% if gender=='F' %}selected{% endif %}>Wanita (F)</option>
      </select>
    </div>
    <div class="form-row">
      <label>&#128179; Mode Pembayaran</label>
      <select name="payment_mode">
        {% for k, v in payment_modes.items() %}
        <option value="{{ k }}" {% if payment_mode==k %}selected{% endif %}>
          {{ v.label }} &mdash; {{ v.description }}</option>
        {% endfor %}
      </select>
      <div class="hint">Bot menghitung cicilan dengan modal faktor terhadap premi tahunan dasar.</div>
    </div>
    <button type="submit" class="btn btn-green">&#128269; Hitung Premi</button>
  </form>
</div>

{% if error %}<div class="card"><div class="error-box">&#9888;&#65039; {{ error }}</div></div>{% endif %}

{% if hasil %}
<div class="card">
  <div class="result-header">
    <div class="rh-title">Premi &mdash; {{ 'Reguler' if plan_type=='regular' else 'Smart Plan' }}</div>
    <div class="rh-sub">Umur {{ umur }} Thn &bull; {{ gender_label }} &bull; {{ pm_label }}</div>
  </div>
  <div class="result-body">
    <table class="plan-table">
      <thead><tr>
        <th>Plan</th><th>Coverage / Kamar</th><th>Pembayaran</th>
      </tr></thead>
      <tbody>
      {% for r in hasil %}
      <tr>
        <td>
          <span class="dot" style="background:{{ r.color }}"></span>
          <b>{{ r.label }}</b>
          <span class="cell-sub">Tahunan dasar {{ r.base_fmt }}</span>
        </td>
        <td>
          <span class="badge-cov">{{ r.coverage }}</span>
          <span class="cell-sub">{{ r.kamar }}</span>
        </td>
        <td class="premi-val">
          {{ r.pay_val_fmt }}
          <span class="cell-sub">{{ r.pm_label }} &bull; Total {{ r.pay_total_fmt }}</span>
          <div class="compare-txt">{{ r.compare }}</div>
          <a href="{{ r.pdf_url | safe }}"
             style="display:inline-block;margin-top:6px;padding:5px 10px;
                    border-radius:999px;background:#e8f5ef;color:#005f36;
                    font-size:.71em;font-weight:700;">
            &#128196; PDF Ringkas
          </a>
        </td>
      </tr>
      {% endfor %}
      </tbody>
    </table>
    <div class="info-strip">
      &#128161; Nilai di atas adalah estimasi <b>{{ pm_label|lower }}</b>.
      Angka pembanding menunjukkan selisih total setahun vs mode tahunan.
    </div>
    {% if pdf_full_url %}
    <a href="{{ pdf_full_url | safe }}" class="btn btn-pdf">
      &#128196; Download PDF Proposal Lengkap (Semua Plan)
    </a>
    <p style="font-size:.71em;color:#777;text-align:center;margin-top:5px;">
      Berisi perbandingan seluruh plan + simulasi semua mode bayar
    </p>
    {% endif %}
    <div class="note-box">{{ payment_note }}</div>
  </div>
</div>
{% endif %}
"""

# ── MCCP template ────────────────────────────────────────────────────────────
TMPL_MCCP = """
<div class="card">
  <div class="card-title">&#128138; Manulife Critical Care Protection (MCCP)</div>
  <form method="POST" action="/mccp">
    <div class="form-row">
      <label>&#128221; Nama Nasabah <span style="font-weight:400;color:#999">(opsional)</span></label>
      <input type="text" name="nama_nasabah" value="{{ nama_nasabah }}"
             placeholder="Contoh: Sari Dewi" maxlength="80">
    </div>
    <div class="form-row">
      <label>&#129309; Nama Agen <span style="font-weight:400;color:#999">(opsional)</span></label>
      <input type="text" name="nama_agen" value="{{ nama_agen }}"
             placeholder="Contoh: Andi Wijaya" maxlength="80">
    </div>
    <div class="form-row">
      <label>&#128100; Umur Tertanggung (0 &ndash; 70 Tahun)</label>
      <input type="number" name="umur" value="{{ umur }}"
             min="0" max="70" placeholder="Contoh: 40" required>
    </div>
    <div class="form-row">
      <label>Jenis Kelamin</label>
      <select name="gender">
        <option value="pria"   {% if gender=='pria'   %}selected{% endif %}>Pria</option>
        <option value="wanita" {% if gender=='wanita' %}selected{% endif %}>Wanita</option>
      </select>
    </div>
    <div class="form-row">
      <label>&#128203; Plan</label>
      <select name="plan">
        <option value="Plan 1" {% if plan=='Plan 1' %}selected{% endif %}>Plan 1</option>
        <option value="Plan 2" {% if plan=='Plan 2' %}selected{% endif %}>Plan 2</option>
      </select>
    </div>
    <div class="form-row">
      <label>&#128197; Masa Pembayaran Premi</label>
      <select name="masa_bayar">
        <option value="10" {% if masa_bayar=='10' %}selected{% endif %}>10 Tahun</option>
        <option value="15" {% if masa_bayar=='15' %}selected{% endif %}>15 Tahun</option>
        <option value="20" {% if masa_bayar=='20' %}selected{% endif %}>20 Tahun</option>
        <option value="RP" {% if masa_bayar=='RP'  %}selected{% endif %}>Regular Pay (RP)</option>
      </select>
    </div>
    <div class="form-row">
      <label>&#128179; Mode Pembayaran</label>
      <select name="payment_mode">
        {% for k, v in payment_modes.items() %}
        <option value="{{ k }}" {% if payment_mode==k %}selected{% endif %}>
          {{ v.label }} &mdash; {{ v.description }}</option>
        {% endfor %}
      </select>
      <div class="hint">Bot menghitung cicilan dengan modal faktor terhadap premi tahunan dasar.</div>
    </div>
    <button type="submit" class="btn btn-green">&#128269; Hitung Premi MCCP</button>
  </form>
</div>

{% if error %}<div class="card"><div class="error-box">&#9888;&#65039; {{ error }}</div></div>{% endif %}

{% if hasil %}
<div class="card">
  <div class="result-header">
    <div class="rh-title">{{ plan }} &mdash; Masa Bayar {{ masa_bayar }} Thn</div>
    <div class="rh-sub">Umur {{ umur }} &bull; {{ gender_label }} &bull; {{ pm_label }}</div>
  </div>
  <div class="result-body">
    <table class="plan-table">
      <thead><tr>
        <th>Uang Pertanggungan</th><th>Pembayaran</th>
      </tr></thead>
      <tbody>
      {% for r in hasil %}
      <tr>
        <td>
          <b>Rp {{ r.up }}</b>
          <span class="cell-sub">Tahunan dasar {{ r.base_fmt }}</span>
        </td>
        <td class="premi-val">
          {{ r.pay_val_fmt }}
          <span class="cell-sub">{{ r.pm_label }} &bull; Total {{ r.pay_total_fmt }}</span>
          <div class="compare-txt">{{ r.compare }}</div>
          <a href="{{ r.pdf_url | safe }}"
             style="display:inline-block;margin-top:6px;padding:5px 10px;
                    border-radius:999px;background:#e8f5ef;color:#005f36;
                    font-size:.71em;font-weight:700;">
            &#128196; PDF Ringkas
          </a>
        </td>
      </tr>
      {% endfor %}
      </tbody>
    </table>
    <div class="info-strip">
      &#128161; Minimum premi MCCP <b>Rp 5.000.000 / tahun</b>.
    </div>
    {% if pdf_full_url %}
    <a href="{{ pdf_full_url | safe }}" class="btn btn-pdf">
      &#128196; Download PDF Proposal Lengkap (Semua UP)
    </a>
    <p style="font-size:.71em;color:#777;text-align:center;margin-top:5px;">
      Berisi tabel seluruh uang pertanggungan + simulasi semua mode bayar
    </p>
    {% endif %}
    <div class="note-box">{{ payment_note }}</div>
  </div>
</div>
{% endif %}
"""

# ── Info template ─────────────────────────────────────────────────────────────
TMPL_INFO = """
<div class="card">
  <div class="card-title">&#8505;&#65039; Info Produk &amp; Status Sistem</div>
  <div class="sec-lbl">Status Memory</div>
  <div class="stats-bar">
    <span>&#128230; Dimuat: {{ stats.files_loaded | join(', ') or '-' }}</span>
    <span>&#128451; Cache: {{ stats.cache_entries }}</span>
    <span>&#128290; Query: {{ stats.query_count }}</span>
    <span>&#129529; Clean dlm: {{ stats.next_clean_in }} query</span>
  </div>
  <div class="sec-lbl" style="margin-top:12px;">Aksi</div>
  <form method="POST" action="/clean">
    <button type="submit" class="btn btn-red">&#129529; Bersihkan Cache Sekarang</button>
  </form>
  <div class="sec-lbl" style="margin-top:14px;">Produk</div>
  <table class="plan-table">
    <tr><th>Produk</th><th>Keterangan</th></tr>
    <tr><td><b>MiUHC Reguler</b></td><td>8 Plan, Umur 0&ndash;70, Coverage hingga Worldwide</td></tr>
    <tr><td><b>MiUHC Smart</b></td><td>5 Plan, Umur 0&ndash;70, Coverage Global</td></tr>
    <tr><td><b>MCCP</b></td><td>2 Plan, Masa Bayar 10/15/20/RP</td></tr>
  </table>
  <div class="info-strip" style="margin-top:12px;">
    Auto-clean setiap <b>{{ auto_clean_every }}</b> query.
    Cache maks <b>{{ cache_max }}</b> entries (LRU).
  </div>
</div>
"""

# ── PDF error template ──────────────────────────────────────────────────────
def _pdf_error_page(title, msg, detail=""):
    return f"""
<div class="card">
  <div class="card-title">&#128196; Error Export PDF</div>
  <div class="error-box">
    <b>{title}</b><br>{msg}
    {"<br><br><code style='font-size:.75em;word-break:break-all'>" + detail + "</code>" if detail else ""}
  </div>
  <div class="note-box">
    Pastikan <b>reportlab</b> sudah terpasang:<br>
    <code>pip install reportlab</code><br><br>
    Dan <b>pdf_generator.py</b> berada di folder yang sama dengan <b>app.py</b>.
  </div>
</div>
"""


# ===========================================================================
# ROUTE HELPERS
# ===========================================================================

def rpage(hal, konten):
    return render_template_string(TEMPLATE_MAIN, hal=hal, konten=konten)


def _miuhc_konten(plan_type, umur, gender, payment_mode,
                  hasil, error, nama_nasabah, nama_agen, pdf_full_url):
    return render_template_string(
        TMPL_MIUHC,
        plan_type=plan_type, umur=umur, gender=gender,
        payment_mode=payment_mode, payment_modes=PAYMENT_MODES,
        pm_label=PAYMENT_MODES[payment_mode]["label"],
        payment_note=PAYMENT_NOTE,
        gender_label=gender_label_miuhc(gender),
        hasil=hasil, error=error,
        nama_nasabah=nama_nasabah, nama_agen=nama_agen,
        pdf_full_url=pdf_full_url,
    )


def _mccp_konten(umur, gender, plan, masa_bayar, payment_mode,
                 hasil, error, nama_nasabah, nama_agen, pdf_full_url):
    return render_template_string(
        TMPL_MCCP,
        umur=umur, gender=gender, plan=plan, masa_bayar=masa_bayar,
        payment_mode=payment_mode, payment_modes=PAYMENT_MODES,
        pm_label=PAYMENT_MODES[payment_mode]["label"],
        payment_note=PAYMENT_NOTE,
        gender_label=gender_label_mccp(gender),
        hasil=hasil, error=error,
        nama_nasabah=nama_nasabah, nama_agen=nama_agen,
        pdf_full_url=pdf_full_url,
    )


# ===========================================================================
# ROUTES
# ===========================================================================

# ── MiUHC ───────────────────────────────────────────────────────────────────
@app.route("/", methods=["GET", "POST"])
def halaman_miuhc():
    plan_type    = request.args.get("plan_type", "regular")
    payment_mode = request.args.get("payment_mode", "annual")
    umur_val     = ""
    gender_val   = "M"
    nama_nasabah = ""
    nama_agen    = ""
    hasil_data   = None
    error_msg    = None

    if payment_mode not in PAYMENT_MODES:
        payment_mode = "annual"

    if request.method == "POST":
        plan_type    = request.form.get("plan_type", "regular")
        gender_val   = request.form.get("gender", "M")
        payment_mode = request.form.get("payment_mode", "annual")
        nama_nasabah = request.form.get("nama_nasabah", "").strip()[:80]
        nama_agen    = request.form.get("nama_agen", "").strip()[:80]

        if payment_mode not in PAYMENT_MODES:
            payment_mode = "annual"

        try:
            umur_val = int(request.form.get("umur", ""))
            if not (0 <= umur_val <= 70):
                raise ValueError
        except (ValueError, TypeError):
            error_msg = "Umur harus angka antara 0 sampai 70 tahun."
            return rpage("miuhc", _miuhc_konten(
                plan_type, umur_val, gender_val, payment_mode,
                None, error_msg, nama_nasabah, nama_agen, None))

        rates     = dm.get_premi_miuhc(plan_type, umur_val, gender_val)
        plan_info = dm.get_plan_info_miuhc().get(plan_type, {})

        if not rates:
            error_msg = f"Data premi untuk umur {umur_val} tahun tidak tersedia."
        else:
            hasil_data = []
            plan_colors = PLAN_COLOR if plan_type == "regular" else PLAN_COLOR_SMART
            for plan_name, nilai in sorted(rates.items(), key=lambda x: x[1]):
                info     = plan_info.get(plan_name, {})
                label    = LABEL_MIUHC[plan_type].get(plan_name, plan_name)
                cov_raw  = info.get("coverage_area", "-")
                coverage = COVERAGE_BADGE.get(cov_raw, cov_raw)
                rl       = info.get("room_limit", "-")
                kamar    = (f"{info.get('room_type','-')} / "
                            f"{format_rp_full(int(rl)*1000) if str(rl).isdigit() else rl}")
                sch      = build_payment_schedule(nilai, "ribu")
                opt      = get_payment_option(sch, payment_mode)

                # PDF Ringkas URL — pakai string biasa bukan url_for
                pdf_url  = _pdf_url(
                    product=   "miuhc",
                    plan_type= plan_type,
                    plan_name= plan_name,
                    umur=      umur_val,
                    gender=    gender_val,
                    payment_mode=payment_mode,
                    nama_nasabah=nama_nasabah,
                    nama_agen=   nama_agen,
                )
                hasil_data.append({
                    "label":        label,
                    "color":        plan_colors.get(plan_name, "#00824b"),
                    "coverage":     coverage,
                    "kamar":        kamar,
                    "base_fmt":     opt["base_annual_fmt"],
                    "pay_val_fmt":  opt["per_payment_fmt"],
                    "pay_total_fmt":opt["annual_total_fmt"],
                    "pm_label":     opt["label"],
                    "compare":      build_payment_compare_text(sch),
                    "pdf_url":      pdf_url,
                })

    # PDF Lengkap URL
    pdf_full_url = None
    if hasil_data:
        pdf_full_url = _pdf_url(
            _base=       "/proposal/full",
            product=     "miuhc",
            plan_type=   plan_type,
            umur=        umur_val,
            gender=      gender_val,
            payment_mode=payment_mode,
            nama_nasabah=nama_nasabah,
            nama_agen=   nama_agen,
        )

    return rpage("miuhc", _miuhc_konten(
        plan_type, umur_val, gender_val, payment_mode,
        hasil_data, error_msg, nama_nasabah, nama_agen, pdf_full_url))


# ── MCCP ────────────────────────────────────────────────────────────────────
@app.route("/mccp", methods=["GET", "POST"])
def halaman_mccp():
    payment_mode = request.args.get("payment_mode", "annual")
    umur_val     = ""
    gender_val   = "pria"
    plan_val     = "Plan 1"
    masa_val     = "10"
    nama_nasabah = ""
    nama_agen    = ""
    hasil_data   = None
    error_msg    = None

    if payment_mode not in PAYMENT_MODES:
        payment_mode = "annual"

    if request.method == "POST":
        gender_val   = request.form.get("gender", "pria")
        plan_val     = request.form.get("plan", "Plan 1")
        masa_val     = request.form.get("masa_bayar", "10")
        payment_mode = request.form.get("payment_mode", "annual")
        nama_nasabah = request.form.get("nama_nasabah", "").strip()[:80]
        nama_agen    = request.form.get("nama_agen", "").strip()[:80]

        if payment_mode not in PAYMENT_MODES:
            payment_mode = "annual"

        try:
            umur_val = int(request.form.get("umur", ""))
            if not (0 <= umur_val <= 70):
                raise ValueError
        except (ValueError, TypeError):
            error_msg = "Umur harus angka antara 0 sampai 70 tahun."
            return rpage("mccp", _mccp_konten(
                umur_val, gender_val, plan_val, masa_val, payment_mode,
                None, error_msg, nama_nasabah, nama_agen, None))

        rates = dm.get_premi_mccp(umur_val, gender_val, plan_val, masa_val)
        if not rates:
            error_msg = (f"Data MCCP untuk umur {umur_val}, {gender_val}, "
                         f"{plan_val}, masa {masa_val} tidak tersedia.")
        else:
            hasil_data = []
            for up, premi in sorted(rates.items(), key=lambda x: float(x[1])):
                sch = build_payment_schedule(premi, "juta")
                opt = get_payment_option(sch, payment_mode)
                pdf_url = _pdf_url(
                    product=     "mccp",
                    umur=        umur_val,
                    gender=      gender_val,
                    plan=        plan_val,
                    masa_bayar=  masa_val,
                    up=          up,
                    payment_mode=payment_mode,
                    nama_nasabah=nama_nasabah,
                    nama_agen=   nama_agen,
                )
                hasil_data.append({
                    "up":           up,
                    "base_fmt":     opt["base_annual_fmt"],
                    "pay_val_fmt":  opt["per_payment_fmt"],
                    "pay_total_fmt":opt["annual_total_fmt"],
                    "pm_label":     opt["label"],
                    "compare":      build_payment_compare_text(sch),
                    "pdf_url":      pdf_url,
                })

    pdf_full_url = None
    if hasil_data:
        pdf_full_url = _pdf_url(
            _base=       "/proposal/full",
            product=     "mccp",
            umur=        umur_val,
            gender=      gender_val,
            plan=        plan_val,
            masa_bayar=  masa_val,
            payment_mode=payment_mode,
            nama_nasabah=nama_nasabah,
            nama_agen=   nama_agen,
        )

    return rpage("mccp", _mccp_konten(
        umur_val, gender_val, plan_val, masa_val, payment_mode,
        hasil_data, error_msg, nama_nasabah, nama_agen, pdf_full_url))


# ── PDF Ringkas ──────────────────────────────────────────────────────────────
@app.route("/proposal/pdf")
def proposal_pdf():
    """Satu plan atau satu UP — PDF ringkas."""
    def _err(msg, detail=""):
        page_id = "mccp" if request.args.get("product") == "mccp" else "miuhc"
        return rpage(page_id, _pdf_error_page("Gagal Membuat PDF Ringkas", msg, detail)), 500

    payment_mode = request.args.get("payment_mode", "annual")
    if payment_mode not in PAYMENT_MODES:
        payment_mode = "annual"
    product      = request.args.get("product", "").lower()
    nama_nasabah = request.args.get("nama_nasabah", "")
    nama_agen    = request.args.get("nama_agen", "")

    try:
        if product == "miuhc":
            pdfg = _get_pdf_generator()
            plan_type = request.args.get("plan_type", "regular")
            plan_name = request.args.get("plan_name", "")
            gender    = request.args.get("gender", "M")
            umur      = int(request.args.get("umur", "0"))

            rates     = dm.get_premi_miuhc(plan_type, umur, gender)
            if plan_name not in rates:
                return _err(f"Plan '{plan_name}' tidak ditemukan.")

            info      = dm.get_plan_info_miuhc().get(plan_type, {}).get(plan_name, {})
            label     = LABEL_MIUHC.get(plan_type, {}).get(plan_name, plan_name)
            cov_raw   = info.get("coverage_area", "-")
            room_type = info.get("room_type", "-")
            room_limit= info.get("room_limit", "-")
            rl_fmt    = format_rp_full(int(room_limit)*1000) if str(room_limit).isdigit() else str(room_limit)
            sch       = build_payment_schedule(rates[plan_name], "ribu")
            opt       = get_payment_option(sch, payment_mode)

            # Satu plan — tampilkan tabel mode bayar lengkap
            plan_rows = [{
                "label":         label,
                "coverage":      COVERAGE_TEXT.get(cov_raw, cov_raw),
                "room_type":     room_type,
                "room_limit_fmt":rl_fmt,
                "base_annual_fmt": opt["base_annual_fmt"],
                "payment_value_fmt": opt["per_payment_fmt"],
                "payment_total_fmt": opt["annual_total_fmt"],
            }]
            pdf_bytes = pdfg.build_miuhc_proposal(
                nama_nasabah=       nama_nasabah,
                nama_agen=          nama_agen,
                plan_type=          plan_type,
                umur=               umur,
                gender_label=       gender_label_miuhc(gender),
                payment_mode_label= PAYMENT_MODES[payment_mode]["label"],
                plan_rows=          plan_rows,
                payment_schedule=   sch,
                plan_label_selected=label,
            )
            filename = f"proposal-miuhc-{plan_name}-{umur}.pdf".lower()

        elif product == "mccp":
            pdfg = _get_pdf_generator()
            gender     = request.args.get("gender", "pria")
            plan       = request.args.get("plan", "Plan 1")
            masa_bayar = request.args.get("masa_bayar", "10")
            up         = request.args.get("up", "")
            umur       = int(request.args.get("umur", "0"))

            rates = dm.get_premi_mccp(umur, gender, plan, masa_bayar)
            if up not in rates:
                return _err(f"UP '{up}' tidak ditemukan.")

            sch   = build_payment_schedule(rates[up], "juta")
            opt   = get_payment_option(sch, payment_mode)
            info  = dm.get_info_mccp()
            pd_desc = str(info.get("plan_desc", {}).get(plan, ""))
            keung   = info.get("keunggulan", [])

            rate_rows = [{
                "up":             up,
                "base_annual_fmt":opt["base_annual_fmt"],
                "payment_value_fmt":opt["per_payment_fmt"],
                "payment_total_fmt":opt["annual_total_fmt"],
                "schedule":       sch,
            }]
            pdf_bytes = pdfg.build_mccp_proposal(
                nama_nasabah=       nama_nasabah,
                nama_agen=          nama_agen,
                plan=               plan,
                masa_bayar=         masa_bayar,
                umur=               umur,
                gender_label=       gender_label_mccp(gender),
                payment_mode_label= PAYMENT_MODES[payment_mode]["label"],
                rate_rows=          rate_rows,
                plan_desc=          pd_desc,
                keunggulan=         keung,
            )
            filename = f"proposal-mccp-{plan}-{umur}-up{up}.pdf".lower().replace(" ", "-")

        else:
            return _err("Jenis produk tidak dikenal.")

    except Exception as exc:
        import traceback
        return _err(str(exc), traceback.format_exc()[-600:])

    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{filename}"',
            "Content-Length":       str(len(pdf_bytes)),
            "Cache-Control":        "no-store",
        },
    )


# ── PDF Lengkap (Semua Plan / Semua UP) ──────────────────────────────────────
@app.route("/proposal/full")
def proposal_pdf_full():
    """Semua plan atau semua UP — satu PDF lengkap."""
    def _err(msg, detail=""):
        page_id = "mccp" if request.args.get("product") == "mccp" else "miuhc"
        return rpage(page_id, _pdf_error_page("Gagal Membuat PDF Lengkap", msg, detail)), 500

    payment_mode = request.args.get("payment_mode", "annual")
    if payment_mode not in PAYMENT_MODES:
        payment_mode = "annual"
    product      = request.args.get("product", "").lower()
    nama_nasabah = request.args.get("nama_nasabah", "")
    nama_agen    = request.args.get("nama_agen", "")

    try:
        if product == "miuhc":
            pdfg = _get_pdf_generator()
            plan_type = request.args.get("plan_type", "regular")
            gender    = request.args.get("gender", "M")
            umur      = int(request.args.get("umur", "0"))

            rates     = dm.get_premi_miuhc(plan_type, umur, gender)
            plan_info = dm.get_plan_info_miuhc().get(plan_type, {})
            plan_colors = PLAN_COLOR if plan_type == "regular" else PLAN_COLOR_SMART

            plan_rows = []
            first_sch = None
            first_label = ""
            for plan_name, nilai in sorted(rates.items(), key=lambda x: x[1]):
                info    = plan_info.get(plan_name, {})
                label   = LABEL_MIUHC[plan_type].get(plan_name, plan_name)
                cov_raw = info.get("coverage_area", "-")
                rl      = info.get("room_limit", "-")
                rl_fmt  = format_rp_full(int(rl)*1000) if str(rl).isdigit() else str(rl)
                sch     = build_payment_schedule(nilai, "ribu")
                opt     = get_payment_option(sch, payment_mode)
                if first_sch is None:
                    first_sch   = sch
                    first_label = label
                plan_rows.append({
                    "label":          label,
                    "coverage":       COVERAGE_TEXT.get(cov_raw, cov_raw),
                    "room_type":      info.get("room_type", "-"),
                    "room_limit_fmt": rl_fmt,
                    "base_annual_fmt":opt["base_annual_fmt"],
                    "payment_value_fmt": opt["per_payment_fmt"],
                    "payment_total_fmt": opt["annual_total_fmt"],
                })

            pdf_bytes = pdfg.build_miuhc_proposal(
                nama_nasabah=       nama_nasabah,
                nama_agen=          nama_agen,
                plan_type=          plan_type,
                umur=               umur,
                gender_label=       gender_label_miuhc(gender),
                payment_mode_label= PAYMENT_MODES[payment_mode]["label"],
                plan_rows=          plan_rows,
                payment_schedule=   first_sch,
                plan_label_selected=first_label,
            )
            filename = f"proposal-miuhc-{plan_type}-{umur}-full.pdf"

        elif product == "mccp":
            pdfg = _get_pdf_generator()
            gender     = request.args.get("gender", "pria")
            plan       = request.args.get("plan", "Plan 1")
            masa_bayar = request.args.get("masa_bayar", "10")
            umur       = int(request.args.get("umur", "0"))

            rates = dm.get_premi_mccp(umur, gender, plan, masa_bayar)
            info  = dm.get_info_mccp()
            pd_desc = str(info.get("plan_desc", {}).get(plan, ""))
            keung   = info.get("keunggulan", [])

            rate_rows = []
            for up, premi in sorted(rates.items(), key=lambda x: float(x[1])):
                sch = build_payment_schedule(premi, "juta")
                opt = get_payment_option(sch, payment_mode)
                rate_rows.append({
                    "up":             up,
                    "base_annual_fmt":opt["base_annual_fmt"],
                    "payment_value_fmt":opt["per_payment_fmt"],
                    "payment_total_fmt":opt["annual_total_fmt"],
                    "schedule":       sch,
                })

            pdf_bytes = pdfg.build_mccp_proposal(
                nama_nasabah=       nama_nasabah,
                nama_agen=          nama_agen,
                plan=               plan,
                masa_bayar=         masa_bayar,
                umur=               umur,
                gender_label=       gender_label_mccp(gender),
                payment_mode_label= PAYMENT_MODES[payment_mode]["label"],
                rate_rows=          rate_rows,
                plan_desc=          pd_desc,
                keunggulan=         keung,
            )
            filename = f"proposal-mccp-{plan}-{umur}-full.pdf".lower().replace(" ", "-")

        else:
            return _err("Jenis produk tidak dikenal.")

    except Exception as exc:
        import traceback
        return _err(str(exc), traceback.format_exc()[-600:])

    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{filename}"',
            "Content-Length":       str(len(pdf_bytes)),
            "Cache-Control":        "no-store",
        },
    )


# ── Info ─────────────────────────────────────────────────────────────────────
@app.route("/manifest.json")
def manifest():
    data = {
        "name": APP_TITLE,
        "short_name": APP_SHORT_NAME,
        "description": "Auto proposal premi Manulife untuk MiUHC dan MCCP.",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "orientation": "portrait",
        "background_color": APP_BACKGROUND_COLOR,
        "theme_color": APP_THEME_COLOR,
        "lang": "id-ID",
        "icons": [
            {
                "src": "/app-icon.svg",
                "sizes": "any",
                "type": "image/svg+xml",
                "purpose": "any maskable",
            }
        ],
        "shortcuts": [
            {"name": "MiUHC", "short_name": "MiUHC", "url": "/?plan_type=regular"},
            {"name": "MCCP", "short_name": "MCCP", "url": "/mccp"},
        ],
    }
    return Response(
        json.dumps(data, ensure_ascii=False, indent=2),
        mimetype="application/manifest+json",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@app.route("/sw.js")
def service_worker():
    script = f"""
const CACHE_NAME = "{PWA_CACHE_NAME}";
const APP_SHELL = ["/", "/mccp", "/info", "/manifest.json", "/app-icon.svg"];

self.addEventListener("install", (event) => {{
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(APP_SHELL))
      .then(() => self.skipWaiting())
  );
}});

self.addEventListener("activate", (event) => {{
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key))
      ))
      .then(() => self.clients.claim())
  );
}});

self.addEventListener("fetch", (event) => {{
  const req = event.request;
  const url = new URL(req.url);

  if (req.method !== "GET" || url.origin !== self.location.origin) {{
    return;
  }}

  if (url.pathname.startsWith("/proposal/") || url.pathname === "/clean") {{
    return;
  }}

  if (req.mode === "navigate") {{
    event.respondWith(
      fetch(req)
        .then((response) => {{
          const copy = response.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
          return response;
        }})
        .catch(() => caches.match(req).then((hit) => hit || caches.match("/")))
    );
    return;
  }}

  event.respondWith(
    caches.match(req).then((cached) => {{
      if (cached) return cached;
      return fetch(req).then((response) => {{
        if (response && response.status === 200) {{
          const copy = response.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
        }}
        return response;
      }});
    }})
  );
}});
""".strip()
    return Response(
        script,
        mimetype="application/javascript",
        headers={"Cache-Control": "no-cache"},
    )


@app.route("/app-icon.svg")
def app_icon():
    return Response(
        APP_ICON_SVG,
        mimetype="image/svg+xml",
        headers={"Cache-Control": "public, max-age=604800"},
    )


@app.route("/health")
def health():
    return Response("ok", mimetype="text/plain")


@app.route("/info")
def halaman_info():
    konten = render_template_string(
        TMPL_INFO,
        stats=dm.stats(),
        auto_clean_every=AUTO_CLEAN_EVERY,
        cache_max=CACHE_MAX_SIZE,
    )
    return rpage("info", konten)


# ── Clean ─────────────────────────────────────────────────────────────────────
@app.route("/clean", methods=["POST"])
def manual_clean():
    dm.manual_clean()
    return redirect("/info")


# ===========================================================================
# MAIN
# ===========================================================================
if __name__ == "__main__":
    print("=" * 52)
    print("  Auto Proposal Manulife  v3.0 — Pydroid 3")
    print(f"  Buka browser: http://127.0.0.1:{APP_PORT}")
    print("=" * 52)
    app.run(host=APP_HOST, port=APP_PORT, debug=False)
