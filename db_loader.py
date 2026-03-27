# =============================================================================
# db_loader.py — Data Engine untuk Auto Proposal Manulife
# Fitur: Lazy Loading, LRU Cache, Auto Memory Clean
# Kompatibel: Pydroid 3 (Android), Python 3.6+
# =============================================================================

import json
import gc
import os
from collections import OrderedDict


# ---------------------------------------------------------------------------
# KONFIGURASI
# ---------------------------------------------------------------------------

# Folder tempat file JSON berada (relative ke lokasi app.py)
# BASE_DIR: Pydroid menjalankan via exec() — __file__ tidak tersedia
# Gunakan beberapa fallback untuk menemukan folder yang benar
def _find_base_dir():
    import traceback as _tb
    candidates = [os.getcwd()]
    if "__file__" in globals():
        candidates.append(os.path.dirname(os.path.abspath(__file__)))
    import sys as _sys
    if _sys.argv and _sys.argv[0]:
        d = os.path.dirname(os.path.abspath(_sys.argv[0]))
        candidates.append(d)
        candidates.append(os.path.dirname(d))
    for frame in _tb.extract_stack():
        fn = frame.filename
        if fn and fn != "<string>" and fn.endswith(".py"):
            candidates.append(os.path.dirname(os.path.abspath(fn)))
    for d in candidates:
        if d and os.path.exists(os.path.join(d, "miuhc_2024.json")):
            return d
    return candidates[0]  # fallback ke cwd

BASE_DIR = _find_base_dir()

JSON_FILES = {
    "miuhc":    os.path.join(BASE_DIR, "miuhc_2024.json"),
    "mccp":     os.path.join(BASE_DIR, "MCCP_Manulife.json"),
}

# Auto-clean akan dipanggil setiap N query masuk
AUTO_CLEAN_EVERY = 30

# Maksimum hasil cache disimpan (LRU)
CACHE_MAX_SIZE = 100


# ---------------------------------------------------------------------------
# SIMPLE LRU CACHE (tanpa dependency eksternal, jalan di Pydroid 3)
# ---------------------------------------------------------------------------

class LRUCache:
    """Cache sederhana dengan batas ukuran — otomatis hapus entry terlama."""

    def __init__(self, max_size: int = CACHE_MAX_SIZE):
        self._store = OrderedDict()
        self._max = max_size

    def get(self, key):
        if key not in self._store:
            return None
        self._store.move_to_end(key)       # mark as recently used
        return self._store[key]

    def set(self, key, value):
        if key in self._store:
            self._store.move_to_end(key)
        self._store[key] = value
        if len(self._store) > self._max:
            self._store.popitem(last=False)  # hapus yang paling lama

    def clear(self):
        self._store.clear()

    def __len__(self):
        return len(self._store)


# ---------------------------------------------------------------------------
# DATA MANAGER — Singleton
# ---------------------------------------------------------------------------

class DataManager:
    """
    Manajer data terpusat.
    - Lazy load: JSON hanya dibaca saat pertama kali dibutuhkan.
    - LRU cache: hasil lookup disimpan agar query berulang lebih cepat.
    - Auto clean: panggil gc.collect() + bersihkan cache setiap N query.
    """

    def __init__(self):
        self._raw: dict = {}          # raw JSON data per file key
        self._cache = LRUCache()
        self._query_count: int = 0

    # ------------------------------------------------------------------
    # INTERNAL: loader
    # ------------------------------------------------------------------

    def _load(self, key: str) -> dict:
        """Load JSON ke memory jika belum ada."""
        if key not in self._raw:
            path = JSON_FILES.get(key)
            if not path or not os.path.exists(path):
                raise FileNotFoundError(
                    f"File JSON '{key}' tidak ditemukan di: {path}"
                )
            with open(path, "r", encoding="utf-8") as f:
                self._raw[key] = json.load(f)
        return self._raw[key]

    # ------------------------------------------------------------------
    # INTERNAL: auto clean
    # ------------------------------------------------------------------

    def _tick(self):
        """Tambah hitungan query. Jalankan auto-clean jika sudah waktunya."""
        self._query_count += 1
        if self._query_count % AUTO_CLEAN_EVERY == 0:
            self._auto_clean()

    def _auto_clean(self):
        """Bersihkan cache dan paksa garbage collector."""
        before = len(self._cache)
        self._cache.clear()
        collected = gc.collect()
        print(
            f"[AUTO-CLEAN] Query #{self._query_count} | "
            f"Cache dibersihkan ({before} entries) | "
            f"GC collected {collected} objects"
        )

    def manual_clean(self):
        """Bisa dipanggil manual dari route jika diinginkan."""
        self._auto_clean()

    # ------------------------------------------------------------------
    # PUBLIC: ambil premi MiUHC
    # ------------------------------------------------------------------

    def get_premi_miuhc(self, plan_type: str, umur: int, gender: str) -> dict:
        """
        Ambil semua plan rate MiUHC untuk satu kombinasi (type, umur, gender).

        Args:
            plan_type : "regular" atau "smart"
            umur      : integer 0–70
            gender    : "M" atau "F"

        Returns:
            dict plan_name → angka premi (int, Rp ribu)
            Contoh: {"Sapphire": 5684, "Jade_Indo": 7268, ...}
        """
        self._tick()

        cache_key = f"miuhc|{plan_type}|{umur}|{gender}"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        data = self._load("miuhc")
        rates = data.get("rates", {}).get(plan_type, {})

        age_str = str(umur)

        # Kumpulkan semua plan untuk umur & gender ini
        result = {}
        for plan_name, age_data in rates.items():
            entry = age_data.get(age_str, {})
            nilai = entry.get(gender)
            if nilai is not None:
                result[plan_name] = nilai

        self._cache.set(cache_key, result)
        return result

    # ------------------------------------------------------------------
    # PUBLIC: ambil info plan MiUHC
    # ------------------------------------------------------------------

    def get_plan_info_miuhc(self) -> dict:
        """Kembalikan deskripsi semua plan (coverage_area, room_type, limit)."""
        data = self._load("miuhc")
        return data.get("plan_info", {})

    def get_meta_miuhc(self) -> dict:
        """Kembalikan metadata produk MiUHC."""
        data = self._load("miuhc")
        return data.get("meta", {})

    # ------------------------------------------------------------------
    # PUBLIC: ambil data MCCP
    # ------------------------------------------------------------------

    def get_premi_mccp(self, umur: int, gender: str,
                       plan: str, masa_bayar: str) -> dict:
        """
        Ambil tabel premi MCCP untuk satu kombinasi.

        Args:
            umur      : integer 0+
            gender    : "pria" atau "wanita"
            plan      : "Plan 1" atau "Plan 2"
            masa_bayar: "10", "15", "20", atau "RP"

        Returns:
            dict uang_pertanggungan → premi (juta rupiah)
        """
        self._tick()

        cache_key = f"mccp|{umur}|{gender}|{plan}|{masa_bayar}"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        data = self._load("mccp")
        try:
            entry = (
                data["tabel_premi"][str(umur)][gender][plan][masa_bayar]
            )
        except (KeyError, TypeError):
            entry = {}

        # Saring nilai None
        result = {k: v for k, v in entry.items() if v is not None}
        self._cache.set(cache_key, result)
        return result

    def get_info_mccp(self) -> dict:
        """Kembalikan info produk MCCP (tagline, keunggulan, dll)."""
        data = self._load("mccp")
        return {
            "product":     data.get("product", ""),
            "tagline":     data.get("tagline", ""),
            "keunggulan":  data.get("keunggulan", []),
            "plan_desc":   data.get("plan_description", {}),
        }

    # ------------------------------------------------------------------
    # PUBLIC: stats (untuk debug / halaman info)
    # ------------------------------------------------------------------

    def stats(self) -> dict:
        return {
            "files_loaded":  list(self._raw.keys()),
            "cache_entries": len(self._cache),
            "query_count":   self._query_count,
            "next_clean_in": AUTO_CLEAN_EVERY - (self._query_count % AUTO_CLEAN_EVERY),
        }


# ---------------------------------------------------------------------------
# SINGLETON INSTANCE — Import dan pakai langsung di app.py
# ---------------------------------------------------------------------------

dm = DataManager()
