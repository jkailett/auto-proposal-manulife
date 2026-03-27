# =============================================================================
# pdf_generator.py — Modul PDF Profesional untuk Auto Proposal Manulife
# Engine  : ReportLab (tersedia di Pydroid 3)
# Output  : BytesIO → Flask Response (stream langsung ke browser/WhatsApp)
# =============================================================================

import gc
from datetime import datetime
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    PageTemplate,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# ---------------------------------------------------------------------------
# BRAND COLORS
# ---------------------------------------------------------------------------
GREEN_DARK   = colors.HexColor("#004d2e")
GREEN_MED    = colors.HexColor("#00824b")
GREEN_LIGHT  = colors.HexColor("#e8f5ef")
GREEN_PALE   = colors.HexColor("#f0faf5")
GOLD         = colors.HexColor("#c8920a")
GREY_DARK    = colors.HexColor("#333333")
GREY_MED     = colors.HexColor("#666666")
GREY_LIGHT   = colors.HexColor("#f5f5f5")
GREY_BORDER  = colors.HexColor("#dddddd")
WHITE        = colors.white
PAGE_W, PAGE_H = A4


# ---------------------------------------------------------------------------
# PARAGRAPH STYLES
# ---------------------------------------------------------------------------

def _build_styles():
    base = getSampleStyleSheet()
    S = {}

    S["brand_title"] = ParagraphStyle(
        "BrandTitle",
        parent=base["Normal"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=WHITE,
        alignment=TA_LEFT,
    )
    S["brand_sub"] = ParagraphStyle(
        "BrandSub",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#b2d8c5"),
        alignment=TA_LEFT,
    )
    S["section"] = ParagraphStyle(
        "Section",
        parent=base["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=13,
        textColor=GREEN_DARK,
        spaceBefore=10,
        spaceAfter=4,
    )
    S["body"] = ParagraphStyle(
        "Body",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=GREY_DARK,
    )
    S["body_bold"] = ParagraphStyle(
        "BodyBold",
        parent=base["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=12,
        textColor=GREY_DARK,
    )
    S["small"] = ParagraphStyle(
        "Small",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=7.5,
        leading=10,
        textColor=GREY_MED,
    )
    S["small_italic"] = ParagraphStyle(
        "SmallItalic",
        parent=base["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=7.5,
        leading=10,
        textColor=GREY_MED,
    )
    S["highlight"] = ParagraphStyle(
        "Highlight",
        parent=base["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=13,
        textColor=GREEN_MED,
        alignment=TA_CENTER,
    )
    S["table_header"] = ParagraphStyle(
        "TableHeader",
        parent=base["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        textColor=WHITE,
        alignment=TA_CENTER,
    )
    S["table_cell"] = ParagraphStyle(
        "TableCell",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        textColor=GREY_DARK,
        alignment=TA_LEFT,
    )
    S["table_cell_bold"] = ParagraphStyle(
        "TableCellBold",
        parent=base["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        textColor=GREY_DARK,
        alignment=TA_LEFT,
    )
    S["table_cell_green"] = ParagraphStyle(
        "TableCellGreen",
        parent=base["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        textColor=GREEN_DARK,
        alignment=TA_RIGHT,
    )
    S["footer"] = ParagraphStyle(
        "Footer",
        parent=base["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=6.5,
        leading=9,
        textColor=GREY_MED,
        alignment=TA_CENTER,
    )
    return S

STYLES = _build_styles()


# ---------------------------------------------------------------------------
# PAGE HEADER + FOOTER CALLBACK
# ---------------------------------------------------------------------------

def _draw_header_footer(canvas, doc):
    """Dipanggil pada setiap halaman — gambar header hijau dan footer."""
    canvas.saveState()

    # --- Header bar ---
    header_h = 22 * mm
    canvas.setFillColor(GREEN_DARK)
    canvas.rect(0, PAGE_H - header_h, PAGE_W, header_h, fill=True, stroke=False)

    # Aksen garis tipis emas di bawah header
    canvas.setFillColor(GOLD)
    canvas.rect(0, PAGE_H - header_h - 1.2 * mm, PAGE_W, 1.2 * mm,
                fill=True, stroke=False)

    # Teks brand
    canvas.setFont("Helvetica-Bold", 14)
    canvas.setFillColor(WHITE)
    canvas.drawString(16 * mm, PAGE_H - 12 * mm, "Manulife Indonesia")

    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#b2d8c5"))
    canvas.drawString(16 * mm, PAGE_H - 18 * mm,
                      "Dokumen Ringkasan Proposal Nasabah — Bersifat Ilustrasi")

    # Tanggal di kanan header
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#b2d8c5"))
    date_str = datetime.now().strftime("%d/%m/%Y")
    canvas.drawRightString(PAGE_W - 16 * mm, PAGE_H - 14 * mm, date_str)

    # --- Footer ---
    footer_y = 8 * mm
    canvas.setStrokeColor(GREY_BORDER)
    canvas.setLineWidth(0.4)
    canvas.line(16 * mm, footer_y + 4 * mm, PAGE_W - 16 * mm, footer_y + 4 * mm)

    canvas.setFont("Helvetica-Oblique", 6.5)
    canvas.setFillColor(GREY_MED)
    disclaimer = (
        "Dokumen ini bersifat ilustrasi dan belum merupakan polis asuransi. "
        "Angka premi dapat berubah sewaktu-waktu. "
        "Manulife Indonesia berizin dan diawasi oleh OJK."
    )
    canvas.drawCentredString(PAGE_W / 2, footer_y + 1.5 * mm, disclaimer)

    # Nomor halaman
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(GREY_MED)
    page_num = f"Hal. {doc.page}"
    canvas.drawRightString(PAGE_W - 16 * mm, footer_y + 1.5 * mm, page_num)

    canvas.restoreState()


# ---------------------------------------------------------------------------
# HELPER: info nasabah box
# ---------------------------------------------------------------------------

def _nasabah_table(nama_nasabah: str, nama_agen: str, produk: str,
                   extra_info: list) -> Table:
    """Tabel 2-kolom berisi info nasabah & produk."""
    now = datetime.now().strftime("%d %B %Y, %H:%M WIB")
    S = STYLES

    data = [
        [
            Paragraph("Nama Nasabah", S["body_bold"]),
            Paragraph(nama_nasabah or "—", S["body"]),
            Paragraph("Tanggal Proposal", S["body_bold"]),
            Paragraph(now, S["body"]),
        ],
        [
            Paragraph("Agen / Pemasar", S["body_bold"]),
            Paragraph(nama_agen or "—", S["body"]),
            Paragraph("Produk", S["body_bold"]),
            Paragraph(produk, S["body"]),
        ],
    ]
    for label, value in extra_info:
        data.append([
            Paragraph(label, S["body_bold"]),
            Paragraph(value, S["body"]),
            Paragraph("", S["body"]),
            Paragraph("", S["body"]),
        ])

    t = Table(data, colWidths=[38 * mm, 60 * mm, 38 * mm, 40 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), GREEN_PALE),
        ("BOX",        (0, 0), (-1, -1), 0.6, GREEN_MED),
        ("LINEABOVE",  (0, 0), (-1, 0),  0.6, GREEN_MED),
        ("INNERGRID",  (0, 0), (-1, -1), 0.3, colors.HexColor("#c8e6d5")),
        ("PADDING",    (0, 0), (-1, -1), 5),
        ("VALIGN",     (0, 0), (-1, -1), "TOP"),
    ]))
    return t


# ---------------------------------------------------------------------------
# HELPER: section separator
# ---------------------------------------------------------------------------

def _section(title: str) -> list:
    return [
        Spacer(1, 6),
        HRFlowable(width="100%", thickness=0.5, color=GREEN_MED, spaceAfter=2),
        Paragraph(title, STYLES["section"]),
    ]


# ---------------------------------------------------------------------------
# HELPER: plan comparison table (MiUHC)
# ---------------------------------------------------------------------------

def _plan_comparison_table(plan_rows: list, payment_mode_label: str) -> Table:
    """
    plan_rows: list of dict dengan keys:
        label, coverage, room_type, room_limit_fmt,
        base_annual_fmt, payment_value_fmt, payment_total_fmt,
        schedule (list dari build_payment_schedule)
    """
    S = STYLES
    header = [
        Paragraph("Plan", S["table_header"]),
        Paragraph("Coverage", S["table_header"]),
        Paragraph("Kamar / Limit", S["table_header"]),
        Paragraph("Premi Tahunan Dasar", S["table_header"]),
        Paragraph(f"Per Bayar ({payment_mode_label})", S["table_header"]),
        Paragraph("Est. Total / Tahun", S["table_header"]),
    ]
    rows = [header]
    for i, r in enumerate(plan_rows):
        bg = WHITE if i % 2 == 0 else GREY_LIGHT
        rows.append([
            Paragraph(r["label"], S["table_cell_bold"]),
            Paragraph(r["coverage"], S["table_cell"]),
            Paragraph(f"{r['room_type']}\n{r['room_limit_fmt']}", S["small"]),
            Paragraph(r["base_annual_fmt"], S["table_cell_green"]),
            Paragraph(r["payment_value_fmt"], S["table_cell_green"]),
            Paragraph(r["payment_total_fmt"], S["table_cell_green"]),
        ])

    col_widths = [28 * mm, 26 * mm, 28 * mm, 35 * mm, 32 * mm, 31 * mm]
    t = Table(rows, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        # Header row
        ("BACKGROUND",  (0, 0), (-1, 0),  GREEN_MED),
        ("TEXTCOLOR",   (0, 0), (-1, 0),  WHITE),
        # Alternating rows
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, GREY_LIGHT]),
        # Grid
        ("BOX",         (0, 0), (-1, -1), 0.5, GREY_BORDER),
        ("INNERGRID",   (0, 0), (-1, -1), 0.3, GREY_BORDER),
        # Alignment
        ("ALIGN",       (3, 1), (-1, -1), "RIGHT"),
        ("ALIGN",       (0, 0), (2,  0),  "CENTER"),
        ("VALIGN",      (0, 0), (-1, -1), "MIDDLE"),
        ("PADDING",     (0, 0), (-1, -1), 5),
        # Top row left-aligned labels
        ("ALIGN",       (0, 1), (2,  -1), "LEFT"),
    ]))
    return t


# ---------------------------------------------------------------------------
# HELPER: simulasi pembayaran table
# ---------------------------------------------------------------------------

def _payment_sim_table(schedule: list) -> Table:
    S = STYLES
    header = [
        Paragraph("Mode Bayar", S["table_header"]),
        Paragraph("Frekuensi", S["table_header"]),
        Paragraph("Per Pembayaran", S["table_header"]),
        Paragraph("Est. Total / Tahun", S["table_header"]),
        Paragraph("Selisih vs Tahunan", S["table_header"]),
    ]
    rows = [header]
    for row in schedule:
        selisih_color = GREEN_DARK if row["delta_rp"] <= 0 else colors.HexColor("#c62828")
        rows.append([
            Paragraph(row["label"], S["table_cell_bold"]),
            Paragraph(row["description"], S["small"]),
            Paragraph(row["per_payment_fmt"], S["table_cell_green"]),
            Paragraph(row["annual_total_fmt"], S["table_cell_green"]),
            Paragraph(
                f"{row['delta_fmt']} ({row['delta_pct_fmt']})",
                ParagraphStyle(
                    "Delta",
                    parent=S["table_cell"],
                    textColor=selisih_color,
                    fontName="Helvetica-Bold",
                    alignment=TA_RIGHT,
                    fontSize=8,
                )
            ),
        ])
    col_widths = [28 * mm, 30 * mm, 38 * mm, 38 * mm, 46 * mm]
    t = Table(rows, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GREEN_MED),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, GREY_LIGHT]),
        ("BOX",        (0, 0), (-1, -1), 0.5, GREY_BORDER),
        ("INNERGRID",  (0, 0), (-1, -1), 0.3, GREY_BORDER),
        ("ALIGN",      (2, 1), (-1, -1), "RIGHT"),
        ("ALIGN",      (0, 0), (1,  0),  "CENTER"),
        ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
        ("PADDING",    (0, 0), (-1, -1), 5),
    ]))
    return t


# ---------------------------------------------------------------------------
# HELPER: keunggulan produk box
# ---------------------------------------------------------------------------

def _keunggulan_table(items: list) -> Table:
    S = STYLES
    rows = []
    for i in range(0, len(items), 2):
        kiri = Paragraph(f"✓  {items[i]}", S["body"])
        kanan = Paragraph(f"✓  {items[i+1]}", S["body"]) if i + 1 < len(items) else Paragraph("", S["body"])
        rows.append([kiri, kanan])
    t = Table(rows, colWidths=[87.5 * mm, 87.5 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), GREEN_PALE),
        ("BOX",        (0, 0), (-1, -1), 0.5, GREEN_MED),
        ("INNERGRID",  (0, 0), (-1, -1), 0.3, colors.HexColor("#c8e6d5")),
        ("VALIGN",     (0, 0), (-1, -1), "TOP"),
        ("PADDING",    (0, 0), (-1, -1), 6),
    ]))
    return t


# ---------------------------------------------------------------------------
# MAIN PDF BUILDER — MiUHC Full Proposal
# ---------------------------------------------------------------------------

def build_miuhc_proposal(
    nama_nasabah: str,
    nama_agen: str,
    plan_type: str,
    umur: int,
    gender_label: str,
    payment_mode_label: str,
    plan_rows: list,           # dari route: list of dict per plan
    payment_schedule: list,    # dari satu plan terpilih (schedule lengkap)
    plan_label_selected: str,  # label plan yg disorot
) -> bytes:
    """
    Bangun PDF proposal MiUHC profesional.
    Return: bytes PDF siap dikirim via Flask Response.
    """
    buffer = BytesIO()

    # Setup dokumen dengan custom header/footer via PageTemplate
    MARGIN_H = 16 * mm
    MARGIN_V = 28 * mm  # lebih besar untuk ruang header/footer

    frame = Frame(
        MARGIN_H, MARGIN_V + 4 * mm,
        PAGE_W - 2 * MARGIN_H,
        PAGE_H - MARGIN_V - 28 * mm,   # 28mm top untuk header bar
        id="main",
    )
    template = PageTemplate(id="page", frames=[frame],
                            onPage=_draw_header_footer)
    doc = BaseDocTemplate(
        buffer,
        pagesize=A4,
        pageTemplates=[template],
    )

    S = STYLES
    story = []

    # === JUDUL PROPOSAL ===
    plan_type_label = "Reguler (8 Plan)" if plan_type == "regular" else "Smart Plan (5 Plan)"
    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph(
        f"Proposal MiUltimate HealthCare — {plan_type_label}",
        ParagraphStyle(
            "MainTitle",
            parent=S["body_bold"],
            fontSize=13,
            leading=16,
            textColor=GREEN_DARK,
            spaceAfter=4,
        )
    ))
    story.append(Paragraph(
        f"Tertanggung: {gender_label}, usia {umur} tahun  •  Mode Bayar: {payment_mode_label}",
        S["small"],
    ))
    story.append(Spacer(1, 4 * mm))

    # === INFO NASABAH ===
    story += _section("Informasi Nasabah & Pemasar")
    story.append(_nasabah_table(
        nama_nasabah, nama_agen,
        f"MiUltimate HealthCare — {plan_type_label}",
        [
            ("Umur Tertanggung", f"{umur} Tahun"),
            ("Jenis Kelamin", gender_label),
            ("Mode Pembayaran", payment_mode_label),
        ]
    ))

    # === KEUNGGULAN PRODUK ===
    story += _section("Keunggulan MiUltimate HealthCare")
    keunggulan = [
        "Manfaat Tahunan hingga Rp 20 Miliar",
        "No Claim Bonus +10% dari limit tahunan awal",
        "Diskon Premi Perpanjangan hingga 15%",
        "Manfaat Tambahan hingga Rp 15 Miliar",
        "Perlindungan hingga usia 110 tahun",
        "13 Plan tersedia, coverage hingga seluruh dunia",
    ]
    story.append(_keunggulan_table(keunggulan))

    # === TABEL PERBANDINGAN SEMUA PLAN ===
    story += _section(f"Perbandingan Semua Plan — Mode Bayar: {payment_mode_label}")
    story.append(
        Paragraph(
            "Tabel berikut menampilkan premi tahunan dasar dan estimasi per pembayaran "
            "untuk seluruh plan yang tersedia. Nilai diurutkan dari premi terendah.",
            S["small_italic"],
        )
    )
    story.append(Spacer(1, 2 * mm))
    story.append(_plan_comparison_table(plan_rows, payment_mode_label))

    # === SIMULASI PEMBAYARAN — PLAN PILIHAN ===
    story += _section(f"Simulasi Semua Mode Bayar — {plan_label_selected}")
    story.append(
        Paragraph(
            "Tabel berikut memperlihatkan estimasi per pembayaran dan total setahun "
            f"untuk plan <b>{plan_label_selected}</b> di semua mode pembayaran.",
            S["small_italic"],
        )
    )
    story.append(Spacer(1, 2 * mm))
    story.append(_payment_sim_table(payment_schedule))

    # === CATATAN PENTING ===
    story += _section("Catatan & Disclaimer")
    notes = [
        "Premi di atas adalah premi tahunan dasar berdasarkan tabel rate MiUHC 2024 "
        "(satuan Rp Ribu).",
        "Simulasi cicilan menggunakan modal faktor terhadap premi tahunan dasar. "
        "Faktor aktif: Tahunan 100% / Semesteran 52,5% / Triwulan 27,5% / Bulanan 9,5%.",
        "Angka final mengikuti ilustrasi dan polis resmi yang diterbitkan Manulife Indonesia.",
        "Dokumen ini bersifat ilustrasi, bukan penawaran polis. "
        "Approval underwriting tetap diperlukan.",
    ]
    for note in notes:
        story.append(Paragraph(f"• {note}", S["small_italic"]))
        story.append(Spacer(1, 1.5 * mm))

    # Build & return bytes
    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    gc.collect()   # bersihkan memory setelah PDF dibuat
    return pdf_bytes


# ---------------------------------------------------------------------------
# MAIN PDF BUILDER — MCCP Full Proposal
# ---------------------------------------------------------------------------

def build_mccp_proposal(
    nama_nasabah: str,
    nama_agen: str,
    plan: str,
    masa_bayar: str,
    umur: int,
    gender_label: str,
    payment_mode_label: str,
    rate_rows: list,           # list of dict: up, base_annual_fmt, payment_value_fmt, schedule
    plan_desc: str,
    keunggulan: list,
) -> bytes:
    buffer = BytesIO()
    MARGIN_H = 16 * mm
    MARGIN_V = 28 * mm

    frame = Frame(
        MARGIN_H, MARGIN_V + 4 * mm,
        PAGE_W - 2 * MARGIN_H,
        PAGE_H - MARGIN_V - 28 * mm,
        id="main",
    )
    template = PageTemplate(id="page", frames=[frame],
                            onPage=_draw_header_footer)
    doc = BaseDocTemplate(buffer, pagesize=A4, pageTemplates=[template])

    S = STYLES
    story = []

    masa_label = f"{masa_bayar} Tahun" if masa_bayar != "RP" else "Regular Pay"

    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph(
        f"Proposal Manulife Critical Care Protection (MCCP)",
        ParagraphStyle("T2", parent=S["body_bold"], fontSize=13,
                       leading=16, textColor=GREEN_DARK, spaceAfter=4)
    ))
    story.append(Paragraph(
        f"{plan}  •  Masa Bayar: {masa_label}  •  Mode Bayar: {payment_mode_label}  •  "
        f"{gender_label}, usia {umur} tahun",
        S["small"],
    ))
    story.append(Spacer(1, 4 * mm))

    # Info nasabah
    story += _section("Informasi Nasabah & Pemasar")
    story.append(_nasabah_table(
        nama_nasabah, nama_agen,
        f"MCCP — {plan}",
        [
            ("Umur Tertanggung", f"{umur} Tahun"),
            ("Jenis Kelamin", gender_label),
            ("Masa Bayar Premi", masa_label),
            ("Mode Pembayaran", payment_mode_label),
        ]
    ))

    # Deskripsi plan
    story += _section(f"Tentang {plan}")
    story.append(Paragraph(plan_desc or "—", S["body"]))

    # Keunggulan
    if keunggulan:
        story += _section("Keunggulan Produk MCCP")
        story.append(_keunggulan_table(keunggulan[:8]))

    # Tabel perbandingan UP
    story += _section(f"Tabel Premi per Uang Pertanggungan — Mode Bayar: {payment_mode_label}")
    story.append(Paragraph(
        "Premi dalam jutaan rupiah per tahun. Minimum premi Rp 5.000.000 per tahun.",
        S["small_italic"],
    ))
    story.append(Spacer(1, 2 * mm))

    # Build UP comparison table
    up_header = [
        Paragraph("Uang Pertanggungan", S["table_header"]),
        Paragraph("Premi Tahunan Dasar", S["table_header"]),
        Paragraph(f"Per Bayar ({payment_mode_label})", S["table_header"]),
        Paragraph("Est. Total / Tahun", S["table_header"]),
    ]
    up_rows = [up_header]
    for r in rate_rows:
        up_rows.append([
            Paragraph(f"Rp {r['up']}", S["table_cell_bold"]),
            Paragraph(r["base_annual_fmt"], S["table_cell_green"]),
            Paragraph(r["payment_value_fmt"], S["table_cell_green"]),
            Paragraph(r["payment_total_fmt"], S["table_cell_green"]),
        ])
    up_table = Table(up_rows, colWidths=[40 * mm, 45 * mm, 45 * mm, 50 * mm],
                     repeatRows=1)
    up_table.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0),  GREEN_MED),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [WHITE, GREY_LIGHT]),
        ("BOX",           (0, 0), (-1, -1), 0.5, GREY_BORDER),
        ("INNERGRID",     (0, 0), (-1, -1), 0.3, GREY_BORDER),
        ("ALIGN",         (1, 1), (-1, -1), "RIGHT"),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("PADDING",       (0, 0), (-1, -1), 5),
    ]))
    story.append(up_table)

    # Simulasi mode bayar untuk UP pertama (terbesar nilainya)
    if rate_rows:
        rep = rate_rows[-1]   # UP terbesar (last row = sorted ascending)
        story += _section(f"Simulasi Mode Bayar — UP Rp {rep['up']}")
        story.append(_payment_sim_table(rep["schedule"]))

    # Catatan
    story += _section("Catatan & Disclaimer")
    notes = [
        "Premi dalam jutaan rupiah per tahun berdasarkan tabel MCCP 2024.",
        "Simulasi cicilan menggunakan modal faktor: Tahunan 100% / Semesteran 52,5% / "
        "Triwulan 27,5% / Bulanan 9,5%.",
        "Tanda '-' pada tabel asli berarti di bawah minimum premi Rp 5 juta per tahun.",
        "Dokumen ini bersifat ilustrasi. Angka final mengikuti polis resmi Manulife Indonesia.",
    ]
    for note in notes:
        story.append(Paragraph(f"• {note}", S["small_italic"]))
        story.append(Spacer(1, 1.5 * mm))

    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    gc.collect()
    return pdf_bytes
