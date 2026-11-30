#!/usr/bin/env python3
"""Build the data set `standar-perpustakaan`: the official standards and rules for school libraries that a library
tool for SD (and SMP/SMA, which the same regulation covers) needs (catalog feature ADM-27, docs/school-admin.md).

Sources (SOURCE.txt in sources/standar-perpustakaan/):
  P4    Peraturan Perpustakaan Nasional 4/2024, Standar Nasional Perpustakaan Sekolah/Madrasah (set 2024-05-22,
        promulgated 2024-06-04, BN 2024 Nomor 296; revokes Perka Perpusnas 10, 11 and 12/2017). E-signed original
        (four valid BSrE signatures), born-digital text layer. Lampiran I SD/MI, II SMP/MTs, III SMA/SMK/MA/MAK.
  K157  Keputusan Kepala Perpustakaan Nasional 157/2025, Instrumen Akreditasi Perpustakaan SD/MI (set 2025-07-17,
        in force 2026-01-02; revokes Kepka 300/2022). E-signed original (valid BSrE signature).
  UU43  UU 43/2007 tentang Perpustakaan (Setneg SALINAN, born-digital): Pasal 23 (school libraries), Pasal 29.
  PP24  PP 24/2014, Pelaksanaan UU 43/2007 (Kemenkeu JDIH full-text HTML, windows-1252) and its Penjelasan (PDF):
        Pasal 12, 13, 14, 83, 84, 86, 87.
  P25   Permendiknas 25/2008, Standar Tenaga Perpustakaan Sekolah/Madrasah (set 2008-06-11, in force the same day).
        SALINAN of Biro Hukum dan Organisasi Depdiknas, born-digital (2008); copy received from the user.

How the set is made:
  * P4 is parsed, not typed: the text outside tables is read with pdfplumber, split into the articles of the body and
    the numbered sections of each Lampiran (section "3.", subsection "3.3", items "a.", "1)", "a)"); a marker counts
    only when it continues or starts a list, so wrapped lines such as "1.000 (seribu) judul" stay text. Tables
    (perabot, peralatan) are read with pdfplumber's table finder; the org chart (Gambar 1/2/3) is kept as printed
    labels. Expected shapes (section and subsection titles, item counts, table rows) are checked.
  * `facts` are typed by hand: the numbers apps need per level (collection minimums, ratios, hours, staff, budget...).
    Each fact names the Lampiran item it comes from and quotes the printed words that carry the number; the script
    checks that quote against the parsed item of that level and stops on any difference.
  * K157 is parsed from its tables (pdfplumber): components, sub-aspects, the 41 indicators with their answer options
    (a–d, grouped where the instrument prints groups), physical evidence and the explanation part; the two parts are
    matched indicator by indicator and their question and options compared. The score table, score key and result
    bands are typed and checked against the text layer.
  * UU43 and PP24 provisions are typed and checked against their text.
  * P25 is parsed: Pasal 1–3, Lampiran A (the opening paragraph and three qualification routes with their lettered
    conditions) from the text, Lampiran B (two competence tables, kepala and tenaga: dimension, competence,
    sub-competence) with the table finder; numbering, dimension labels and the counts per competence are checked.
  Every text unit is checked once more against pdftotext's reading of the same file (letters and digits only).
  Printing errors are kept as printed and listed in `errata` (F-031). Version = the date the newest source in
  the set was set (ditetapkan): K157, 2025-07-17.

  python3 -I tools/converters/standar-perpustakaan.py sources/standar-perpustakaan data
"""
import hashlib
import html
import json
import os
import re
import subprocess
import sys

import pdfplumber

FILES = {
    "P4": ("Perpusnas_No_4_Tahun_2024_Standar_Nasional_Perpustakaan_Sekolah_Madrasah.pdf",
           "12e741a0a9caf7894412bb5f9ff0092280d5be684cd02833e35d6e7b6c4f566f"),
    "K157": ("Kepka_Perpusnas_No_157_Tahun_2025_Instrumen_Akreditasi_Perpustakaan_SD_MI.pdf",
             "7297ee12abc2f71cb966fe6ab835fa3a3d4b6186783925a13977d436d35a3fb4"),
    "UU43": ("UU_No_43_Tahun_2007_Perpustakaan.pdf",
             "b56194f311f85f0a5d73b52dbc9a891a06ec0dd77e249731ac66a648e22ec5b9"),
    "PP24": ("PP_No_24_Tahun_2014_Pelaksanaan_UU_43_2007.htm",
             "af7050e3031220acd1fbf650bbdd7a74029048bbe4a1222a0cce7d0d6d5f89ed"),
    "PP24P": ("PP_No_24_Tahun_2014_Penjelasan.pdf",
              "7ca7291914a4361e2ba55e17661515fdbceded97838c7672b2d3331b02f37cd7"),
    "P25": ("Permendiknas_No_25_Tahun_2008_Standar_Tenaga_Perpustakaan_Sekolah_Madrasah.pdf",
            "36cae48054cd1243a9eb75b4827de0c9ed17279903026100cc081fd2085fdf55"),
}

LEVELS = [  # key, Lampiran, label as in the Lampiran title, short label used in the text, units
    ("sd_mi", "I", "SEKOLAH DASAR/MADRASAH IBTIDAIYAH", "SD/MI", ["SD", "MI"]),
    ("smp_mts", "II", "SEKOLAH MENENGAH PERTAMA/MADRASAH TSANAWIYAH", "SMP/MTs", ["SMP", "MTs"]),
    ("sma_smk_ma_mak", "III", "SEKOLAH MENENGAH ATAS/SEKOLAH MENENGAH KEJURUAN/MADRASAH ALIYAH/MADRASAH ALIYAH "
     "KEJURUAN", "SMA/SMK/MA/MAK", ["SMA", "SMK", "MA", "MAK"]),
]
SECTIONS = ["RUANG LINGKUP", "ISTILAH DAN DEFINISI", "KOLEKSI PERPUSTAKAAN", "SARANA DAN PRASARANA PERPUSTAKAAN",
            "PELAYANAN PERPUSTAKAAN", "TENAGA PERPUSTAKAAN", "PENYELENGGARAAN PERPUSTAKAAN",
            "PENGELOLAAN PERPUSTAKAAN", "INOVASI DAN KREATIVITAS PERPUSTAKAAN", "TINGKAT KEGEMARAN MEMBACA",
            "INDEKS PEMBANGUNAN LITERASI MASYARAKAT"]
SECTION_KEYS = ["ruang_lingkup", "istilah", "koleksi", "sarana_prasarana", "pelayanan", "tenaga", "penyelenggaraan",
                "pengelolaan", "inovasi_kreativitas", "kegemaran_membaca", "iplm"]

# ------------------------------------------------------------------ reading helpers


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def pdftotext(path, layout=False):
    cmd = ["pdftotext"] + (["-layout"] if layout else []) + [path, "-"]
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout


def join_lines(lines):
    """Join printed lines into one text: a line that ends with '-' joins the next without a space (the hyphen is
    kept: 'tukar-' + 'menukar'); otherwise one space."""
    out = ""
    for ln in lines:
        ln = re.sub(r"\s+", " ", ln).strip()
        if not ln:
            continue
        if not out:
            out = ln
        elif out.endswith("-") and not out.endswith(" -"):
            out += ln
        else:
            out += " " + ln
    return out


def join_cell(cell):
    """Join the lines of a table cell. Narrow cells break words without a hyphen ('pengorganisasia' / 'n bahan'):
    a line whose first word is a single lower-case letter continues the previous word."""
    lines = [ln.strip() for ln in (cell or "").split("\n") if ln.strip()]
    out = ""
    for ln in lines:
        if out and re.match(r"^[a-z](\s|$)", ln):
            out += ln
        elif out and out.endswith("-") and not out.endswith(" -"):
            out += ln
        else:
            out = (out + " " + ln) if out else ln
    return out


def page_lines(pdf, first, last, ncols=4):
    """Lines of text outside tables of `ncols` columns, as (page, line)."""
    out = []
    for i in range(first - 1, last):
        p = pdf.pages[i]
        boxes = [t.bbox for t in p.find_tables() if len(t.extract()[0]) == ncols]

        def outside(o, boxes=boxes):
            x = (o["x0"] + o["x1"]) / 2
            y = (o["top"] + o["bottom"]) / 2
            return not any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in boxes)
        for ln in (p.filter(outside).extract_text() or "").split("\n"):
            if ln.strip():
                out.append((i + 1, ln.strip()))
    return out


def page_tables(pdf, first, last, ncols=4):
    out = []
    for i in range(first - 1, last):
        for t in pdf.pages[i].extract_tables():
            if len(t[0]) == ncols:
                out.append((i + 1, t))
    return out

# ------------------------------------------------------------------ list parsing


MARK = [("huruf", re.compile(r"^([a-z])\.\s*(.*)$")), ("butir", re.compile(r"^(\d{1,2})\)\s*(.*)$")),
        ("sub", re.compile(r"^([a-z])\)\s*(.*)$")), ("angka", re.compile(r"^(\d{1,2})\.\s+(.*)$")),
        ("ayat", re.compile(r"^\((\d{1,2})\)\s*(.*)$"))]
FIRST = {"huruf": "a", "butir": "1", "sub": "a", "angka": "1", "ayat": "1"}


def nxt(v):
    return chr(ord(v) + 1) if v.isalpha() else str(int(v) + 1)


def parse_list(lines, kinds=("huruf", "butir", "sub"), fixes=None):
    """Parse [(page, line)] into {'text', 'page', 'items': [{'no','page','text','items'}]}. A marker starts an item
    only if it continues a list on the stack (next letter/number of that list) or starts a new nested list (a / 1).
    `fixes` maps a printed line whose marker is a printing error to (printed marker, marker the list requires)."""
    fixes = fixes or {}
    root = {"lines": [], "items": [], "page": lines[0][0] if lines else None}
    stack = [(None, None, root)]  # (kind, last no, node)
    for page, ln in lines:
        printed = None
        if ln in fixes:
            printed, want = fixes[ln]
            assert ln.startswith(printed + "."), ln
            ln = want + ln[len(printed):]
        hit = None
        for kind, rx in MARK:
            if kind not in kinds:
                continue
            m = rx.match(ln)
            if m:
                hit = (kind, m.group(1), m.group(2))
                break
        placed = False
        if hit:
            kind, no, rest = hit
            # continue a list already open
            for depth in range(len(stack) - 1, 0, -1):
                k, last, _ = stack[depth]
                if k == kind and no == nxt(last):
                    del stack[depth:]
                    parent = stack[-1][2]
                    node = {"no": f"({no})" if kind == "ayat" else no, "page": page, "lines": [rest], "items": []}
                    if printed:
                        node["printed_no"] = printed
                    parent["items"].append(node)
                    stack.append((kind, no, node))
                    placed = True
                    break
            if not placed and no == FIRST[kind] and all(k != kind for k, _, _ in stack[1:]):
                parent = stack[-1][2]
                node = {"no": f"({no})" if kind == "ayat" else no, "page": page, "lines": [rest], "items": []}
                parent["items"].append(node)
                stack.append((kind, no, node))
                placed = True
        if not placed:
            node = stack[-1][2]
            if node["items"]:  # text after a nested list belongs to the node, after its items
                node.setdefault("after", []).append(ln)
            else:
                node["lines"].append(ln)
    return finish(root)


def finish(node):
    out = {}
    if "no" in node:
        out["no"] = node["no"]
    if "printed_no" in node:
        out["printed_no"] = node["printed_no"]
    if node.get("page") is not None:
        out["page"] = node["page"]
    text = join_lines(node["lines"])
    if text:
        out["text"] = text
    if node["items"]:
        out["items"] = [finish(n) for n in node["items"]]
    if node.get("after"):
        out["text_after"] = join_lines(node["after"])
    return out

# ------------------------------------------------------------------ P4: body and Lampiran

P4_PAGES = 53
P4_LAMPIRAN_PAGES = {"I": (6, 21), "II": (22, 37), "III": (38, 53)}
TAILS = {"dicabut dan dinyatakan tidak berlaku."}  # text printed after a list, belonging to its article
RX_SECTION = re.compile(r"^(\d{1,2})\.\s+([A-Z][A-Z ,/]+)$")
RX_SUB = re.compile(r"^(\d{1,2})\.(\d{1,2})\.?(?:\s+(.*))?$")
RX_TABLE = re.compile(r"^Tabel (\d+)\. (.+)$")
RX_FIGURE = re.compile(r"^Gambar (\d+)\. (.+)$")
# Org chart boxes (Gambar 1–3), read on the page; the script checks them against the printed labels in order.
ORG_CHART = {
    "sd_mi": ("Kepala SD/MI", "Kepala Perpustakaan SD/MI", ["Pelayanan Teknis", "Pelayanan Pemustaka dan TIK"]),
    "smp_mts": ("Kepala SMP/MTs", "Kepala Perpustakaan SMP/MTs", ["Pelayanan Teknis", "Pelayanan Pemustaka dan TIK"]),
    "sma_smk_ma_mak": ("Kepala Sekolah", "Kepala Perpustakaan Sekolah",
                       ["Pelayanan Teknis", "Pelayanan Pemustaka dan TIK"]),
}
# Printed list markers that break their list (F-031): (level, subsection) -> {printed line: (printed, required)}
MARK_FIXES = {
    ("smp_mts", "5.5"): {"d. Perpustakaan SMP/MTs memiliki laman web Perpustakaan": ("d", "c")},
}


def split_tails(lines):
    """Pull the tail lines (TAILS) out of an article: (lines without tails, tail text)."""
    keep = [x for x in lines if x[1] not in TAILS]
    tail = [x[1] for x in lines if x[1] in TAILS]
    return keep, join_lines(tail)


def parse_body(lines, definitions=(1,)):
    """Pasal 1–7 of P4 (or any body): {'no','page','text'?,'items'?}; the articles in `definitions` (P4: Pasal 1)
    hold numbered definitions, the others ayat and huruf."""
    arts, cur = [], None
    for page, ln in lines:
        m = re.match(r"^Pasal (\d+)$", ln)
        if m:
            cur = {"no": int(m.group(1)), "page": page, "lines": []}
            arts.append(cur)
            continue
        if cur is not None:
            cur["lines"].append((page, ln))
    out = []
    for a in arts:
        body, tail = split_tails(a["lines"])
        kinds = ("angka",) if a["no"] in definitions else ("ayat", "huruf")
        p = parse_list(body, kinds)
        art = {"ref": f"Pasal {a['no']}", "page": a["page"]}
        if "text" in p:
            art["text"] = p["text"]
        if "items" in p:
            art["items"] = p["items"]
        if tail:
            art["text_after"] = tail
        out.append(art)
    return out


def parse_lampiran(lines, tables, level):
    """One Lampiran: title lines, then sections 1–11 with subsections and lists, tables and the org chart."""
    key, roman, title, short, _ = level
    i = 0
    assert lines[0][1] == f"LAMPIRAN {roman}", lines[0]
    while lines[i][1] != "1. RUANG LINGKUP":
        i += 1
    head = [ln for _, ln in lines[:i]]
    end = next(j for j in range(i, len(lines)) if lines[j][1] == "KEPALA PERPUSTAKAAN NASIONAL")
    body = lines[i:end]
    # split into sections and subsections, following the expected numbering only
    sections, cur_sec, cur_sub = [], None, None
    figure, figures, captions = None, [], []
    for page, ln in body:
        m = RX_SECTION.match(ln)
        if m and int(m.group(1)) == len(sections) + 1:
            cur_sec = {"no": m.group(1), "title": m.group(2), "page": page, "lines": [], "subs": []}
            sections.append(cur_sec)
            cur_sub = None
            continue
        m = RX_SUB.match(ln)
        if m and cur_sec and m.group(1) == cur_sec["no"] and int(m.group(2)) == len(cur_sec["subs"]) + 1:
            cur_sub = {"no": f"{m.group(1)}.{m.group(2)}", "printed_no": ln.split()[0], "title": m.group(3),
                       "page": page, "lines": []}
            cur_sec["subs"].append(cur_sub)
            continue
        if cur_sub is not None and cur_sub["title"] is None:
            cur_sub["title"] = ln
            continue
        m = RX_FIGURE.match(ln)
        if figure is not None:
            if m:
                figure.update({"no": int(m.group(1)), "caption": ln, "page": page})
                figures.append(figure)
                figure = None
            else:
                figure["labels"].append(ln)
            continue
        if RX_TABLE.match(ln):
            captions.append(ln)
            continue
        target = cur_sub if cur_sub is not None else cur_sec
        target["lines"].append((page, ln))
        if re.search(r"seperti pada Gambar \d+\.$", join_lines([x[1] for x in target["lines"][-2:]])):
            figure = {"labels": []}
    # tables of this Lampiran, in order (perabot, peralatan)
    tabs = parse_tables(tables)
    out = {"key": key, "lampiran": f"Lampiran {roman}", "heading": head, "sections": []}
    for s in sections:
        sec = {"no": s["no"], "key": SECTION_KEYS[int(s["no"]) - 1], "title": s["title"], "page": s["page"]}
        if s["lines"]:
            p = parse_list(s["lines"])
            sec.update({k: v for k, v in p.items() if k != "page"})
        if s["subs"]:
            sec["subsections"] = []
            for sub in s["subs"]:
                d = {"no": sub["no"], "title": sub["title"], "page": sub["page"]}
                if sub["printed_no"] not in (sub["no"], sub["no"] + "."):
                    d["printed_no"] = sub["printed_no"]
                lines_ = sub["lines"]
                # a title printed on two lines: the second line stands alone before the list starts
                while (len(lines_) > 1 and not re.search(r"[.;:]$", lines_[0][1])
                       and re.match(r"^(a\.|1\))\s", lines_[1][1]) and len(lines_[0][1].split()) <= 3):
                    d["title"] = join_lines([d["title"], lines_[0][1]])
                    lines_ = lines_[1:]
                if lines_:
                    p = parse_list(lines_, fixes=MARK_FIXES.get((key, sub["no"])))
                    d.update({k: v for k, v in p.items() if k != "page"})
                sec["subsections"].append(d)
        out["sections"].append(sec)
    assert len(captions) == len(tabs), (key, captions)
    for cap, k in zip(captions, sorted(tabs)):
        tabs[k]["no"] = int(RX_TABLE.match(cap).group(1))
        tabs[k]["caption"] = cap
    out["tables"] = [tabs[k] for k in sorted(tabs)]
    out["figures"] = [{"no": f["no"], "page": f["page"], "caption": f["caption"], "labels": f["labels"]}
                      for f in figures]
    return out


def parse_tables(tables):
    """Perabot and peralatan tables of one Lampiran, from pdfplumber rows. Rows without a number continue the
    previous row (page break) or, in the peralatan table, add another kind of equipment to the same row number."""
    out, cur, rows = {}, None, None
    for page, t in tables:
        for r in t:
            cells = [join_cell(c) if c is not None else None for c in r]
            if cells[0] == "No.":
                kind = "perabot" if cells[2] == "Jumlah" else "peralatan"
                cur = {"kind": kind, "page": page, "columns": cells, "rows": []}
                out[len(out) + 1] = cur
                rows = cur["rows"]
                continue
            no, jenis, col3, desc = cells
            if no:
                row = {"no": int(no), "page": page, "jenis": jenis, "entries": [{"value": col3, "deskripsi": desc}]}
                rows.append(row)
            elif col3:  # another entry of the same row
                rows[-1]["entries"].append({"value": col3, "deskripsi": desc})
            else:  # the row continues on the next page
                if jenis:
                    rows[-1]["jenis"] = join_lines([rows[-1]["jenis"], jenis])
                e = rows[-1]["entries"][-1]
                e["deskripsi"] = join_lines([e["deskripsi"] or "", desc or ""])
    return out

# ------------------------------------------------------------------ K157: accreditation instrument SD/MI

K157_PAGES = 36
K157_PARTS = {"penilaian": (5, 19), "deskripsi": (20, 32)}  # PDF pages of the two tables
K157_COMPONENTS = [  # no, label in the score table, aspect column header, IK, max score, weight (score table, p. 5)
    (1, "Koleksi Perpustakaan", "Aspek Koleksi Perpustakaan", 8, 32, 15),
    (2, "Sarana dan Prasarana", "Aspek Sarana dan Prasarana Perpustakaan", 7, 28, 10),
    (3, "Pelayanan Perpustakaan", "Aspek Pelayanan perpustakaan", 13, 52, 35),
    (4, "Tenaga Perpustakaan", "Aspek Tenaga Perpustakaan", 5, 20, 15),
    (5, "Penyelenggaraan Perpustakaan", "Aspek Penyelenggaraan Perpustakaan", 4, 16, 15),
    (6, "Pengelolaan Perpustakaan", "Aspek Pengelolaan Perpustakaan", 4, 16, 10),
]
K157_TOTALS = (41, 164, 100)
# Indicators whose question or options differ between the instrument part and the description part (wording such
# as 'yg' / 'yang' is recorded; option differences are errata).
K157_DIFFERENCES = [("1.6", "question"), ("2.3", "options"), ("2.4", "question"), ("3.7", "question"),
                    ("3.11", "options"), ("3.12", "options"), ("4.4", "question")]
K157_SCORE_KEY = {"text": "a = 4, b = 3, c = 2, d = 1", "a": 4, "b": 3, "c": 2, "d": 1, "page": 32,
                  "count_text": "Jumlah Pertanyaan: 41 butir"}
K157_BANDS = [  # result bands (p. 33), as printed; min/max are NA (nilai akhir) bounds
    {"grade": "A", "label": "Sangat Baik", "printed": "A (Sangat Baik), Jumlah Skor (91 ≤ NA ≤ 100)", "min": 91,
     "max": 100,
     "text": "Perpustakaan memiliki fasilitas pendukung dan program kerja sangat baik dalam memenuhi standar koleksi, "
             "sarana dan prasarana, pelayanan, tenaga, penyelenggaraan, dan pengelolaan yang menunjang pembelajaran "
             "ditunjukkan melalui pemanfaatan perpustakaan oleh warga sekolah, aktivitas perpustakaan, budaya baca di "
             "perpustakaan, kebijakan dan komitmen tenaga pendidik serta kinerja kepala perpustakaan."},
    {"grade": "B", "label": "Baik", "printed": "B (Baik), Jumlah Skor (76 ≤ NA ≤ 90,99)", "min": 76, "max": 90.99,
     "text": "Perpustakaan memiliki fasilitas pendukung dan program kerja yang baik dalam memenuhi standar koleksi, "
             "sarana dan prasarana, pelayanan, tenaga, penyelenggaraan, dan pengelolaan yang menunjang pembelajaran "
             "ditunjukkan melalui pemanfaatan perpustakaan oleh warga sekolah, aktivitas perpustakaan, budaya baca di "
             "perpustakaan, kebijakan dan komitmen tenaga pendidik serta kinerja kepala perpustakaan. Akan tetapi "
             "masih memerlukan upaya berkelanjutan untuk mencapai standar sangat baik."},
    {"grade": "C", "label": "Cukup baik", "printed": "C (Cukup baik), Jumlah Skor (60 ≤ NA ≤ 75,99)", "min": 60,
     "max": 75.99,
     "text": "Perpustakaan memenuhi standar minimal untuk fasilitas pendukung dan program kerja dalam memenuhi standar "
             "koleksi, sarana dan prasarana, pelayanan, tenaga, penyelenggaraan, dan pengelolaan yang menunjang "
             "pembelajaran ditunjukkan melalui pemanfaatan perpustakaan oleh warga sekolah, aktivitas perpustakaan, "
             "budaya baca di perpustakaan, kebijakan dan komitmen tenaga pendidik serta kinerja kepala perpustakaan. "
             "Perlu menambah upaya berkelanjutan untuk mencapai standar yang lebih baik."},
    {"grade": "D", "label": "Tidak Terakreditasi", "printed": "D (Tidak Terakreditasi), Jumlah Skor (NA < 60)",
     "min": None, "max": 60, "max_exclusive": True,
     "text": "Perpustakaan tidak memenuhi standar minimal yang ditetapkan."},
]
K157_INSTRUCTIONS = [  # Petunjuk Pengisian (p. 4 of the PDF)
    "Instrumen ini dimaksudkan untuk memperoleh data/informasi sehubungan dengan Akreditasi Perpustakaan Sekolah "
    "Dasar (SD)/Madrasah Ibtidaiyah (MI)",
    "Instrumen ini diisi oleh Perpustakaan SD/MI yang mengajukan untuk diakreditasi",
    "Isilah instrumen ini secara objektif sesuai kondisi sebenarnya",
    "Jawaban dengan memberi tanda silang ( X ) pada pilihan jawaban yang anda pilih",
    "Instrumen yang telah terisi berikut kelengkapannya (bukti fisik dan profil) diunggah melalui: SiPAPI (Sistem "
    "Penilaian Akreditasi Perpustakaan Indonesia) pada laman akreditasi.perpusnas.go.id",
]
# DATA PROFIL PERPUSTAKAAN, part B (pp. 34–35): the figures a library reports with its application. Identity fields
# (names, phone numbers) are left out; they are personal data and belong to the app's own records.
K157_PROFILE = [
    ("1", "KOLEKSI", [("a", "Buku Cetak dan Elektronik", ["jdl.", "eks."]), ("•", "Buku Fiksi", ["jdl.", "eks."]),
                      ("•", "Buku Nonfiksi", ["jdl.", "eks."]), ("b", "Buku Referensi", ["jdl.", "eks."])]),
    ("2", "SARANA PRASARANA", [("a", "Luas Gedung/ruang", ["m2"]), ("b", "Komputer untuk pemustaka", ["unit"]),
                               ("c", "Kapasitas Bandwith (lebar pita) untuk perpustakaan", ["MB"])]),
    ("3", "PELAYANAN", [("a", "Jam Buka Perpustakaan", []), ("b", "Jumlah anggota perpustakaan", ["orang"]),
                        ("c", "Jumlah pengunjung per bulan", ["orang"]),
                        ("d", "Jumlah buku yang di baca per bulan", ["eks."]),
                        ("e", "Jumlah buku yang di pinjam per bulan", ["eks."])]),
    ("4", "TENAGA PERPUSTAKAAN", [("a", "Tenaga Keseluruhan", ["orang"]), ("b", "Pustakawan", ["orang"]),
                                  ("c", "Pendidikan Perpustakaan", ["orang"]),
                                  ("d", "Sertifikasi Pustakawan", ["orang"]),
                                  ("e", "Organisasi Profesi", ["orang"])]),
    ("5", "PENYELENGGARAAN DAN PENGELOLAAN", [("a", "Anggaran per tahun", ["Rp."]),
                                              ("b", "Anggaran partisipasi", ["Rp."]),
                                              ("c", "Anggaran untuk pembelian koleksi", ["Rp."]),
                                              ("d", "Anggaran Lembaga Induk", ["Rp."]),
                                              ("e", "Kerja sama perpustakaan", ["kegiatan"])]),
    ("6", "INOVASI DAN KREATIVITAS", [("•", "Karya Inovasi/kreativitas", []), ("•", "Prestasi", [])]),
]


def split_options(text_lines):
    """Answer options of one indicator: lines starting 'a.'–'d.' open an option; a line that is not an option and
    comes before 'a.' or after 'd.' opens a group ('Koleksi 1.000 – 1.500 judul')."""
    groups, cur_group, opt = [], None, None
    for ln in text_lines:
        m = re.match(r"^([a-d])\.\s+(.*)$", ln)
        if m and (opt is None or m.group(1) == nxt(opt["letter"]) or (m.group(1) == "a" and opt["letter"] == "d")):
            if cur_group is None or (m.group(1) == "a" and cur_group["options"]):
                cur_group = {"label": None, "options": []}
                groups.append(cur_group)
            opt = {"letter": m.group(1), "lines": [m.group(2)]}
            cur_group["options"].append(opt)
        elif opt is None or opt["letter"] == "d" and not re.match(r"^[a-z0-9(%]", ln[:1]) and \
                re.match(r"^Koleksi ", ln):
            cur_group = {"label": ln, "options": []}
            groups.append(cur_group)
            opt = None
        else:
            opt["lines"].append(ln)
    out = []
    for g in groups:
        opts = [{"letter": o["letter"], "text": join_lines(o["lines"])} for o in g["options"]]
        assert [o["letter"] for o in opts] == ["a", "b", "c", "d"], (g, text_lines)
        out.append({"label": g["label"], "options": opts} if g["label"] else {"options": opts})
    return out


def paragraphs(text_lines):
    """Evidence or explanation cell as paragraphs: a new paragraph starts at '1)', '•', 'Keterangan', 'Kegiatan
    antara lain', 'Penghitungan', 'Rumus', 'Maka' and similar lead words."""
    lead = re.compile(r"^(\d\)|•|●|Keterangan|Kegiatan|Aspek|Jenis|Prosedur|Ragam|Penghitungan|Perhitungan|Rumus|"
                      r"Maka|Angka di|Simulasi|Total|Area|Contoh|Laporan|Dokumen|Fitur|Survei|Cukup jelas|"
                      r"Pilihan|Tenaga|Pegiat|Program|Unsur|Bukti)")
    paras = []
    for ln in text_lines:
        if not paras or lead.match(ln):
            paras.append([ln])
        else:
            paras[-1].append(ln)
    return [join_lines(p) for p in paras]


def parse_k157_part(pdf, first, last, label_col):
    """Rows of one part (penilaian or deskripsi) -> components with sub-aspects and indicators (raw lines)."""
    comps, comp, sub, ind = [], None, None, None
    by_header = {c[2]: c for c in K157_COMPONENTS}
    rows, score_rows = [], []
    for i in range(first - 1, last):
        for t in pdf.pages[i].extract_tables():
            for r in t:
                rows.append((i + 1, r))
    for page, r in rows:
        cells = [c if c is not None else "" for c in r]
        flat = [c for c in cells if c]
        if any("Total IK:" in c for c in cells):
            continue  # component header of the penilaian part; components are opened by the column header
        if comp is None and cells[0] != "No.":
            score_rows.append(cells)  # the score table before the first component (penilaian part)
            continue
        if cells[0] == "No.":
            header = next(c for c in cells[1:] if c.startswith("Aspek"))
            c = by_header[header]
            comp = {"no": c[0], "page": page, "sub_aspects": [], "indicators": []}
            comps.append(comp)
            sub = None
            continue
        if flat == [label_col] or flat == []:
            continue
        if len(cells) == 4:  # a page where the table lost its first column
            cells = [""] + cells
        if re.match(r"^\d\.\d$", cells[0]):
            sub = {"no": cells[0], "label": join_cell(cells[2]), "page": page}
            comp["sub_aspects"].append(sub)
            continue
        if cells[1].isdigit():
            ind = {"no": int(cells[1]), "sub_aspect": sub["no"] if sub else None, "page": page,
                   "q": cells[2].split("\n"), "opt": cells[3].split("\n"), "ev": cells[4].split("\n")}
            comp["indicators"].append(ind)
            continue
        assert ind is not None, (page, r)
        for key, cell in (("q", cells[2]), ("opt", cells[3]), ("ev", cells[4])):
            if cell:
                ind[key] += cell.split("\n")
    return comps, score_rows


def build_k157(pdf):
    parts, score_rows = {}, {}
    for name, (a, b) in K157_PARTS.items():
        parts[name], score_rows[name] = parse_k157_part(pdf, a, b, "Bukti Fisik" if name == "penilaian"
                                                        else "Penjelasan")
    want = [["NO.", "KOMPONEN PENILAIAN", "JUMLAH INDIKATOR KUNCI (IK)", "SKOR MAKSIMUM", "BOBOT"]]
    want += [[str(c[0]), c[1], str(c[3]), str(c[4]), str(c[5])] for c in K157_COMPONENTS]
    want += [["", "Jumlah"] + [str(x) for x in K157_TOTALS]]
    assert [[join_cell(x) for x in r] for r in score_rows["penilaian"]] == want, score_rows["penilaian"]
    assert score_rows["deskripsi"] == [], score_rows["deskripsi"]
    comps = []
    differences = []
    for c, d in zip(parts["penilaian"], parts["deskripsi"]):
        no, label, header, n_ik, max_score, weight = K157_COMPONENTS[c["no"] - 1]
        assert c["no"] == d["no"] and len(c["indicators"]) == n_ik == len(d["indicators"]), (c["no"], n_ik)
        assert [s["no"] for s in c["sub_aspects"]] == [s["no"] for s in d["sub_aspects"]], c["no"]
        comp = {"no": no, "label": label, "indicators_count": n_ik, "max_score": max_score, "weight": weight,
                "sub_aspects": [{"no": s["no"], "label": s["label"], "page": s["page"]} for s in c["sub_aspects"]],
                "sub_aspects_deskripsi": [s["label"] for s in d["sub_aspects"]], "indicators": []}
        assert max_score == 4 * n_ik
        for a, b in zip(c["indicators"], d["indicators"]):
            assert a["no"] == b["no"]
            ind = {"no": a["no"], "code": f"{no}.{a['no']}", "sub_aspect": a["sub_aspect"], "page": a["page"],
                   "question": join_lines(a["q"]), "option_groups": split_options(a["opt"]),
                   "evidence": paragraphs(a["ev"]), "explanation_page": b["page"],
                   "explanation": paragraphs(b["ev"])}
            q2, o2 = join_lines(b["q"]), split_options(b["opt"])
            if norm(q2) != norm(ind["question"]):
                ind["question_deskripsi"] = q2
                differences.append((ind["code"], "question"))
            if [[norm(o["text"]) for o in g["options"]] for g in o2] != \
                    [[norm(o["text"]) for o in g["options"]] for g in ind["option_groups"]]:
                ind["option_groups_deskripsi"] = o2
                differences.append((ind["code"], "options"))
            comp["indicators"].append(ind)
        if comp["sub_aspects_deskripsi"] == [s["label"] for s in comp["sub_aspects"]]:
            del comp["sub_aspects_deskripsi"]
        comps.append(comp)
    assert sum(c["indicators_count"] for c in comps) == K157_TOTALS[0]
    assert sum(c["max_score"] for c in comps) == K157_TOTALS[1]
    assert sum(c["weight"] for c in comps) == K157_TOTALS[2]
    return comps, differences

# ------------------------------------------------------------------ P25: Permendiknas 25/2008, library staff standard

P25_PAGES = 15
# Lampiran A: the three qualification routes, titles as printed (route 2's title wraps onto a second line).
P25_ROUTES = [("kepala_jalur_pendidik", "Kepala Perpustakaan Sekolah/Madrasah yang melalui Jalur Pendidik"),
              ("kepala_jalur_tenaga_kependidikan",
               "Kepala Perpustakaan Sekolah/Madrasah yang melalui Jalur Tenaga Kependidikan"),
              ("tenaga", "Tenaga Perpustakaan Sekolah/Madrasah")]
# Lampiran B: two competence tables (kepala, tenaga), each with six dimensions in this order.
P25_GROUPS = [("kepala", "Kepala Perpustakaan Sekolah/Madrasah"), ("tenaga", "Tenaga Perpustakaan Sekolah/Madrasah")]
P25_DIMENSIONS = [("manajerial", "Kompetensi Manajerial"),
                  ("pengelolaan_informasi", "Kompetensi Pengelolaan Informasi"),
                  ("kependidikan", "Kompetensi Kependidikan"), ("kepribadian", "Kompetensi Kepribadian"),
                  ("sosial", "Kompetensi Sosial"), ("pengembangan_profesi", "Kompetensi Pengembangan Profesi")]
# Expected shape: competences per dimension and sub-competences per competence, per group.
P25_SHAPE = {"kepala": [[4, 3, 4, 3, 3], [10, 5, 4, 2], [4, 3, 3, 6], [3, 6], [2, 2], [6, 3, 2]],
             "tenaga": [[4, 2, 3], [6, 5, 5, 2], [4, 3, 4, 5], [3, 6], [2, 2], [6, 3, 2]]}


def join_cell_p25(cell):
    """Join the lines of a P25 table cell: one space between lines, none after a line that ends with '/'
    ('sekolah/' + 'madrasah'); a space printed inside a line ('sekolah/ madrasah') is kept."""
    out = ""
    for ln in (cell or "").split("\n"):
        ln = re.sub(r"\s+", " ", ln).strip()
        if not ln:
            continue
        out = ln if not out else out + ("" if out.endswith("/") else " ") + ln
    return out


def parse_p25_kualifikasi(lines):
    """Lampiran A: the opening paragraph (when a head of library may be appointed) and the three routes, each with
    its lead text and lettered conditions."""
    p = parse_list(lines, kinds=("angka", "huruf"))
    assert len(p["items"]) == 3, p
    routes = []
    for (key, title), it in zip(P25_ROUTES, p["items"]):
        assert it["text"].startswith(title + " "), (title, it["text"])
        r = {"no": it["no"], "key": key, "title": title, "page": it["page"], "text": it["text"][len(title) + 1:]}
        if "items" in it:
            r["items"] = it["items"]
        routes.append(r)
    assert [len(r.get("items", [])) for r in routes] == [3, 2, 0], routes
    return {"page": p["page"], "text": p["text"], "routes": routes}


def parse_p25_kompetensi(tables):
    """Lampiran B: rows of the 3-column tables (DIMENSI KOMPETENSI | KOMPETENSI | SUB-KOMPETENSI); the header row
    repeats on every page. Numbering restarts at dimension 1 for the second table (tenaga)."""
    groups = []
    dim = comp = None
    for page, t in tables:
        for row in t:
            c1, c2, c3 = (join_cell_p25(c) for c in row)
            if c1 == "DIMENSI KOMPETENSI":
                assert (c2, c3) == ("KOMPETENSI", "SUB-KOMPETENSI"), row
                continue
            if c1:
                m = re.match(r"^(\d)\. (.+)$", c1)
                assert m, c1
                if m.group(1) == "1":
                    key, title = P25_GROUPS[len(groups)]
                    groups.append({"no": str(len(groups) + 1), "key": key, "title": title, "dimensions": []})
                dims = groups[-1]["dimensions"]
                assert m.group(1) == str(len(dims) + 1), c1
                dk, dl = P25_DIMENSIONS[len(dims)]
                assert m.group(2) == dl, (m.group(2), dl)
                dim = {"no": m.group(1), "key": dk, "label": m.group(2), "page": page, "competences": []}
                dims.append(dim)
                comp = None
            if c2:
                m = re.match(r"^(\d)\.(\d) (.+)$", c2)
                assert m and m.group(1) == dim["no"] and m.group(2) == str(len(dim["competences"]) + 1), c2
                comp = {"no": f"{m.group(1)}.{m.group(2)}", "page": page, "text": m.group(3), "sub_competences": []}
                dim["competences"].append(comp)
            m = re.match(r"^(\d)\.(\d)\.(\d{1,2}) (.+)$", c3)
            assert m and f"{m.group(1)}.{m.group(2)}" == comp["no"], (c3, comp and comp["no"])
            assert m.group(3) == str(len(comp["sub_competences"]) + 1), c3
            comp["sub_competences"].append({"no": f"{comp['no']}.{m.group(3)}", "page": page, "text": m.group(4)})
    assert [g["key"] for g in groups] == [k for k, _ in P25_GROUPS], groups
    for g in groups:
        shape = [[len(c["sub_competences"]) for c in d["competences"]] for d in g["dimensions"]]
        assert shape == P25_SHAPE[g["key"]], (g["key"], shape)
    return groups


def build_p25(pdf):
    assert len(pdf.pages) == P25_PAGES
    lines = page_lines(pdf, 1, P25_PAGES, ncols=3)
    txt = [ln for _, ln in lines]
    i, e = txt.index("Pasal 1"), txt.index("Ditetapkan di Jakarta")
    assert txt[e + 1] == "pada tanggal 11 Juni 2008", txt[e + 1]
    articles = parse_body(lines[i:e], definitions=())
    assert [a["ref"] for a in articles] == ["Pasal 1", "Pasal 2", "Pasal 3"], articles
    assert len(articles[0]["items"]) == 2, articles[0]
    a = txt.index("LAMPIRAN PERATURAN MENTERI PENDIDIKAN NASIONAL")
    ka, kb = txt.index("A. KUALIFIKASI"), txt.index("B. KOMPETENSI")
    heading = txt[a:ka]
    assert heading == ["LAMPIRAN PERATURAN MENTERI PENDIDIKAN NASIONAL", "NOMOR 25 TAHUN 2008 TANGGAL 11 JUNI 2008",
                       "STANDAR TENAGA PERPUSTAKAAN SEKOLAH/MADRASAH"], heading
    kualifikasi = parse_p25_kualifikasi(lines[ka + 1:kb])
    # the two competence tables are introduced by these lines, printed outside the tables
    assert txt[kb + 1:kb + 3] == [f"{n}. {t}" for n, (_, t) in enumerate(P25_GROUPS, 1)], txt[kb + 1:kb + 3]
    assert [pg for pg, _ in lines[kb + 1:kb + 3]] == [4, 10]
    kompetensi = parse_p25_kompetensi(page_tables(pdf, 4, P25_PAGES, ncols=3))
    return {"articles": articles, "heading": heading,
            "kualifikasi": dict(ref="A. KUALIFIKASI", **kualifikasi),
            "kompetensi": {"ref": "B. KOMPETENSI", "page": lines[kb][0], "groups": kompetensi}}

# ------------------------------------------------------------------ facts: the numbers apps use, per level
# Each level entry: (item path in that Lampiran, printed words that carry the value — one string or a list, all of
# which must occur in that item's text —, value). Path = "subsection/huruf/butir"; "*" applies to every level.
SD, SMP, SMA = "sd_mi", "smp_mts", "sma_smk_ma_mak"
LEVEL_KEYS = [SD, SMP, SMA]


def every(path, quote, value):
    return {k: (path, quote, value) for k in LEVEL_KEYS}


FACTS = [
    {"key": "koleksi_judul_min", "topic": "koleksi", "unit": "judul",
     "note": "Minimum size of the whole collection (all kinds), in titles.",
     "levels": every("3.3/b", "paling sedikit 1.000 (seribu) judul", {"min": 1000})},
    {"key": "buku_teks_utama", "topic": "koleksi", "unit": "eksemplar per mata pelajaran",
     "note": "Copies of each main textbook (buku teks utama) the library keeps; pupils' own copies are a separate "
             "rule (UU 43/2007 Pasal 23 ayat (2), BOSP book share in komponen-bosp).",
     "levels": every("3.3/a", "buku teks utama 2 (dua) eksemplar/mata pelajaran", {"min": 2})},
    {"key": "buku_panduan_guru", "topic": "koleksi", "unit": "eksemplar per mata pelajaran per guru",
     "levels": {SD: ("3.3/c", "buku panduan guru 1 (satu) eksemplar/mata pelajaran/guru mata pelajaran "
                               "bersangkutan", {"min": 1}),
                SMP: ("3.3/c", "buku panduan guru 1 (satu) eksemplar/mata pelajaran/guru mata pelajaran "
                               "bersangkutan", {"min": 1}),
                SMA: ("3.3/c", ["buku panduan guru 1 (satu) eksemplar/mata pelajaran/guru mata pelajaran "
                                "bersangkutan", "ditambah 1 (satu) eksemplar/mata pelajaran bersangkutan"],
                      {"min": 1, "plus_per_mata_pelajaran": 1})}},
    {"key": "pengayaan_fiksi_nonfiksi", "topic": "koleksi", "unit": "persen judul buku pengayaan",
     "note": "Share of fiction and non-fiction among the enrichment books (buku pengayaan).",
     "levels": {SD: ("3.3/d", "perbandingan 40% (empat puluh per seratus) fiksi dan 60% (enam puluh per seratus) "
                              "nonfiksi", {"fiksi": 40, "nonfiksi": 60}),
                SMP: ("3.3/d", "perbandingan 30% (tiga puluh per seratus) fiksi dan 70% (tujuh puluh per seratus) "
                               "nonfiksi", {"fiksi": 30, "nonfiksi": 70}),
                SMA: ("3.3/d", "perbandingan 25% (dua puluh lima per seratus) fiksi dan 75% (tujuh puluh lima per "
                               "seratus) nonfiksi", {"fiksi": 25, "nonfiksi": 75})}},
    {"key": "pengayaan_judul_per_rombel", "topic": "koleksi", "unit": "judul buku pengayaan",
     "note": "Minimum enrichment titles by number of rombongan belajar. The tiers start at 1 (SD/MI) or 3 (SMP and "
             "up) and end at 24 (SD/MI, SMP/MTs) or 27 (SMA/SMK/MA/MAK); schools outside the printed range have no "
             "printed minimum. The SMA tier 19–27 is printed without 'paling sedikit'.",
     "tiers": True,
     "levels": {SD: [("3.3/d/1", ["1 (satu) sampai dengan 6 (enam) rombongan belajar",
                                  "paling sedikit sebanyak 1.000 (seribu) judul"],
                      {"rombel_min": 1, "rombel_max": 6, "min": 1000}),
                     ("3.3/d/2", ["7 (tujuh) sampai dengan 12 (dua belas) rombongan belajar",
                                  "paling sedikit sebanyak 1.500 (seribu lima ratus) judul"],
                      {"rombel_min": 7, "rombel_max": 12, "min": 1500}),
                     ("3.3/d/3", ["13 (tiga belas) sampai dengan 24 (dua puluh empat) rombongan belajar",
                                  "paling sedikit sebanyak 2.000 (dua ribu) judul"],
                      {"rombel_min": 13, "rombel_max": 24, "min": 2000})],
                SMP: [("3.3/d/1", ["3 (tiga) sampai dengan 6 (enam) rombongan belajar",
                                   "paling sedikit sebanyak 1.000 (seribu) judul"],
                       {"rombel_min": 3, "rombel_max": 6, "min": 1000}),
                      ("3.3/d/2", ["7 (tujuh) sampai dengan 12 (dua belas) rombongan belajar",
                                   "paling sedikit sebanyak 1.500 (seribu lima ratus) judul"],
                       {"rombel_min": 7, "rombel_max": 12, "min": 1500}),
                      ("3.3/d/3", ["13 (tiga belas) sampai dengan 18 (delapan belas) rombongan belajar",
                                   "paling sedikit sebanyak 2.000 (dua ribu)"],
                       {"rombel_min": 13, "rombel_max": 18, "min": 2000}),
                      ("3.3/d/4", ["19 (sembilan belas) sampai dengan 24 (dua puluh empat) rombongan belajar",
                                   "paling sedikit sebanyak 2.500 (dua ribu lima ratus) judul"],
                       {"rombel_min": 19, "rombel_max": 24, "min": 2500})],
                SMA: [("3.3/d/1", ["3 (tiga) sampai dengan 6 (enam) rombongan belajar",
                                   "paling sedikit sebanyak 1.000 (seribu) judul"],
                       {"rombel_min": 3, "rombel_max": 6, "min": 1000}),
                      ("3.3/d/2", ["7 (tujuh) sampai dengan 12 (dua belas) rombongan belajar",
                                   "paling sedikit sebanyak 1.500 (seribu lima ratus) judul"],
                       {"rombel_min": 7, "rombel_max": 12, "min": 1500}),
                      ("3.3/d/3", ["13 (tiga belas) sampai dengan 18 (delapan belas) rombongan belajar",
                                   "paling sedikit sebanyak 2.000 (dua ribu)"],
                       {"rombel_min": 13, "rombel_max": 18, "min": 2000}),
                      ("3.3/d/4", ["19 (Sembilan belas) sampai dengan 27 (dua puluh tujuh) rombongan belajar",
                                   "disediakan sebanyak 2.500 (dua ribu lima ratus) judul"],
                       {"rombel_min": 19, "rombel_max": 27, "min": 2500})]}},
    {"key": "referensi_jenis_min", "topic": "koleksi", "unit": "jenis",
     "levels": {SD: ("3.3/e", "koleksi referensi paling sedikit 4 (empat) jenis", {"min": 4}),
                SMP: ("3.3/e", "buku referensi paling sedikit 5 (lima) jenis", {"min": 5}),
                SMA: ("3.3/e", "koleksi referensi paling sedikit 5 (lima) jenis", {"min": 5})}},
    {"key": "referensi_wajib", "topic": "koleksi", "unit": "jenis koleksi referensi",
     "levels": {SD: ("3.2/c", "ensiklopedia, kamus, buku pedoman, dan globe",
                     {"items": ["ensiklopedia", "kamus", "buku pedoman", "globe"]}),
                SMP: ("3.2/c", "ensiklopedia, kamus, buku pedoman, biografi, dan globe",
                      {"items": ["ensiklopedia", "kamus", "buku pedoman", "biografi", "globe"]}),
                SMA: ("3.2/c", "ensiklopedia, kamus, buku pedoman, biografi, dan globe",
                      {"items": ["ensiklopedia", "kamus", "buku pedoman", "biografi", "globe"]})}},
    {"key": "terbitan_berkala_judul_min", "topic": "koleksi", "unit": "judul",
     "levels": {SD: ("3.3/f", "media cetak terbitan berkala paling sedikit 2 (dua) judul", {"min": 2}),
                SMP: ("3.3/f", "media cetak terbitan berkala paling sedikit 2 (dua) judul", {"min": 2}),
                SMA: ("3.3/f", "media cetak terbitan berkala paling sedikit 3 (tiga) judul", {"min": 3})}},
    {"key": "alat_peraga_jenis_min", "topic": "koleksi", "unit": "jenis",
     "levels": {SD: ("3.3/g", "alat peraga, praktik, dan/atau permainan paling sedikit 3 (tiga) jenis", {"min": 3}),
                SMP: ("3.3/g", "alat peraga, praktik, dan/atau permainan paling sedikit 3 (tiga) jenis", {"min": 3}),
                SMA: ("3.3/g", "alat peraga dan praktik, dan/atau permainan paling sedikit 3 (tiga) jenis",
                      {"min": 3})}},
    {"key": "kebijakan_pengembangan_koleksi_tinjau", "topic": "koleksi", "unit": "tahun",
     "note": "The written collection development policy is reviewed at least every 4 years.",
     "levels": every("3.4/b", "ditinjau paling sedikit setiap 4 (empat) tahun", {"every_years_max": 4})},
    {"key": "kebijakan_pengembangan_koleksi_isi", "topic": "koleksi", "unit": "unsur",
     "levels": every("3.4/c", "peta kebutuhan pemustaka, seleksi, pengadaan, pengorganisasian, cacah ulang, dan "
                              "penyiangan koleksi Perpustakaan",
                     {"items": ["peta kebutuhan pemustaka", "seleksi", "pengadaan", "pengorganisasian",
                                "cacah ulang", "penyiangan koleksi Perpustakaan"]})},
    {"key": "pengadaan_cara", "topic": "koleksi", "unit": "cara",
     "levels": every("3.4/d", "pembelian, tukar-menukar, dan terbitan lokal",
                     {"items": ["pembelian", "tukar-menukar", "terbitan lokal"]})},
    {"key": "penambahan_koleksi_per_tahun", "topic": "koleksi", "unit": "persen per tahun",
     "note": "Yearly growth by collection size in titles. A collection under 1.000 titles is below the minimum "
             "(koleksi_judul_min); no growth rate is printed for it.",
     "tiers": True,
     "levels": {lv: [(f"3.5/{n}", ["1.000 (seribu)", "1.500 (seribu lima ratus) judul",
                                    "paling sedikit 10% (sepuluh per seratus)"],
                      {"judul_min": 1000, "judul_max": 1500, "percent_min": 10}),
                     (f"3.5/{m}", ["1.501 (seribu lima ratus satu) – 2.000 (dua ribu) judul",
                                   "paling sedikit 8% (delapan per seratus)"],
                      {"judul_min": 1501, "judul_max": 2000, "percent_min": 8}),
                     (f"3.5/{o}", ["lebih dari 2.000 (dua ribu) judul", "paling sedikit 6% (enam per seratus)"],
                      {"judul_more_than": 2000, "percent_min": 6})]
                for lv, (n, m, o) in ((SD, "abc"), (SMP, "123"), (SMA, "abc"))}},
    {"key": "standar_pengolahan", "topic": "koleksi", "unit": "pedoman",
     "note": "Cataloguing follows Peraturan Pengatalogan Indonesia, classification follows the Dewey Decimal "
             "Classification, subjects follow a pedoman tajuk subjek.",
     "levels": every("3.6/b", ["Peraturan Pengatalogan Indonesia", "bagan klasifikasi Dewey (Dewey Decimal "
                               "Classification)", "pedoman tajuk subjek"],
                     {"items": ["Peraturan Pengatalogan Indonesia", "Dewey Decimal Classification",
                                "pedoman tajuk subjek"]})},
    {"key": "kelengkapan_koleksi", "topic": "koleksi", "unit": "kelengkapan",
     "levels": every("3.6/d", "nomor panggil, slip pengembalian (due date slip), barcode, RFID, dan lain-lain",
                     {"items": ["nomor panggil", "slip pengembalian (due date slip)", "barcode", "RFID"],
                      "open_list": True})},
    {"key": "cacah_ulang_penyiangan", "topic": "koleksi", "unit": "kali per tahun",
     "note": "Stock-taking (cacah ulang) and weeding at least once every 3 years.",
     "levels": every("3.7/a", "paling sedikit 1 (satu) kali dalam 3 (tiga) tahun", {"min": 1, "per_years": 3})},
    {"key": "luas_ruang", "topic": "sarana_prasarana", "unit": "ruang kelas",
     "levels": every("4.2/a", "paling sedikit sama dengan luas 1 (satu) ruang kelas", {"min_classrooms": 1})},
    {"key": "area_ruang", "topic": "sarana_prasarana", "unit": "area",
     "levels": every("4.2/b", "area koleksi, area baca, area kreativitas, area kerja, dan area multimedia",
                     {"items": ["area koleksi", "area baca", "area kreativitas", "area kerja", "area multimedia"]})},
    {"key": "jam_layanan_per_minggu", "topic": "pelayanan", "unit": "jam per minggu",
     "levels": {SD: ("5.2", "paling sedikit 30 (tiga puluh) jam per minggu", {"min": 30}),
                SMP: ("5.2", "paling sedikit 35 (tiga puluh lima) jam per minggu", {"min": 35}),
                SMA: ("5.2", "paling sedikit 35 (tiga puluh lima) jam per minggu", {"min": 35})}},
    {"key": "jenis_layanan_min", "topic": "pelayanan", "unit": "jenis pelayanan",
     "levels": every("5.3", ["pelayanan baca di tempat, pelayanan sirkulasi, pelayanan referensi",
                             "pelayanan literasi informasi"],
                     {"items": ["pelayanan baca di tempat", "pelayanan sirkulasi", "pelayanan referensi",
                                "pelayanan literasi informasi"]})},
    {"key": "survei_pemustaka", "topic": "pelayanan", "unit": "survei",
     "levels": every("5.4", "survei kebutuhan layanan pemustaka dan survei kepuasan pemustaka",
                     {"items": ["survei kebutuhan layanan pemustaka", "survei kepuasan pemustaka"]})},
    {"key": "laman_fitur_min", "topic": "pelayanan", "unit": "fitur",
     "levels": every("5.5/c", ["paling sedikit 4 (empat) fitur", "profil Perpustakaan, OPAC, informasi layanan "
                               "Perpustakaan, dan nomor kontak/surat elektronik Perpustakaan"],
                     {"min": 4, "items": ["profil Perpustakaan", "OPAC", "informasi layanan Perpustakaan",
                                          "nomor kontak/surat elektronik Perpustakaan"]})},
    {"key": "laporan_kunjungan_peminjaman", "topic": "pelayanan", "unit": "laporan",
     "note": "The library reports visits (on site and online) and borrowed books; no frequency is printed here "
             "(the yearly report is 8.5).",
     "levels": every("5.7", "laporan data kunjungan Perpustakaan (onsite dan online) dan data buku yang dipinjam",
                     {"items": ["data kunjungan Perpustakaan (onsite dan online)", "data buku yang dipinjam"]})},
    {"key": "promosi_per_tahun", "topic": "pelayanan", "unit": "kali per tahun",
     "levels": {SD: ("5.8", "paling sedikit 4 (empat) kali dalam 1 (satu) tahun", {"min": 4}),
                SMP: ("5.8/b", "paling sedikit 7 (tujuh) kali dalam 1 (satu) tahun", {"min": 7}),
                SMA: ("5.8/b", "paling sedikit 8 (delapan) kali dalam 1 (satu) tahun", {"min": 8})}},
    {"key": "tenaga_jumlah", "topic": "tenaga", "unit": "orang",
     "note": "Staff count by rombongan belajar. SD/MI: at least 3 above 6 rombel; 6 or fewer may have 1 with "
             "library competence. SMP and up: at least 3 above 3 rombel; 3 rombel may have 1. Who the staff are "
             "(a teacher with an extra task, a librarian, a technician) is not set here; see pending "
             "(Permendiknas 25/2008).",
     "levels": {SD: ("6.1/a", ["paling sedikit 3 (tiga) orang tenaga Perpustakaan untuk sekolah yang lebih dari 6 "
                               "(enam) rombongan belajar", "6 (enam) rombongan belajar atau kurang, dapat memiliki 1 "
                               "(satu) tenaga Perpustakaan"],
                     {"min": 3, "if_rombel_more_than": 6, "otherwise_may": 1}),
                SMP: ("6.1/a", ["paling sedikit 3 (tiga) orang tenaga Perpustakaan untuk sekolah yang lebih dari 3 "
                                "(tiga) rombongan belajar", "3 (tiga) rombongan belajar dapat memiliki 1 (satu) "
                                "tenaga Perpustakaan"],
                      {"min": 3, "if_rombel_more_than": 3, "otherwise_may": 1}),
                SMA: ("6.1/a", ["paling sedikit 3 (tiga) orang tenaga Perpustakaan untuk sekolah yang lebih dari 3 "
                                "(tiga) rombongan belajar", "3 (tiga) rombongan belajar dapat memiliki 1 (satu) "
                                "tenaga Perpustakaan"],
                      {"min": 3, "if_rombel_more_than": 3, "otherwise_may": 1})}},
    {"key": "kepala_perpustakaan_syarat_angkat", "topic": "tenaga", "unit": "syarat",
     "note": "A school MAY appoint a head of library when all three conditions hold. Permendiknas 25/2008 prints "
             "the same three conditions (kepala_perpustakaan_syarat_angkat_p25).",
     "levels": every("6.1/b", ["lebih dari 1 (satu) orang", "lebih dari 6 (enam) rombongan belajar (rombel)",
                               "koleksi minimal 1.000 (seribu) judul"],
                     {"tenaga_more_than": 1, "rombel_more_than": 6, "koleksi_judul_min": 1000})},
    {"key": "kualifikasi_kepala_perpustakaan", "topic": "tenaga", "unit": "jenjang pendidikan",
     "note": "P4's qualification. Permendiknas 25/2008 sets routes of its own (kepala_perpustakaan_jalur_pendidik, "
             "kepala_perpustakaan_jalur_tenaga_kependidikan); staff_standard.relation_to_p4 says how the two relate.",
     "levels": every("6.2/a", ["paling rendah memiliki kualifikasi pendidikan diploma tiga (D3) di bidang ilmu "
                               "Perpustakaan dan informasi", "diploma tiga (D3) bidang lain yang sudah memperoleh "
                               "sertifikat pendidikan dan pelatihan di bidang ilmu Perpustakaan dan informasi"],
                     {"min": "D3", "or": "D3 lain + sertifikat diklat perpustakaan"})},
    {"key": "kualifikasi_tenaga_perpustakaan", "topic": "tenaga", "unit": "jenjang pendidikan",
     "note": "P4's qualification. Permendiknas 25/2008 asks for SMA or equivalent with a certificate "
             "(kualifikasi_tenaga_perpustakaan_p25); staff_standard.relation_to_p4 says how the two relate.",
     "levels": every("6.3/a", ["paling rendah memiliki kualifikasi pendidikan diploma tiga (D3) di bidang ilmu "
                               "Perpustakaan dan informasi", "diploma tiga (D3) bidang lain yang sudah memperoleh "
                               "sertifikat pendidikan dan pelatihan di bidang ilmu Perpustakaan dan informasi"],
                     {"min": "D3", "or": "D3 lain + sertifikat diklat perpustakaan"})},
    # Permendiknas 25/2008 (source P25): one text for every level; paths into its Lampiran A
    {"key": "kepala_perpustakaan_jalur_pendidik", "source": "P25", "topic": "tenaga", "unit": "syarat",
     "note": "Permendiknas 25/2008: a teacher (jalur pendidik) may head the school library when all three "
             "conditions hold. The masa kerja is printed without saying where it was served (route 2 says 'di "
             "perpustakaan sekolah/madrasah'). The certificate must come from a body set by the government; the "
             "text names none. P4's own qualification: kualifikasi_kepala_perpustakaan.",
     "levels": every("A/1", ["Berkualifikasi serendah-rendahnya diploma empat (D4) atau sarjana (S1)",
                             "Memiliki sertifikat kompetensi pengelolaan perpustakaan sekolah/madrasah dari lembaga "
                             "yang ditetapkan oleh pemerintah", "Masa kerja minimal 3 (tiga) tahun"],
                     {"all_of": True, "min_qualification": ["D4", "S1"],
                      "certificate": "sertifikat kompetensi pengelolaan perpustakaan sekolah/madrasah",
                      "masa_kerja_min_years": 3})},
    {"key": "kepala_perpustakaan_jalur_tenaga_kependidikan", "source": "P25", "topic": "tenaga", "unit": "syarat",
     "note": "Permendiknas 25/2008: a non-teaching staff member (jalur tenaga kependidikan) may head the library "
             "when one of the two conditions holds. Route a is printed 'bagi pustakawan'.",
     "levels": every("A/2", ["Berkualifikasi diploma dua (D2) Ilmu Perpustakaan dan Informasi bagi pustakawan "
                             "dengan masa kerja minimal 4 tahun", "Berkualifikasi diploma dua (D2) non-Ilmu "
                             "Perpustakaan dan Informasi dengan sertifikat kompetensi pengelolaan perpustakaan "
                             "sekolah/madrasah", "masa kerja minimal 4 tahun di perpustakaan sekolah/madrasah"],
                     {"one_of": [{"qualification": "D2 Ilmu Perpustakaan dan Informasi", "masa_kerja_min_years": 4},
                                 {"qualification": "D2 non-Ilmu Perpustakaan dan Informasi",
                                  "certificate": "sertifikat kompetensi pengelolaan perpustakaan sekolah/madrasah",
                                  "masa_kerja_min_years": 4,
                                  "masa_kerja_at": "perpustakaan sekolah/madrasah"}]})},
    {"key": "kualifikasi_tenaga_perpustakaan_p25", "source": "P25", "topic": "tenaga", "unit": "orang; jenjang",
     "note": "Permendiknas 25/2008: at least one library staff member with SMA or equivalent and a certificate. "
             "P4's own qualification (D3) and staff numbers: kualifikasi_tenaga_perpustakaan, tenaga_jumlah.",
     "levels": every("A/3", ["sekurang-kurangnya satu tenaga perpustakaan sekolah/madrasah yang berkualifikasi SMA "
                             "atau yang sederajat", "bersertifikat kompetensi pengelolaan perpustakaan "
                             "sekolah/madrasah dari lembaga yang ditetapkan oleh pemerintah"],
                     {"min": 1, "min_qualification": "SMA atau yang sederajat",
                      "certificate": "sertifikat kompetensi pengelolaan perpustakaan sekolah/madrasah"})},
    {"key": "kepala_perpustakaan_syarat_angkat_p25", "source": "P25", "topic": "tenaga", "unit": "syarat",
     "note": "The same three conditions as P4 6.1 b (kepala_perpustakaan_syarat_angkat), printed in words.",
     "levels": every("A", ["lebih dari satu orang", "lebih dari enam rombongan belajar (rombel)",
                           "koleksi minimal 1000 (seribu) judul materi perpustakaan"],
                     {"tenaga_more_than": 1, "rombel_more_than": 6, "koleksi_judul_min": 1000})},
    {"key": "pkb_kepala_per_tahun", "topic": "tenaga", "unit": "kali per tahun",
     "levels": {SD: ("6.2/d", "paling sedikit 1 (satu) kali dalam 1 (satu) tahun", {"min": 1}),
                SMP: ("6.2/d", "paling sedikit 1 (satu) kali dalam 1 (satu) tahun", {"min": 1}),
                SMA: ("6.2/d", "paling sedikit 2 (dua) kali dalam 1 (satu) tahun", {"min": 2})}},
    {"key": "pkb_tenaga_per_tahun", "topic": "tenaga", "unit": "kali per tahun",
     "levels": {SD: ("6.3/c", "paling sedikit 1 (satu) kali dalam 1 (satu) tahun", {"min": 1}),
                SMP: ("6.3/c", "paling sedikit 2 (dua) kali dalam 1 (satu) tahun", {"min": 2}),
                SMA: ("6.3/c", "paling sedikit 2 (dua) kali dalam 1 (satu) tahun", {"min": 2})}},
    {"key": "pendirian", "topic": "penyelenggaraan", "unit": "penetapan",
     "note": "The library is set up by a decision of at least the head of school (SK pendirian).",
     "levels": {lv: ("7.2", f"paling rendah oleh kepala {short}", {"by_at_least": "kepala sekolah"})
                for lv, short in ((SD, "SD/MI"), (SMP, "SMP/MTs"), (SMA, "SMA/SMK/MA/MAK"))}},
    {"key": "npp", "topic": "penyelenggaraan", "unit": "sertifikat",
     "note": "The library is registered with Perpustakaan Nasional: Nomor Pokok Perpustakaan (NPP) certificate.",
     "levels": every("7.3", "sertifikat Nomor Pokok Perpustakaan (NPP)", {"required": True})},
    {"key": "kebijakan_wajib", "topic": "penyelenggaraan", "unit": "kebijakan",
     "levels": every("7.5/b", "kebijakan pengembangan koleksi Perpustakaan, kebijakan pengorganisasian bahan "
                              "Perpustakaan, dan kebijakan pelayanan Perpustakaan",
                     {"items": ["kebijakan pengembangan koleksi Perpustakaan",
                                "kebijakan pengorganisasian bahan Perpustakaan", "kebijakan pelayanan Perpustakaan"]})},
    {"key": "anggaran_persen_min", "topic": "pengelolaan", "unit": "persen",
     "note": "At least 5% of the school's total budget excluding staff, maintenance and building upkeep. UU 43/2007 "
             "Pasal 23 ayat (6) and PP 24/2014 Pasal 83 huruf f word the base differently (law).",
     "levels": every("8.3/a", "paling sedikit 5% (lima per seratus) dari total anggaran sekolah di luar belanja "
                              "pegawai, pemeliharaan, dan perawatan gedung", {"min": 5})},
    {"key": "laporan_tahunan", "topic": "pengelolaan", "unit": "kali per tahun",
     "levels": {lv: ("8.5/d", ["paling sedikit dilakukan 1 (satu) kali dalam 1 (satu) tahun",
                               f"disampaikan kepada kepala {short}"], {"min": 1, "to": "kepala sekolah"})
                for lv, short in ((SD, "SD/MI"), (SMP, "SMP/MTs"), (SMA, "SMA/SMK/MA/MAK"))}},
    {"key": "program_inovasi_min", "topic": "inovasi_kreativitas", "unit": "program",
     "levels": every("9.2", "paling sedikit 2 (dua) program inovasi dan/atau kreativitas", {"min": 2})},
    {"key": "keunikan_min", "topic": "inovasi_kreativitas", "unit": "keunikan",
     "levels": every("9.3", "paling sedikit memiliki 2 (dua) keunikan", {"min": 2})},
    {"key": "prestasi_min", "topic": "inovasi_kreativitas", "unit": "kali dalam 3 tahun",
     "levels": every("9.4/c", "paling sedikit 3 (tiga) kali dalam kurun waktu 3 (tiga) tahun",
                     {"min": 3, "per_years": 3})},
    {"key": "kegemaran_membaca_ukuran", "topic": "kegemaran_membaca", "unit": "ukuran",
     "note": "What the yearly reading-interest measurement counts at least; a loan and visit log gives all three.",
     "levels": every("10/b", ["persentase peningkatan jumlah kunjungan pemustaka ke Perpustakaan",
                              "frekuensi kunjungan pemustaka (offline dan online) ke Perpustakaan",
                              "jumlah koleksi yang dipinjam"],
                     {"items": ["persentase peningkatan jumlah kunjungan pemustaka ke Perpustakaan",
                                "frekuensi kunjungan pemustaka (offline dan online) ke Perpustakaan",
                                "jumlah koleksi yang dipinjam"]})},
    {"key": "kegemaran_membaca_kegiatan", "topic": "kegemaran_membaca", "unit": "kegiatan",
     "note": "Required visits to the library plus at least one other activity; the examples differ by level.",
     "levels": {SD: ("10/e", ["wajib kunjung Perpustakaan dan 1 (satu) kegiatan lain", "bercerita, membaca "
                              "nyaring, review bacaan, lomba mengeja, dan kompetisi membaca"],
                     {"wajib_kunjung": True, "other_min": 1,
                      "examples": ["bercerita", "membaca nyaring", "review bacaan", "lomba mengeja",
                                   "kompetisi membaca"]}),
                SMP: ("10/e", ["wajib kunjung Perpustakaan dan 1 (satu) kegiatan lain", "bercerita, review bacaan, "
                               "dan kompetisi membaca"],
                      {"wajib_kunjung": True, "other_min": 1,
                       "examples": ["bercerita", "review bacaan", "kompetisi membaca"]}),
                SMA: ("10/e", ["wajib kunjung Perpustakaan dan 1 (satu) kegiatan lain", "review bacaan, membuat "
                               "sinopsis, menulis artikel, dan kompetisi membaca"],
                      {"wajib_kunjung": True, "other_min": 1,
                       "examples": ["review bacaan", "membuat sinopsis", "menulis artikel", "kompetisi membaca"]})}},
    {"key": "iplm_ukuran", "topic": "iplm", "unit": "ukuran",
     "note": "The four measures of the indeks pembangunan literasi masyarakat at school level; the first three are "
             "ratios an app can compute from members, collection, staff and loans per class.",
     "levels": every("11/b", ["rasio jumlah anggota Perpustakaan terhadap ketersediaan buku tercetak dan buku "
                              "elektronik", "rasio tenaga Perpustakaan terhadap keseluruhan anggota Perpustakaan",
                              "pemerataan akses layanan Perpustakaan untuk pemustaka di semua jenjang dan kelas",
                              "jumlah kegiatan Perpustakaan yang melibatkan pemustaka"],
                     {"items": ["rasio jumlah anggota Perpustakaan terhadap ketersediaan buku tercetak dan buku "
                                "elektronik", "rasio tenaga Perpustakaan terhadap keseluruhan anggota Perpustakaan",
                                "pemerataan akses layanan Perpustakaan untuk pemustaka di semua jenjang dan kelas",
                                "jumlah kegiatan Perpustakaan yang melibatkan pemustaka"]})},
]

# ------------------------------------------------------------------ UU 43/2007 and PP 24/2014 (typed, checked)

LAW = [
    {"doc": "UU43", "ref": "Pasal 23", "heading": "Perpustakaan Sekolah/Madrasah", "page": 14, "items": [
        ("(1)", "Setiap sekolah/madrasah menyelenggarakan perpustakaan yang memenuhi standar nasional perpustakaan "
                "dengan memperhatikan Standar Nasional Pendidikan."),
        ("(2)", "Perpustakaan sebagaimana dimaksud pada ayat (1) wajib memiliki koleksi buku teks pelajaran yang "
                "ditetapkan sebagai buku teks wajib pada satuan pendidikan yang bersangkutan dalam jumlah yang "
                "mencukupi untuk melayani semua peserta didik dan pendidik."),
        ("(3)", "Perpustakaan sebagaimana dimaksud pada ayat (1) mengembangkan koleksi lain yang mendukung "
                "pelaksanaan kurikulum pendidikan."),
        ("(4)", "Perpustakaan sekolah/madrasah melayani peserta didik pendidikan kesetaraan yang dilaksanakan di "
                "lingkungan satuan pendidikan yang bersangkutan."),
        ("(5)", "Perpustakaan sekolah/madrasah mengembangkan layanan perpustakaan berbasis teknologi informasi dan "
                "komunikasi."),
        ("(6)", "Sekolah/madrasah mengalokasikan dana paling sedikit 5% dari anggaran belanja operasional "
                "sekolah/madrasah atau belanja barang di luar belanja pegawai dan belanja modal untuk pengembangan "
                "perpustakaan."),
    ], "explanation": "Cukup jelas."},
    {"doc": "UU43", "ref": "Pasal 29", "heading": "Tenaga Perpustakaan", "page": 17, "items": [
        ("(1)", "Tenaga perpustakaan terdiri atas pustakawan dan tenaga teknis perpustakaan."),
        ("(2)", "Pustakawan sebagaimana dimaksud pada ayat (1) harus memenuhi kualifikasi sesuai dengan standar "
                "nasional perpustakaan."),
        ("(3)", "Tugas tenaga teknis perpustakaan sebagaimana dimaksud pada ayat (1) dapat dirangkap oleh pustakawan "
                "sesuai dengan kondisi perpustakaan yang bersangkutan."),
    ], "explanation": "Ayat (1) Yang dimaksud dengan tenaga teknis perpustakaan adalah tenaga non-pustakawan yang "
                      "secara teknis mendukung pelaksanaan fungsi perpustakaan, misalnya, tenaga teknis komputer, "
                      "tenaga teknis audio-visual, dan tenaga teknis ketatausahaan."},
    {"doc": "PP24", "ref": "Pasal 12", "heading": "Jenis koleksi", "items": [
        ("(4)", "Koleksi nonfiksi perpustakaan sekolah/madrasah terdiri atas buku teks pelajaran, bacaan umum, "
                "referensi, dan terbitan berkala."),
        ("(7)", "Selain koleksi sebagaimana dimaksud pada ayat (3) dan ayat (4), perpustakaan umum dan perpustakaan "
                "sekolah/madrasah dapat menambah alat peraga, praktik, dan/atau permainan."),
    ], "explanation": "Yang dimaksud dengan “fiksi” adalah suatu karya yang mengungkap realitas kehidupan sehingga "
                      "mampu mengembangkan daya imajinasi. Yang dimaksud dengan “nonfiksi” adalah suatu karya yang "
                      "dibuat berdasarkan data dan fakta.", "explanation_ref": "Penjelasan Pasal 12 ayat (1)"},
    {"doc": "PP24", "ref": "Pasal 13", "heading": "Jumlah koleksi", "items": [
        ("(2)", "Jumlah koleksi pada setiap perpustakaan sekolah/ madrasah paling sedikit sesuai dengan standar yang "
                "ditetapkan dalam standar nasional pendidikan."),
        ("(4)", "Jumlah koleksi sebagaimana dimaksud pada ayat (1), ayat (2), dan ayat (3), harus memenuhi rasio "
                "kecukupan antara koleksi dan pemustaka."),
    ]},
    {"doc": "PP24", "ref": "Pasal 14", "heading": "Pengembangan koleksi", "items": [
        ("(2)", "Kebijakan pengembangan koleksi sebagaimana dimaksud pada ayat (1) harus ditinjau paling sedikit "
                "setiap 4 (empat) tahun."),
        ("(3)", "Kebijakan pengembangan koleksi sebagaimana dimaksud pada ayat (1) mencakup seleksi, pengadaan, "
                "pengolahan, dan penyiangan bahan perpustakaan."),
        ("(4)", "Kebijakan pengembangan koleksi disusun secara tertulis sebagai pedoman pengembangan koleksi "
                "perpustakan yang ditetapkan oleh Kepala Perpustakaan."),
        ("(5)", "Dalam pengembangan koleksi, setiap perpustakaan harus menambah koleksi perpustakaan per tahun sesuai "
                "dengan kebutuhan pemustaka."),
    ]},
    {"doc": "PP24", "ref": "Pasal 40", "heading": "Kepala perpustakaan", "items": [
        ("(2)", "Kriteria kepala perpustakaan khusus dan perpustakaan sekolah/madrasah ditetapkan sesuai dengan "
                "ketentuan peraturan perundang-undangan."),
    ]},
    {"doc": "PP24", "ref": "Pasal 83", "heading": "Kewajiban sekolah/madrasah",
     "text": "Setiap sekolah/madrasah berkewajiban untuk:", "items": [
        ("a.", "menyelenggarakan perpustakaan yang memenuhi standar nasional perpustakaan dengan memperhatikan "
               "Standar Nasional Pendidikan;"),
        ("b.", "memiliki koleksi buku teks pelajaran yang ditetapkan sebagai buku teks wajib pada satuan pendidikan "
               "yang bersangkutan dalam jumlah yang mencukupi untuk melayani semua peserta didik dan pendidik;"),
        ("c.", "mengembangkan koleksi lain yang mendukung pelaksanaan kurikulum pendidikan;"),
        ("d.", "melayani peserta didik pendidikan kesetaraan yang dilaksanakan di lingkungan satuan pendidikan yang "
               "bersangkutan; dan"),
        ("e.", "mengembangkan layanan perpustakaan berbasis teknologi informasi dan komunikasi;"),
        ("f.", "mengalokasikan dana paling sedikit 5% (lima persen) dari anggaran belanja operasional "
               "sekolah/madrasah atau belanja barang di luar belanja pegawai dan belanja modal untuk pengembangan "
               "perpustakaan."),
    ], "explanation": "Cukup jelas."},
    {"doc": "PP24", "ref": "Pasal 84", "heading": "Alokasi dana", "items": [
        ("(1)", "Alokasi dana untuk pengembangan perpustakaan sekolah/madrasah sebagaimana dimaksud dalam Pasal 83 "
                "huruf f dilaksanakan sesuai dengan ketentuan peraturan perundang-undangan."),
        ("(2)", "Ketentuan mengenai pengembangan perpustakaan sekolah/madrasah sebagaimana dimaksud pada ayat (1) "
                "diatur dalam Peraturan Kepala Perpustakaan Nasional."),
    ], "explanation": "Cukup jelas."},
    {"doc": "PP24", "ref": "Pasal 86", "heading": "Sanksi administratif",
     "text": "Sekolah/madrasah dan perguruan tinggi yang tidak melaksanakan kewajiban sebagaimana dimaksud dalam "
             "Pasal 83, Pasal 84 atau Pasal 85 dikenai sanksi administratif berupa:", "items": [
        ("a.", "teguran lisan;"), ("b.", "teguran tertulis; dan"), ("c.", "pemberhentian bantuan pembinaan.")]},
    {"doc": "PP24", "ref": "Pasal 87", "heading": "Pemberi sanksi", "items": [
        ("(1)", "Sanksi sebagaimana dimaksud dalam Pasal 86 untuk perpustakaan sekolah diberikan oleh dinas "
                "pendidikan provinsi atau dinas pendidikan kabupaten/kota sesuai dengan kewenangan masing-masing."),
        ("(2)", "Sanksi sebagaimana dimaksud dalam Pasal 86 untuk perpustakaan madrasah diberikan oleh Kantor Wilayah "
                "Kementerian Agama provinsi atau Kantor Kementerian Agama kabupaten/kota sesuai dengan kewenangan "
                "masing-masing."),
    ]},
]
LAW_DOCS = {
    "UU43": {"title": "Undang-Undang Republik Indonesia Nomor 43 Tahun 2007 tentang Perpustakaan",
             "set": "2007-11-01", "promulgated": "2007-11-01", "gazette": "LN 2007/129, TLN 4774",
             "copy": "SALINAN of the Sekretariat Negara (Biro Peraturan Perundang-undangan), JDIH BKN"},
    "PP24": {"title": "Peraturan Pemerintah Republik Indonesia Nomor 24 Tahun 2014 tentang Pelaksanaan "
                      "Undang-Undang Nomor 43 Tahun 2007 tentang Perpustakaan",
             "set": "2014-04-14", "promulgated": "2014-04-14", "gazette": "LN 2014/76, TLN 5531",
             "copy": "full-text HTML and Penjelasan PDF of JDIH Kementerian Keuangan"},
}

# ------------------------------------------------------------------ what the standards leave to the school

SCHOOL_DECIDES = [
    {"topic": "loan rules", "basis": "P4 Lampiran 7.5 (kebijakan pelayanan, prosedur)",
     "note": "Loan period, how many items a member may borrow, renewals, reminders and any fine are not set by any "
             "source here; the school sets them in its kebijakan pelayanan and procedures (approved by the head of "
             "school). Apps ship editable defaults and show them as the school's own rules."},
    {"topic": "opening hours", "basis": "P4 Lampiran 5.2",
     "note": "Only the weekly minimum is set (30 hours SD/MI, 35 hours SMP and up); which days and hours is the "
             "school's choice."},
    {"topic": "weeding criteria", "basis": "P4 Lampiran 3.7 b",
     "note": "Weeding follows an evaluation of quantity, currency and use 'serta ketentuan lainnya'; the criteria "
             "and the approval are the school's (in its collection development policy)."},
    {"topic": "collection development policy content beyond the minimum", "basis": "P4 Lampiran 3.4 c; K157 1.3",
     "note": "The policy must hold at least the listed parts; K157 counts 8 aspects of which 1)–5) are required."},
    {"topic": "membership", "basis": "P4 Lampiran 5.6; definition 2.27",
     "note": "Members may be pupils, teachers, staff, parents/guardians and other school residents; the procedure "
             "is the school's (it must be ICT-based)."},
    {"topic": "programmes and activities", "basis": "P4 Lampiran 9.2, 9.3, 10 e",
     "note": "Which innovation programmes, distinctive features and reading activities: the school chooses; the "
             "standard sets only counts and examples."},
    {"topic": "staffing", "basis": "P4 Lampiran 6.1; P25 Lampiran A",
     "note": "Whether a head of library is appointed ('dapat mengangkat') and who serves as staff: the school, "
             "within the conditions printed (the same three in P4 and P25)."},
    {"topic": "accreditation", "basis": "K157",
     "note": "Accreditation is applied for by the library through SiPAPI; the instrument does not oblige a school "
             "to apply. Apps may offer a self-assessment, never an official result."},
]

PENDING = [
    {"topic": "Permendikdasmen 11/2025 Pemenuhan Beban Kerja Guru",
     "note": "Counts the task of kepala perpustakaan as teaching hours for a teacher (secondary listings say 12 "
             "JP per week, Pasal 11). Relevant to teachers who run the library; not yet read from an official copy "
             "(not uploaded as of 2026-11-30; data request R-24)."},
    {"topic": "Instruments for SMP/MTs and SMA/SMK/MA/MAK",
     "note": "Only the SD/MI instrument (K157) is in this set."},
]

# Printing errors (F-031): `printed` must occur in the data at `where` (a text the script finds).
ERRATA = [
    {"doc": "P4", "where": "Pasal 1 angka 4", "printed": "Madrasah Ibtidiyah", "resolved": True,
     "reason": "'Ibtidiyah' for 'Ibtidaiyah' (the Lampiran I title prints MADRASAH IBTIDAIYAH)."},
    {"doc": "P4", "where": "Lampiran I–III 2.14", "printed": "perbedaaan", "resolved": True,
     "reason": "'perbedaaan' for 'perbedaan', in all three Lampiran."},
    {"doc": "P4", "where": "Tabel 1, 3, 5 row 4", "printed": "mungetahui", "resolved": True,
     "reason": "'mungetahui' for 'mengetahui', in all three perabot tables."},
    {"doc": "P4", "where": "Lampiran II 5.5", "printed": "d. Perpustakaan SMP/MTs memiliki laman web", "resolved": True,
     "reason": "The third item of 5.5 is printed 'd.' after 'b.'; stored as c with printed_no 'd' (Lampiran I and "
               "III print c)."},
    {"doc": "P4", "where": "Lampiran II 7.5 c", "printed": "menyusun memiliki prosedur", "resolved": False,
     "reason": "Two verbs in a row ('menyusun memiliki'); Lampiran I and III print 'memiliki prosedur'."},
    {"doc": "P4", "where": "Lampiran III 8.5 c", "printed": "laporasn", "resolved": True,
     "reason": "'laporasn' for 'laporan'."},
    {"doc": "K157", "where": "indicator 3.3", "printed": "Kurang dari 3 kegiatan", "resolved": False,
     "reason": "Option c is '2 kegiatan' and d 'Kurang dari 3 kegiatan', which overlaps c; elsewhere d is "
               "'Kurang dari' the value of c (2). Printed the same in both parts."},
    {"doc": "K157", "where": "indicator 2.3 option a", "printed": "lebih dari 1 sampai dengan 4", "resolved": False,
     "reason": "The instrument part prints 'lebih dari 1 sampai dengan 4', the description part '1 sampai dengan 4'."},
    {"doc": "K157", "where": "indicator 3.11", "printed": "Lebih dari 4 fitur", "resolved": False,
     "reason": "The instrument part counts 4 / 3 features (a > 4, b 4, c 3, d < 3); the description part 5 / 4 "
               "(a > 5, b 5, c 4, d < 4). The instrument lists 6 example features; P4 requires 4."},
    {"doc": "K157", "where": "indicator 3.12", "printed": "Lebih dari 5 kali", "resolved": False,
     "reason": "The instrument part counts promotions 5 / 4 (a > 5, b 5, c 4, d < 4); the description part 9 / 8 "
               "(a > 9, b 9, c 8, d < 8). P4 Lampiran I 5.8 requires at least 4 a year."},
    {"doc": "K157", "where": "indicator 4.4", "printed": "Rerata keikutsertaan rerata kepala", "resolved": True,
     "reason": "'rerata' printed twice in the instrument part; the description part prints it once."},
    {"doc": "K157", "where": "indicator 1.3 evidence", "printed": "pengoorganisasian", "resolved": True,
     "reason": "'pengoorganisasian' for 'pengorganisasian'."},
    {"doc": "K157", "where": "indicator 5.3", "printed": "perpustakaaan", "resolved": True,
     "reason": "'perpustakaaan' for 'perpustakaan'."},
    {"doc": "P25", "where": "Lampiran B.1 (kepala) 1.4.2", "printed": "sumberdaya", "resolved": True,
     "reason": "'sumberdaya' for 'sumber daya' (1.2.2, 1.3.2 and 1.5.2 print 'sumber daya')."},
    {"doc": "P25", "where": "Lampiran B.2 (tenaga) 4.2.1", "printed": "Mengikuti prosedur", "resolved": False,
     "reason": "Shorter than the same item for the head ('Mengikuti prosedur kerja'); the rows of 4.2.1–4.2.5 on "
               "page 14 are one line high, so the cell text may have been cut. Kept as printed."},
    {"doc": "P25", "where": "Lampiran B.2 (tenaga) 4.2.2", "printed": "Mengupayakan hasil", "resolved": False,
     "reason": "Shorter than the same item for the head ('Mengupayakan hasil kerja yang bermutu'); probably cut by "
               "the one-line row (page 14). Kept as printed."},
    {"doc": "P25", "where": "Lampiran B.2 (tenaga) 4.2.4", "printed": "Fokus pada tugas", "resolved": False,
     "reason": "Shorter than the same item for the head ('Fokus pada tugas yang diberikan'); probably cut by the "
               "one-line row (page 14). Kept as printed."},
    {"doc": "PP24", "where": "Pasal 83", "printed": "bersangkutan; dan", "resolved": True,
     "reason": "'dan' closes huruf d although e and f follow (as in the Kemenkeu JDIH text)."},
]

# ------------------------------------------------------------------ build

SOURCES = {
    "P4": {"title": "Peraturan Perpustakaan Nasional Republik Indonesia Nomor 4 Tahun 2024 tentang Standar Nasional "
                    "Perpustakaan Sekolah/Madrasah", "kind": "regulation", "set": "2024-05-22",
           "promulgated": "2024-06-04", "in_force": "2024-06-04", "gazette": "BN 2024 Nomor 296", "pages": 53,
           "revokes": ["Peraturan Kepala Perpustakaan Nasional Nomor 10 Tahun 2017 (SD/MI)",
                       "Peraturan Kepala Perpustakaan Nasional Nomor 11 Tahun 2017 (SMP/MTs)",
                       "Peraturan Kepala Perpustakaan Nasional Nomor 12 Tahun 2017 (SMA/MA)"],
           "note": "E-signed original: the promulgation date and gazette number are printed by the signature stamps "
                   "(read on the page image of page 5); the text layer shows placeholders there."},
    "K157": {"title": "Keputusan Kepala Perpustakaan Nasional Republik Indonesia Nomor 157 Tahun 2025 tentang "
                      "Instrumen Akreditasi Perpustakaan Sekolah Dasar/Madrasah Ibtidaiyah", "kind": "decree",
             "set": "2025-07-17", "in_force": "2026-01-02", "pages": 36,
             "revokes": ["Keputusan Kepala Perpustakaan Nasional Nomor 300 Tahun 2022"],
             "note": "E-signed original (BSrE), published by FPPTI Jawa Tengah; authenticity rests on the valid "
                     "signature of the Kepala Perpustakaan Nasional (see SOURCE.txt). Pages are PDF pages."},
    "UU43": LAW_DOCS["UU43"], "PP24": LAW_DOCS["PP24"],
    "P25": {"title": "Peraturan Menteri Pendidikan Nasional Republik Indonesia Nomor 25 Tahun 2008 tentang Standar "
                     "Tenaga Perpustakaan Sekolah/Madrasah", "kind": "regulation", "set": "2008-06-11",
            "in_force": "2008-06-11", "pages": 15,
            "basis": "Pasal 35 ayat (2) Peraturan Pemerintah Nomor 19 Tahun 2005 tentang Standar Nasional Pendidikan "
                     "(Menimbang)",
            "copy": "SALINAN 'sesuai dengan aslinya' of Biro Hukum dan Organisasi, Departemen Pendidikan Nasional "
                    "(born-digital, 2008); copy received from the user 2026-11-30",
            "note": "No Berita Negara number is printed. Pasal 3: in force on the day it was set."},
}
IN_FORCE_NOTE = ("As of 2026-11-30: P4 is the school library standard in force (no amendment or replacement found); "
                 "K157 is the SD/MI accreditation instrument in force since 2026-01-02; UU 43/2007 and PP 24/2014 are "
                 "in force. P4 Pasal 7: in force on promulgation (2024-06-04). P25 (library staff, 2008): no revoking "
                 "regulation found, status not confirmed from an official status page (staff_standard.status_note).")
P25_STATUS_NOTE = (
    "The SALINAN carries no status. No regulation revoking or amending P25 was found in the sources available to "
    "this set; P4 (2024) does not mention it, and secondary search listings (not official) show it as 'berlaku' on "
    "the ministry's JDIH, which did not answer from the cloud. Its legal basis, PP 19/2005 on Standar Nasional "
    "Pendidikan, has since been replaced by later government regulations on the education standards; those were not "
    "read for this set, so whether their transitional rules keep P25 in force is not recorded here. Treat P25 as "
    "listed in force, unconfirmed. Pasal 2 gave schools 5 years from 2008-06-11 to apply it (until 2013-06-11).")
P25_TRANSITION = {"ref": "Pasal 2", "years_after_set": 5, "until": "2013-06-11",
                  "note": "'selambat-lambatnya 5 (lima) tahun setelah Peraturan Menteri ini ditetapkan': 5 years "
                          "after 2008-06-11 (date computed). The period is over."}
P25_RELATION_TO_P4 = [
    "Two issuers, two bases: P25 is a regulation of the education minister (2008) under the education standards "
    "(PP 19/2005 Pasal 35 ayat (2)); P4 is a regulation of Perpustakaan Nasional (2024) under the library law (UU "
    "43/2007, PP 24/2014). Neither revokes, amends or cites the other; this set does not rank one above the other.",
    "Both print the same condition for appointing a head of library: more than one staff member, more than six "
    "rombel, at least 1,000 titles (P25 Lampiran A, P4 6.1 b).",
    "Head of library: P4 asks for at least D3 in library and information science, or D3 in another field with a "
    "library training certificate, plus a certificate of library management competence (6.2 a, b). P25 has two "
    "routes: a teacher (jalur pendidik) with at least D4/S1, a certificate of competence in school library management "
    "and 3 years of masa kerja; or non-teaching staff (jalur tenaga kependidikan) with D2 in library science and 4 "
    "years, or D2 in another field with the certificate and 4 years in a school library.",
    "Library staff: P4 asks for at least D3 (as for the head) and sets staff numbers by rombel (6.1 a, 6.3 a); P25 "
    "asks for at least one staff member with SMA or equivalent and the certificate.",
    "P4 defines tenaga perpustakaan as 'tenaga pendidik atau tenaga kependidikan' given the task (definition 2.39), "
    "which matches P25's two routes; P4 names the competences only (manajerial, sosial kultural, teknis, profesional "
    "for the head; kepribadian, sosial, profesional for staff); P25 lists six dimensions with their competences and "
    "sub-competences.",
    "Apps show both texts side by side, each with its source and reference, and do not mark a person as qualified "
    "or not qualified on either text alone; which applies to a given school is for the school and its education "
    "office (dinas or Kemenag office).",
]
SUMMARY_FOR_APPS = {
    "catalogue": "Catalogue to Peraturan Pengatalogan Indonesia, classify with DDC, add subject headings; give each "
                 "copy a call number, barcode (or RFID) and due-date slip (facts standar_pengolahan, "
                 "kelengkapan_koleksi).",
    "collection_check": "Compare the collection with the level's minimums: 1.000 titles overall, main textbooks 2 "
                        "copies per subject, teacher guides, enrichment titles by rombel tier and fiction share, "
                        "reference kinds, periodicals and teaching aids (facts topic koleksi). Count titles and "
                        "copies separately.",
    "growth": "Yearly growth target by collection size (penambahan_koleksi_per_tahun); the accreditation counts "
              "growth over 3 years (K157 1.6).",
    "stock_taking": "Stock-taking and weeding at least once every 3 years (cacah_ulang_penyiangan); keep the "
                    "inventory list it compares with (definition 2.6).",
    "services": "Opening hours per week, the four service kinds, ICT-based circulation and membership, visit and "
                "loan reports, promotions per year, surveys of needs and satisfaction.",
    "reports": "A written yearly report to the head of school (laporan_tahunan); the reading-interest measures "
               "(kegemaran_membaca_ukuran) and IPLM measures (iplm_ukuran) come from the visit and loan logs; the "
               "accreditation profile (accreditation_sd_mi.profile) lists the figures asked for.",
    "budget": "At least 5% of the school budget outside staff, maintenance and building upkeep (P4 8.3); BOSP "
              "spending on books follows komponen-bosp.",
    "staff": "Show P4's qualification (D3; facts kualifikasi_*) and P25's routes (teacher: D4/S1 + certificate + 3 "
             "years masa kerja; non-teaching staff: D2 + 4 years; staff: SMA + certificate; facts with source P25) "
             "side by side with their sources (staff_standard.relation_to_p4). P25's six competence dimensions "
             "(staff_standard.lampiran.kompetensi) can serve as a self-check list for the teacher who runs the "
             "library.",
    "accreditation": "A self-assessment can use K157's indicators, options and scores (a=4…d=1); the instrument "
                     "prints weights and NA bands but no formula from scores to NA, so an app labels any total as an "
                     "estimate.",
}
RELATED = {
    "komponen-bosp": "BOSP component 'pengembangan perpustakaan' (and 'pengembangan perpustakaan dan/atau layanan "
                     "pojok baca' for PAUD): which books may be bought with BOSP and the book share. Not repeated "
                     "here.",
    "sekolah": "NPSN, form and status of the school; rombel counts come from the app's own records or Dapodik.",
    "tahun-ajaran": "School years for yearly reports and the 3-year windows of the accreditation.",
    "jenjang-buku": "Book reading levels (Kepmendikdasmen 225/2026, A1–E; the 2022 scheme for older books), for "
                    "tagging and shelving books (F-049).",
}


def find_node(lam, path):
    parts = path.split("/")
    sec_no = parts[0].split(".")[0]
    sec = next(s for s in lam["sections"] if s["no"] == sec_no)
    node = sec if "." not in parts[0] else next(s for s in sec["subsections"] if s["no"] == parts[0])
    for p in parts[1:]:
        node = next((i for i in node.get("items", []) if i["no"] == p), None)
        assert node is not None, (lam["lampiran"], path)
    return node


def fulltext(node):
    out = [node.get("text", "")]
    for it in node.get("items", []):
        out.append(fulltext(it))
    out.append(node.get("text_after", ""))
    return " ".join(x for x in out if x)


def ws(s):
    return re.sub(r"\s+", " ", s).strip()


def find_p25(kualifikasi, path):
    """Path into P25 Lampiran A: 'A' (opening paragraph), 'A/1' (route 1), 'A/1/a' (its condition a)."""
    parts = path.split("/")
    assert parts[0] == "A", path
    node = kualifikasi
    for p in parts[1:]:
        node = next((i for i in node.get("routes", node.get("items", [])) if i["no"] == p), None)
        assert node is not None, path
    return node


def build_facts(standards, p25):
    out = []
    for f in FACTS:
        src = f.get("source", "P4")
        fact = {"key": f["key"], "source": src}
        fact.update({k: f[k] for k in ("topic", "unit") if k in f})
        if "note" in f:
            fact["note"] = f["note"]
        fact["levels"] = {}
        for lv in LEVEL_KEYS:
            lam = standards[lv]
            entries = f["levels"][lv] if f.get("tiers") else [f["levels"][lv]]
            done = []
            for path, quote, value in entries:
                node = find_node(lam, path) if src == "P4" else find_p25(p25["lampiran"]["kualifikasi"], path)
                text = ws(fulltext(node))
                quotes = quote if isinstance(quote, list) else [quote]
                for q in quotes:
                    assert ws(q) in text, (f["key"], lv, path, q, text)
                for item in value.get("items", []):
                    assert norm(item) in norm(text), (f["key"], lv, item)
                e = {"ref": f"{lam['lampiran'] if src == 'P4' else 'Lampiran'} {path.replace('/', ' ')}",
                     "page": node.get("page"),
                     "printed": quotes}
                e.update(value)
                done.append(e)
            fact["levels"][lv] = {"tiers": done} if f.get("tiers") else done[0]
        out.append(fact)
    return out


def build_law():
    out = []
    for a in LAW:
        d = {"doc": a["doc"], "ref": a["ref"], "topic": a["heading"]}
        if "page" in a:
            d["page"] = a["page"]
        if "text" in a:
            d["text"] = a["text"]
        d["items"] = [{"no": n, "text": t} for n, t in a["items"]]
        if "explanation" in a:
            d["explanation"] = {"ref": a.get("explanation_ref", f"Penjelasan {a['ref']}"), "text": a["explanation"]}
        out.append(d)
    return out


def build(paths):
    with pdfplumber.open(paths["P4"]) as pdf:
        assert len(pdf.pages) == P4_PAGES
        lines = page_lines(pdf, 1, 5)
        i = next(j for j, x in enumerate(lines) if x[1] == "Pasal 1")
        e = next(j for j, x in enumerate(lines) if x[1].startswith("Agar setiap orang"))
        body = parse_body(lines[i:e])
        standards = {}
        for lv in LEVELS:
            a, b = P4_LAMPIRAN_PAGES[lv[1]]
            standards[lv[0]] = parse_lampiran(page_lines(pdf, a, b), page_tables(pdf, a, b), lv)
    with pdfplumber.open(paths["K157"]) as pdf:
        assert len(pdf.pages) == K157_PAGES
        comps, differences = build_k157(pdf)
    with pdfplumber.open(paths["P25"]) as pdf:
        p25 = build_p25(pdf)
    staff = {"source": "P25", "articles": p25["articles"], "transition": P25_TRANSITION,
             "status_note": P25_STATUS_NOTE,
             "lampiran": {"heading": p25["heading"], "kualifikasi": p25["kualifikasi"],
                          "kompetensi": p25["kompetensi"]},
             "relation_to_p4": P25_RELATION_TO_P4}
    # P25 items kept as printed although they look cut (errata): fail if a new reading changes them
    tenaga = {s["no"]: s["text"] for d in p25["kompetensi"]["groups"][1]["dimensions"] for c in d["competences"]
              for s in c["sub_competences"]}
    assert [tenaga[n] for n in ("4.2.1", "4.2.2", "4.2.4")] == ["Mengikuti prosedur", "Mengupayakan hasil",
                                                                 "Fokus pada tugas"], tenaga
    # expected shape of P4
    assert [a["ref"] for a in body] == [f"Pasal {n}" for n in range(1, 8)]
    assert len(body[0]["items"]) == 11 and len(body[5]["items"]) == 3, "Pasal 1 / Pasal 6"
    for lv in LEVELS:
        lam = standards[lv[0]]
        assert lam["heading"][-1] in lv[2] and [s["title"] for s in lam["sections"]] == SECTIONS, lv[0]
        assert [len(s.get("subsections", [])) for s in lam["sections"]] == [0, 39, 8, 3, 9, 3, 6, 6, 4, 0, 0], lv[0]
        assert [len(s.get("items", [])) for s in lam["sections"]][9:] == [6, 2], lv[0]
        assert [t["kind"] for t in lam["tables"]] == ["perabot", "peralatan"], lv[0]
        assert [len(t["rows"]) for t in lam["tables"]] == [12, 6], lv[0]
        assert len(lam["figures"]) == 1, lv[0]
        top, head, units = ORG_CHART[lv[0]]
        fig = lam["figures"][0]
        assert norm(" ".join(fig["labels"])) == norm(" ".join([top, head] + units)), (lv[0], fig["labels"])
        fig["chart"] = {"top": top, "head": head, "under_head": units}
        # definitions: subsections of section 2 hold a term (title) and its definition (text)
        lam["definitions"] = [{"no": d["no"], "term": d["title"], "text": d["text"], "page": d["page"]}
                              for d in lam["sections"][1].pop("subsections")]
        lam["level"] = {"key": lv[0], "label": lv[2], "short": lv[3], "units": lv[4]}
    facts = build_facts(standards, staff)
    for code, what in differences:  # differing options must be explained; wording of questions is only recorded
        assert what == "question" or any(f"indicator {code}" in e["where"] for e in ERRATA if e["doc"] == "K157"), \
            (code, what)
    assert differences == K157_DIFFERENCES, differences
    data = {
        "sources": SOURCES,
        "in_force_note": IN_FORCE_NOTE,
        "levels": [{"key": lv[0], "lampiran": f"Lampiran {lv[1]}", "label": lv[2], "short": lv[3], "units": lv[4]}
                   for lv in LEVELS],
        "regulation": {"source": "P4", "articles": body},
        "standards": {lv[0]: {k: standards[lv[0]][k] for k in ("lampiran", "heading", "sections", "definitions",
                                                              "tables", "figures")} for lv in LEVELS},
        "facts": facts,
        "accreditation_sd_mi": {
            "source": "K157", "applies_to": ["SD", "MI"], "instructions": K157_INSTRUCTIONS,
            "submission": "SiPAPI (Sistem Penilaian Akreditasi Perpustakaan Indonesia), akreditasi.perpusnas.go.id",
            "score_key": K157_SCORE_KEY,
            "totals": {"indicators": K157_TOTALS[0], "max_score": K157_TOTALS[1], "weight": K157_TOTALS[2]},
            "components": comps,
            "result_bands": K157_BANDS,
            "na_formula_note": "The instrument prints each component's weight and maximum score and the NA bands, "
                               "but not how scores become NA (nilai akhir). Apps must not present a computed NA as "
                               "the official result.",
            "differences_between_parts": [{"indicator": c, "field": w} for c, w in differences],
            "profile": {"ref": "DATA PROFIL PERPUSTAKAAN, B. DATA PERPUSTAKAAN", "page": 34,
                        "groups": [{"no": n, "label": lab, "fields": [{"no": m, "label": fl, "units": u}
                                                                      for m, fl, u in fields]}
                                   for n, lab, fields in K157_PROFILE]},
        },
        "law": build_law(),
        "staff_standard": staff,
        "related": RELATED,
        "school_decides": SCHOOL_DECIDES,
        "pending": PENDING,
        "summary_for_apps": SUMMARY_FOR_APPS,
        "errata": ERRATA,
    }
    return data


# ------------------------------------------------------------------ checks against the text layers

SKIP = {"key", "note", "page", "ref", "doc", "where", "reason", "resolved", "kind", "units", "unit", "topic",
        "short", "lampiran", "code", "sub_aspect", "explanation_page", "printed_no", "no", "set", "promulgated",
        "in_force", "gazette", "pages", "revokes", "copy", "title", "in_force_note", "summary_for_apps", "related",
        "school_decides", "pending", "na_formula_note", "submission", "applies_to", "letter", "grade", "field",
        "indicator", "source", "label_en", "path", "levels", "facts", "sources", "totals", "score_key",
        "result_bands", "profile", "instructions", "errata", "law", "differences_between_parts", "columns",
        "heading", "status_note", "transition", "relation_to_p4", "basis", "until"}


def strings(obj, skip=SKIP):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k not in skip:
                yield from strings(v, skip)
    elif isinstance(obj, list):
        for v in obj:
            yield from strings(v, skip)


def check(paths, data):
    bad = []
    for key, path in paths.items():
        if sha256(path) != FILES[key][1]:
            bad.append(f"{key}: SHA-256 differs from the pinned source ({path})")
    if bad:
        sys.exit("\n".join(bad))
    corp = {}
    for k in ("P4", "K157", "UU43", "PP24P", "P25"):
        corp[k] = norm(pdftotext(paths[k])) + "|" + norm(pdftotext(paths[k], layout=True))
    raw = open(paths["PP24"], "rb").read().decode("cp1252")
    raw = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw)
    corp["PP24"] = norm(html.unescape(re.sub(r"<[^>]+>", " ", raw)))

    def need(doc, units, cells=False):
        """Every unit must occur in the text layer. Table cells (cells=True) can be cut by a neighbouring column or
        a page footer in the text layer: such a unit passes if every word occurs and at most 2 of its two-word runs
        do not (listed in `split_cells`, which may hold only the known cases)."""
        for u in strings(units):
            if not norm(u) or norm(u) in corp[doc]:
                continue
            words = u.split()
            if cells and all(norm(w) in corp[doc] for w in words) and \
                    sum(norm(" ".join(words[i:i + 2])) not in corp[doc] for i in range(len(words) - 1)) <= 2:
                split_cells.append(u)
                continue
            bad.append(f"{doc}: {u[:160]}")
    split_cells = []
    need("P4", [data["regulation"], {k: {kk: vv for kk, vv in v.items() if kk != "tables"}
                                     for k, v in data["standards"].items()}])
    need("P4", [v["tables"] for v in data["standards"].values()], cells=True)
    need("K157", data["accreditation_sd_mi"]["components"], cells=True)
    need("K157", [data["accreditation_sd_mi"]["instructions"],
                  [b["printed"] for b in K157_BANDS], [b["text"] for b in K157_BANDS], K157_SCORE_KEY["text"],
                  K157_SCORE_KEY["count_text"], [[g[1]] + [f[1] for f in g[2]] for g in K157_PROFILE]])
    for a in data["law"]:
        doc = a["doc"]
        need(doc, [a.get("text", ""), a["items"]])
        if "explanation" in a:
            need("PP24P" if doc == "PP24" else doc, a["explanation"]["text"])
    st = data["staff_standard"]
    need("P25", [st["articles"], st["lampiran"]])
    need("P25", [st["lampiran"]["heading"], [r["title"] for r in st["lampiran"]["kualifikasi"]["routes"]],
                 [g["title"] for g in st["lampiran"]["kompetensi"]["groups"]]])
    # sub-competence numbers in pdftotext's layout reading of the tables (pages 4-15) = those parsed
    n_layout = len(re.findall(r"(?<![\d.])[1-6]\.[1-9]\.\d{1,2}(?![\d.])", subprocess.run(
        ["pdftotext", "-layout", "-f", "4", "-l", str(P25_PAGES), paths["P25"], "-"], capture_output=True,
        text=True, check=True).stdout))
    n_parsed = sum(len(c["sub_competences"]) for g in st["lampiran"]["kompetensi"]["groups"] for d in g["dimensions"]
                   for c in d["competences"])
    if n_layout != n_parsed:
        bad.append(f"P25: {n_parsed} sub-competences parsed, {n_layout} numbers in the text layer")
    # errata: each printed string occurs in the data
    alltext = "\n".join(strings(data, skip={"errata", "reason", "note", "notes"}))
    for e in ERRATA:
        if ws(e["printed"]) not in ws(alltext) and norm(e["printed"]) not in norm(alltext):
            bad.append(f"erratum not in data: {e['printed']}")
    assert len(split_cells) <= 4, split_cells  # known: the peralatan row 6 label (3 levels), K157 3.1 evidence
    if bad:
        sys.exit("check failed:\n  " + "\n  ".join(bad[:60]) + (f"\n  … {len(bad)} in all" if len(bad) > 60 else ""))


def main(src, out_dir):
    paths = {k: os.path.join(src, f) for k, (f, _) in FILES.items()}
    for k, p in paths.items():
        if not os.path.exists(p):
            sys.exit(f"missing source {p}")
    data = build(paths)
    check(paths, data)
    os.makedirs(os.path.join(out_dir, "standar-perpustakaan"), exist_ok=True)
    with open(os.path.join(out_dir, "standar-perpustakaan", "standar-perpustakaan.json"), "w",
              encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    acc = data["accreditation_sd_mi"]
    n_ind = sum(len(c["indicators"]) for c in acc["components"])
    n_units = sum(1 for _ in strings(data, skip=set()))
    comps = [c for g in data["staff_standard"]["lampiran"]["kompetensi"]["groups"] for d in g["dimensions"]
             for c in d["competences"]]
    n_comp, n_sub = len(comps), sum(len(c["sub_competences"]) for c in comps)
    print(f"standar-perpustakaan: {len(LEVELS)} levels, {len(data['regulation']['articles'])} articles, "
          f"{sum(len(s['definitions']) for s in data['standards'].values())} definitions, {len(FACTS)} facts, "
          f"{n_ind} accreditation indicators, {len(LAW)} law provisions, {len(SCHOOL_DECIDES)} school_decides, "
          f"{len(ERRATA)} errata, {n_units} text units; P25: {n_comp} competences, {n_sub} sub-competences")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
