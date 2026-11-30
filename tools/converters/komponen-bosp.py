#!/usr/bin/env python3
"""Build the data set `komponen-bosp` (ADM-29): components of use of Dana BOSP and the rules around them.

Source (sources/komponen-bosp/, SOURCE.txt):
  Permendikdasmen 8/2026 (set 2026-02-05, promulgated and in force 2026-02-06, BN 2026 Nomor 89), Petunjuk Teknis
  Pengelolaan Dana Bantuan Operasional Satuan Pendidikan; it revokes Permendikdasmen 8/2025. SALINAN of the Biro
  Hukum, 46 pages, clean text layer (Word export).
  Rumah Pendidikan publishes the ARKAS 4 activity tables and the account rules for selected Reguler components.

The script reads the PDF's text layer (pdftotext -layout), drops page numbers, and parses the printed lists by their
markers: ayat "(1)", huruf "a.", angka "1.", butir "1)", sub-butir "a)", Lampiran parts "A.". Nothing is typed by
hand except the expected shape (component names, counts, percentages, dates), which the script checks against the
parse; it stops on any difference, then writes data/komponen-bosp/komponen-bosp.json:

  python3 -I tools/converters/komponen-bosp.py sources/komponen-bosp data
"""
import hashlib
import json
import os
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

PDF = "Permendikdasmen_No_8_Tahun_2026_Juknis_Pengelolaan_Dana_BOSP.pdf"
PDF_SHA256 = "f0dd259ed0090223ae489016de9c55c7fa4991de63ad8b4c9c8e1fb22146bc5c"
PDF_URL = "https://ditsd.kemendikdasmen.go.id/upload/pages/permendikdasmen-8-2026_1770859958.pdf"
REF = "Permendikdasmen 8/2026"
PAGES = 46
ARKAS_ARTICLES = {
    52436049920153: "6861176b5a183a0c8991b011cdbb92ca7de53e7f413f0aff94769b2a76869f94",
    55390563223065: "65ceca3b15fb9254f4a9fd6262ecd9b41882d9ba36605e24a0d4d6d3509d7594",
}
ARKAS_TABLES = (
    ("bos", "Uraian Kegiatan Baru", 156),
    ("bop_paud", "Uraian Baru", 49),
    ("bop_kesetaraan", "Uraian Baru Penyesuaian", 101),
)
ARKAS_ACCOUNT_RULES = (
    ("pembayaran_honor", "5.1.02.02.01.0013", "Belanja Jasa Tenaga Pendidikan / Honorarium Guru", "account"),
    ("pemeliharaan_sarana_prasarana", "5.1", "Belanja operasi", "group"),
    ("pemeliharaan_sarana_prasarana", "5.2.02.05.02.0001", "Belanja modal mebel", "account"),
)


class ArkasArticle(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables = []
        self.text = []
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.tables.append([])
        elif tag == "tr":
            self.tables[-1].append([])
        elif tag in ("td", "th"):
            if dict(attrs).keys() & {"rowspan", "colspan"}:
                sys.exit("ARKAS: unexpected merged table cell")
            self.cell = []
            self.tables[-1][-1].append(self.cell)
        elif tag == "br" and self.cell is not None:
            self.cell.append(" ")

    def handle_endtag(self, tag):
        if tag in ("td", "th"):
            self.cell = None

    def handle_data(self, text):
        self.text.append(text)
        if self.cell is not None:
            self.cell.append(text)


def read_arkas_article(src, article_id):
    path = Path(src, f"{article_id}.snapshot.json")
    raw = path.read_bytes()
    sha = ARKAS_ARTICLES[article_id]
    if hashlib.sha256(raw).hexdigest() != sha:
        sys.exit(f"{path}: SHA-256 differs from the pinned source")
    article = json.loads(raw)["article"]
    if article["id"] != article_id or article["draft"] or article["outdated"]:
        sys.exit(f"{path}: unexpected article metadata")
    parsed = ArkasArticle()
    parsed.feed(article["body"])
    parsed.close()
    source = {"title": article["title"], "url": article["html_url"], "edited": article["edited_at"][:10],
              "file": path.name, "sha256": sha}
    return parsed, source


def build_arkas(src):
    tables, activity_source = read_arkas_article(src, 52436049920153)
    guidance, account_source = read_arkas_article(src, 55390563223065)
    if len(tables.tables) != len(ARKAS_TABLES):
        sys.exit("ARKAS: expected three activity tables")
    activity_codes = {}
    for table, (fund, description_header, count) in zip(tables.tables, ARKAS_TABLES):
        header, *rows = [[" ".join("".join(cell).split()) for cell in row] for row in table]
        if header != ["Kode Baru", "SNP Baru", "Komponen Baru", description_header] or len(rows) != count:
            sys.exit(f"ARKAS {fund}: unexpected headers or row count")
        records = []
        for row in rows:
            printed_code, snp, component, description = row
            code = printed_code.removesuffix(".")
            if re.fullmatch(r"[0-9]{1,2}:[0-9]{2}:[0-9]{2}", code):
                code = code.replace(":", ".").zfill(8)
            if not re.fullmatch(r"[0-9]{2}\.[0-9]{2}\.[0-9]{2}", code) or not description:
                sys.exit(f"ARKAS {fund}: invalid activity row {row}")
            record = {"code": code, "snp": snp or None, "component": component or None,
                      "description": description}
            if printed_code != code:
                record["printed_code"] = printed_code
            records.append(record)
        activity_codes[fund] = records

    guidance_text = " ".join(" ".join(guidance.text).split())
    account_rules = []
    for component, code, label, kind in ARKAS_ACCOUNT_RULES:
        printed = f"{code} - {label}" if component == "pembayaran_honor" else f"{label} ({code})"
        if printed not in guidance_text:
            sys.exit(f"ARKAS Reguler: missing {printed}")
        account_rules.append({"component": component, "code": code, "label": label, "kind": kind})
    return {
        "activity_source": activity_source,
        "activity_codes": activity_codes,
        "activity_note": "Tabel referensi kegiatan ARKAS 4 untuk BOS, BOP PAUD, dan BOP Kesetaraan. Urutan, "
                         "kode yang berulang, dan sel kosong mengikuti tabel. Bentuk asli kode yang dirapikan "
                         "tersimpan di printed_code. Artikel tidak menetapkan tahun anggaran atau jenis dana "
                         "(Reguler, Kinerja, Afirmasi) untuk setiap baris.",
        "account_source": account_source,
        "account_scope": {"year": 2026, "fund_kind": "Reguler", "complete": False},
        "account_rules": account_rules,
    }

# Articles kept in full, as printed (component articles, use, reporting, management, prohibitions).
ARTICLES = [2, 3, 4, 8, 14, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56,
            57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 69, 72, 73, 74, 75, 76]
DEFINITIONS = list(range(7, 20)) + [27, 31, 32]  # Pasal 1: Dana BOSP and its kinds, RKAS, Rekening, Daerah Khusus

# Text printed after a list inside an ayat (the ayat continues after its last item).
TAILS = {(55, "(1)"): "pada tahun anggaran berkenaan, Satuan Pendidikan atau",
         (55, "(3)"): "pada tahun anggaran berkenaan, Satuan Pendidikan atau"}

# Component sets: key, fund, kind (Pasal 3, 4(3), 8(2), 14(2)), group, definition no. in Pasal 1, where the
# component list is (Pasal, ayat), where its details are (Lampiran I path), expected component names (as printed
# in the Pasal, list connectors removed).
SETS = [
    ("bop_paud_reguler", "bop_paud", "Reguler", None, 11, (38, "(1)"), ("A", "1"), [
        "penerimaan Murid baru", "pengembangan perpustakaan dan/atau layanan pojok baca",
        "pelaksanaan kegiatan pembelajaran dan bermain", "pelaksanaan kegiatan evaluasi/asesmen pembelajaran dan bermain",
        "pelaksanaan administrasi kegiatan Satuan Pendidikan", "pengembangan profesi pendidik dan tenaga kependidikan",
        "pembiayaan langganan daya dan jasa", "pemeliharaan sarana dan prasarana",
        "penyelenggaraan kegiatan kesehatan, gizi, dan kebersihan", "pembayaran honor"]),
    ("bop_paud_kinerja", "bop_paud", "Kinerja", None, 14, (39, None), ("B", "1"), [
        "penguatan literasi dan numerasi", "penguatan implementasi digitalisasi pembelajaran",
        "penguatan tata kelola Satuan Pendidikan"]),
    ("bop_paud_afirmasi", "bop_paud", "Afirmasi", None, 17, (40, None), ("C", "1"), [
        "penguatan akses Satuan Pendidikan", "penguatan mutu Satuan Pendidikan"]),
    ("bos_reguler", "bos", "Reguler", None, 12, (42, "(1)"), ("A", "2"), [
        "penerimaan Murid baru", "pengembangan perpustakaan", "pelaksanaan kegiatan pembelajaran dan ekstrakurikuler",
        "pelaksanaan kegiatan asesmen dan evaluasi pembelajaran", "pelaksanaan administrasi kegiatan sekolah",
        "pengembangan profesi guru dan tenaga kependidikan", "pembiayaan langganan daya dan jasa",
        "pemeliharaan sarana dan prasarana sekolah", "penyediaan alat multimedia pembelajaran",
        "penyelenggaraan kegiatan peningkatan kompetensi keahlian",
        "penyelenggaraan kegiatan dalam mendukung keterserapan lulusan", "pembayaran honor"]),
    ("bos_kinerja_prestasi", "bos", "Kinerja", "sekolah yang memiliki prestasi", 15, (45, "(2)"), ("B", "2"), [
        "asesmen dan pemetaan talenta", "pengembangan talenta dan aktualisasi prestasi",
        "pengelolaan manajemen dan ekosistem"]),
    ("bos_kinerja_terbaik", "bos", "Kinerja", "sekolah yang memiliki kinerja terbaik", 15, (45, "(5)"), ("B", "3"), [
        "penguatan literasi dan numerasi", "penguatan implementasi digitalisasi pembelajaran",
        "penguatan tata kelola Satuan Pendidikan"]),
    ("bos_afirmasi", "bos", "Afirmasi", None, 18, (46, None), ("C", "2"), [
        "penguatan akses Satuan Pendidikan", "penguatan mutu Satuan Pendidikan"]),
    ("bop_kesetaraan_reguler", "bop_kesetaraan", "Reguler", None, 13, (48, "(1)"), ("A", "3"), [
        "penerimaan Murid baru", "pengembangan perpustakaan", "pelaksanaan kegiatan pembelajaran dan ekstrakurikuler",
        "pelaksanaan kegiatan asesmen dan evaluasi pembelajaran", "pelaksanaan administrasi kegiatan Satuan Pendidikan",
        "pengembangan profesi pendidik dan tenaga kependidikan", "pembiayaan langganan daya dan jasa",
        "pemeliharaan sarana dan prasarana", "penyediaan alat multimedia pembelajaran", "pembayaran honor"]),
    ("bop_kesetaraan_kinerja", "bop_kesetaraan", "Kinerja", None, 16,
     (49, None), ("B", "4"), [
        "penguatan literasi dan numerasi", "penguatan implementasi digitalisasi pembelajaran",
        "penguatan tata kelola Satuan Pendidikan"]),
    ("bop_kesetaraan_afirmasi", "bop_kesetaraan", "Afirmasi", None, 19, (50, None), ("C", "3"), [
        "penguatan akses Satuan Pendidikan", "penguatan mutu Satuan Pendidikan"]),
]
FUNDS = [  # key, label, definition no., Pasal of the kinds, (Pasal, ayat) of the receiving units
    ("bop_paud", "Dana BOP PAUD", 8, (4, "(3)"), (4, "(2)")),
    ("bos", "Dana BOS", 9, (8, "(2)"), (8, "(1)")),
    ("bop_kesetaraan", "Dana BOP Kesetaraan", 10, (14, "(2)"), (14, "(1)")),
]
# Lampiran I items per component set (number of examples under each lettered component), as printed.
LAMPIRAN_SHAPE = {
    "bop_paud_reguler": [7, 3, 11, 3, 4, 9, 3, 9, 5], "bop_paud_kinerja": [4, 4, 3, 0],
    "bop_paud_afirmasi": [4, 4], "bos_reguler": [6, 4, 2, 6, 4, 9, 3, 10, 6, 8, 3],
    "bos_kinerja_prestasi": [3, 6, 6, 5], "bos_kinerja_terbaik": [3, 5, 4], "bos_afirmasi": [4, 4],
    "bop_kesetaraan_reguler": [6, 5, 10, 6, 4, 2, 3, 5, 4], "bop_kesetaraan_kinerja": [4, 4, 4],
    "bop_kesetaraan_afirmasi": [4, 4],
}
# Components that apply only to some units (as the Lampiran I label prints it).
APPLIES_TO = {("bos_reguler", "j"): (["SMK", "SMALB"], "SMK dan SMA Luar Biasa (SMALB)"),
              ("bos_reguler", "k"): (["SMK", "SMALB"], "SMK dan SMALB")}
# Percentage limits: set, letter, kind, percent, (Pasal, ayat, huruf), unit filter, purpose; each is checked
# against the printed ayat ("paling sedikit 10% (sepuluh persen)" ...).
LIMITS = [
    ("bop_paud_reguler", "b", "min", 5, (38, "(2)", None), None, "penyediaan buku"),
    ("bop_paud_reguler", "h", "max", 20, (38, "(3)", None), None, None),
    ("bop_paud_reguler", "j", "max", 40, (38, "(4)", None), None, None),
    ("bos_reguler", "b", "min", 10, (42, "(2)", None), None, "penyediaan buku"),
    ("bos_reguler", "h", "max", 20, (42, "(3)", None), None, None),
    ("bos_reguler", "l", "max", 20, (42, "(4)", "a"), "Satuan Pendidikan negeri", None),
    ("bos_reguler", "l", "max", 40, (42, "(4)", "b"), "Satuan Pendidikan yang diselenggarakan oleh masyarakat", None),
    ("bop_kesetaraan_reguler", "b", "min", 10, (48, "(2)", None), None, "penyediaan buku"),
    ("bop_kesetaraan_reguler", "h", "max", 20, (48, "(3)", None), None, None),
    ("bop_kesetaraan_reguler", "j", "max", 40, (48, "(4)", None), None, None),
]
WORDS = {5: "lima", 10: "sepuluh", 20: "dua puluh", 40: "empat puluh"}
MANDATORY = {("bop_paud_reguler", "b"): (38, "(2)"), ("bos_reguler", "b"): (42, "(2)"),
             ("bop_kesetaraan_reguler", "b"): (48, "(2)")}
HONOR_RULES = {("bop_paud_reguler", "j"): [(38, "(5)")], ("bos_reguler", "l"): [(43, None), (44, None)],
               ("bop_kesetaraan_reguler", "j"): [(48, "(5)")]}

# Reporting (Pasal 56–60), checked against the printed text.
DEADLINES = [
    {"key": "tahap_1", "month": 7, "day": 31, "year": "tahun anggaran berkenaan", "ref": (56, "(2)", "a"),
     "printed": "tanggal 31 Juli tahun anggaran berkenaan",
     "funds": ["bop_paud_reguler", "bos_reguler", "bop_kesetaraan_reguler"], "basis_for": (56, "(3)")},
    {"key": "tahunan", "month": 1, "day": 31, "year": "tahun anggaran berikutnya", "ref": (56, "(2)", "b"),
     "printed": "tanggal 31 Januari tahun anggaran berikutnya", "funds": "all", "contents": 57,
     "basis_for": (58, "(1)")},
]
REDUCTIONS = [  # stage reduced, percent, from (month, day), to (month, day or "last"), ref
    ("I", 2, (2, 1), (2, "last"), (59, "(2)", "a"), "tanggal 1 bulan Februari sampai dengan tanggal terakhir bulan Februari"),
    ("I", 3, (3, 1), (3, 31), (59, "(2)", "b"), "tanggal 1 bulan Maret sampai dengan tanggal 31 bulan Maret"),
    ("I", 4, (4, 1), (6, 25), (59, "(2)", "c"), "tanggal 1 bulan April sampai dengan tanggal 25 bulan Juni"),
    ("II", 2, (8, 1), (8, 31), (59, "(3)", "a"), "tanggal 1 bulan Agustus sampai dengan tanggal 31 bulan Agustus"),
    ("II", 3, (9, 1), (9, 30), (59, "(3)", "b"), "tanggal 1 bulan September sampai dengan tanggal 30 bulan September"),
    ("II", 4, (10, 1), (10, 25), (59, "(3)", "c"), "tanggal 1 bulan Oktober sampai dengan tanggal 25 bulan Oktober"),
]
PERCENT_WORDS = {2: "dua", 3: "tiga", 4: "empat"}
CUTOFFS = [  # report missing by (month, day) -> consequence, ref
    {"report": "tahap_1", "month": 10, "day": 25, "year": "tahun berkenaan", "ref": (60, "(1)"),
     "printed": "tanggal 25 Oktober tahun berkenaan",
     "consequence": "tidak dapat menerima Dana BOP PAUD Reguler, Dana BOS Reguler, dan Dana BOP Kesetaraan Reguler tahap II tahun berkenaan"},
    {"report": "tahunan", "month": 6, "day": 25, "year": "tahun berkenaan", "ref": (60, "(2)"),
     "printed": "tanggal 25 Juni tahun berkenaan", "consequence": "tidak dapat menerima Dana BOSP tahun berkenaan"},
]
PROHIBITIONS = [("satuan_pendidikan", "kepala Satuan Pendidikan dan tim BOS sekolah", (66, "(1)"), 15),
                ("pemerintah_daerah", "Pemerintah Daerah", (69, "(1)"), 5)]

# Printing errors (F-031): kept as printed; each must occur in the data. (ref, printed, reason, resolved)
ERRATA = [
    ("Pasal 1 angka 16", "Kesetaraan Kinerja adalah yang digunakan",
     "the defined term is missing after 'adalah' (the other definitions read 'adalah Dana BOP Kesetaraan yang')",
     True),
    ("Pasal 45 ayat (2) huruf c and Lampiran I huruf B angka 2 huruf c",
     "Pengembangan manajemen dan ekosistem",
     "the Pasal prints 'pengelolaan manajemen dan ekosistem', the Lampiran 'Pengembangan manajemen dan ekosistem'; "
     "which is meant is not settled: label keeps the Pasal, lampiran.label the Lampiran", False),
    ("Pasal 14 ayat (2) huruf b", "Dana BOP Kesetaraan Kinerja;.dan", "';.' for ';'", True),
    ("Pasal 45 ayat (4) huruf a", "memiliki prestasi tingkat nasional: dan", "':' for ';'", True),
    ("Pasal 50", "dalam Pasal pasal 47", "'Pasal' printed twice", True),
    ("Pasal 59 ayat (2) huruf c and ayat (3) huruf c", "apabila laporan pada tanggal 1",
     "'disampaikan' is missing ('apabila laporan disampaikan pada tanggal 1', as in huruf a and b)", True),
    ("Pasal 72", "mulai belaku", "'belaku' for 'berlaku'", True),
    ("Lampiran I huruf A angka 1 huruf b", "pada pada https://buku.kemendikdasmen.go.id/", "'pada' printed twice",
     True),
    ("Lampiran I huruf A angka 3 huruf d", "Pelaksanaan evaluasi/asesmen pembelajaran dan bermain",
     "BOP Kesetaraan: the Lampiran label repeats the BOP PAUD wording ('dan bermain'); Pasal 48 ayat (1) huruf d "
     "prints 'pelaksanaan kegiatan asesmen dan evaluasi pembelajaran'", True),
    ("Lampiran I huruf B angka 1 huruf d",
     "Kegiatan lainnya yang relevan dalam mendukung pelaksanaan penguatan tata kelola Satuan Pendidikan",
     "BOP PAUD Kinerja: printed as a fourth lettered component, but Pasal 39 has three; it reads as the last example "
     "of huruf c (as in angka 3 and 4 huruf c); kept in lampiran_unplaced", False),
    ("Lampiran II huruf A", "Tahapan Perencanaan dan Penganggaran Dana BOS",
     "the heading says 'Dana BOS' while the text and the other headings cover Dana BOSP", False),
    ("Lampiran II huruf A angka 6", "aplikasi kegiatan dan anggaran Satuan Pendidikan",
     "'rencana' is missing (elsewhere 'aplikasi rencana kegiatan dan anggaran Satuan Pendidikan')", True),
]

# ------------------------------------------------------------------ text layer

MARK = re.compile(r"^(?:\((\d+)\)|([a-z])\.|(\d+)\.|(\d+)\)|([a-z])\)|([A-Z])\.)\s+(.*)$")
KINDS = ["ayat", "huruf", "angka", "butir", "subbutir", "bagian"]


def read_lines(path):
    out = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, check=True).stdout
    pages = out.split("\f")
    if not pages[-1].strip():
        pages = pages[:-1]
    if len(pages) != PAGES:
        sys.exit(f"expected {PAGES} pages, got {len(pages)}")
    lines = []
    for no, page in enumerate(pages, 1):
        for ln in page.split("\n"):
            s = ln.strip()
            if not s or re.fullmatch(r"-\s*\d+\s*-", s) or s == "SALINAN":
                continue
            lines.append((no, s))
    return pages, lines


def join(parts):
    text = ""
    for p in parts:
        p = re.sub(r"\s+", " ", p)
        if not text:
            text = p
        elif text.endswith("/") or (text.endswith("-") and text[-2:-1].isalpha()):
            text += p
        else:
            text += " " + p
    return text


def parse(lines, tails=None):
    """Nested list items from (page, line) pairs: [{"no", "text", "items"}]; text before the first marker is
    returned as lead. A marker only counts when it continues its list (next letter or number) or starts a new one
    ("a", "1", "(1)", "A"); anything else is a wrapped line, such as "(1) huruf a meliputi:"."""
    root = {"items": [], "_parts": []}
    stack = [("root", None, root)]
    after = None

    def succ(v):
        return str(int(v) + 1) if v.isdigit() else chr(ord(v) + 1)

    for page, s in lines:
        m = MARK.match(s)
        accept = False
        if m:
            idx = next(i for i in range(6) if m.group(i + 1) is not None)
            kind, val = KINDS[idx], m.group(idx + 1)
            kinds = [k for k, _, _ in stack]
            if kind in kinds:
                cur = next(v for k, v, _ in reversed(stack) if k == kind)
                accept = val == succ(cur)
            else:
                accept = val in ("1", "a", "A")
        if accept:
            after = None
            no = {"ayat": f"({val})", "huruf": val, "angka": val, "butir": f"{val})", "subbutir": f"{val})",
                  "bagian": val}[kind]
            node = {"no": no, "page": page, "_parts": [m.group(7)], "items": []}
            if kind in kinds:
                while stack[-1][0] != kind:
                    stack.pop()
                stack.pop()
            stack[-1][2]["items"].append(node)
            stack.append((kind, val, node))
            continue
        if after is not None:
            after["_after"].append(s)
        elif any(s.startswith(t) for t in (tails or [])):  # the ayat text continues after its list
            while stack[-1][0] not in ("ayat", "root"):
                stack.pop()
            after = stack[-1][2]
            after["_after"] = [s]
        else:
            stack[-1][2]["_parts"].append(s)

    def fin(n):
        out = {}
        if "no" in n:
            out["no"] = n["no"]
            out["page"] = n["page"]
        out["text"] = join(n["_parts"])
        if n["items"]:
            out["items"] = [fin(c) for c in n["items"]]
        if "_after" in n:
            out["text_after"] = join(n["_after"])
        return out
    r = fin(root)
    return r.get("text", ""), r.get("items", [])


def article(lines, n):
    heads = [i for i, (_, s) in enumerate(lines) if s == f"Pasal {n}"]
    if len(heads) != 1:
        sys.exit(f"Pasal {n}: {len(heads)} headings")
    i = heads[0] + 1
    body = []
    while i < len(lines) and not re.fullmatch(r"(Pasal \d+|Bagian \S+|BAB [IVXL]+|Agar\s.*)", lines[i][1]) \
            and not lines[i][1].startswith("Agar"):
        body.append(lines[i])
        i += 1
    tails = [t for (a, _), t in TAILS.items() if a == n]
    lead, items = parse(body, tails)
    art = {"ref": f"Pasal {n}", "page": lines[heads[0]][0]}
    if lead:
        art["text"] = lead
    if items:
        art["items"] = items
    return art


def section(lines, start, end):
    i = next(k for k, (_, s) in enumerate(lines) if s.startswith(start))
    j = next(k for k in range(i + 1, len(lines)) if re.match(end, lines[k][1]))
    return lines[i + 1:j]


def find(items, no):
    hits = [x for x in items if x["no"] == no]
    if len(hits) != 1:
        sys.exit(f"item {no}: {len(hits)} hits")
    return hits[0]


def label_of(text):
    """Printed item text without the list connector."""
    return re.sub(r"(;|;\.?\s*dan|;\s*dan/atau|,?\s*dan/atau|\.|:)$", "", text.strip()).strip()


def node(arts, n, ayat=None, huruf=None):
    x = arts[n]
    if ayat:
        x = find(x["items"], ayat)
    if huruf:
        x = find(x["items"], huruf)
    return x


def ref(n, ayat=None, huruf=None):
    r = f"Pasal {n}"
    if ayat:
        r += f" ayat {ayat}"
    if huruf:
        r += f" huruf {huruf}"
    return r


def norm(t):
    return re.sub(r"\s+", " ", t).strip()


def texts(data):
    """Printed text units of the output: every "text" and "label" under sets, funds, definitions, articles,
    prohibitions and management (fields written by this script, such as notes, are skipped)."""
    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ("text", "label", "text_after") and isinstance(v, str):
                    yield v
                elif isinstance(v, (dict, list)):
                    yield from walk(v)
        elif isinstance(o, list):
            for v in o:
                yield from walk(v)
    for k in ("definitions", "funds", "sets", "articles", "prohibitions", "management"):
        yield from walk(data[k])


# ------------------------------------------------------------------ build


def build(src):
    path = os.path.join(src, PDF)
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    if sha != PDF_SHA256:
        sys.exit(f"{PDF}: SHA-256 {sha}, expected {PDF_SHA256}")
    pages, lines = read_lines(path)
    whole = norm(" ".join(s for _, s in lines))
    bad = []

    def need(cond, msg):
        if not cond:
            bad.append(msg)

    # source facts
    for printed in ["NOMOR 8 TAHUN 2026", "PETUNJUK TEKNIS PENGELOLAAN DANA BANTUAN OPERASIONAL SATUAN PENDIDIKAN",
                    "pada tanggal 5 Februari 2026", "pada tanggal 6 Februari 2026",
                    "BERITA NEGARA REPUBLIK INDONESIA TAHUN 2026 NOMOR 89",
                    "Peraturan Menteri ini mulai berlaku pada tanggal diundangkan",
                    "Menteri Pendidikan Dasar dan Menengah Nomor 8 Tahun 2025 tentang Petunjuk Teknis Pengelolaan Dana "
                    "Bantuan Operasional Satuan Pendidikan (Berita Negara Republik Indonesia Tahun 2025 Nomor 325) "
                    "dicabut dan dinyatakan tidak berlaku", "Salinan sesuai dengan aslinya."]:
        need(printed in whole, f"source fact not printed: {printed}")

    # Pasal 1
    defs_lines = []
    i = next(k for k, (_, s) in enumerate(lines) if s == "Pasal 1") + 1
    while lines[i][1] != "Pasal 2":
        defs_lines.append(lines[i])
        i += 1
    lead1, defs = parse(defs_lines)
    need(len(defs) == 34, f"Pasal 1: {len(defs)} definitions, expected 34")
    definitions = [dict(d, ref=f"Pasal 1 angka {d['no']}") for d in defs if int(d["no"]) in DEFINITIONS]

    arts = {n: article(lines, n) for n in ARTICLES}

    # Lampiran I and II
    lamp1 = section(lines, "RINCIAN KOMPONEN PENGGUNAAN", r"MENTERI\s+PENDIDIKAN")
    lamp1 = [x for x in lamp1 if x[1] != "DANA BANTUAN OPERASIONAL SATUAN PENDIDIKAN"]
    _, l1 = parse(lamp1)
    need([x["no"] for x in l1] == ["A", "B", "C"], "Lampiran I: parts A, B, C")
    lamp2_start = next(k for k, (_, s) in enumerate(lines) if s == "LAMPIRAN II")
    i = next(k for k in range(lamp2_start, len(lines)) if lines[k][1] == "SATUAN PENDIDIKAN"
             and lines[k - 1][1].startswith("TEKNIS PENGELOLAAN"))
    j = next(k for k in range(i, len(lines)) if re.match(r"MENTERI\s+PENDIDIKAN", lines[k][1]))
    _, l2 = parse(lines[i + 1:j])
    need([x["no"] for x in l2] == ["A", "B", "C"] and [len(x["items"]) for x in l2] == [6, 4, 5],
         "Lampiran II: A (6), B (4), C (5)")

    # component sets
    sets = []
    n_components = n_examples = 0
    for key, fund, kind, group, defno, (pn, ayat), (lp, la), names in SETS:
        lst = node(arts, pn, ayat)["items"]
        got = [label_of(x["text"]) for x in lst]
        need(got == names, f"{key}: components {got}")
        lamp = find(find(l1, lp)["items"], la)
        shape = [len(x.get("items", [])) for x in lamp["items"]]
        need(shape == LAMPIRAN_SHAPE[key], f"{key}: Lampiran shape {shape}")
        comps = []
        for x in lst:
            c = {"no": x["no"], "label": label_of(x["text"]), "ref": ref(pn, ayat, x["no"])}
            hits = [y for y in lamp["items"] if y["no"] == x["no"]]
            if hits:
                y = hits[0]
                m = re.match(r"(.*?) merupakan komponen", y["text"])
                c["lampiran"] = {"ref": f"Lampiran I huruf {lp} angka {la} huruf {y['no']}", "page": y["page"],
                                 "label": m.group(1) if m else label_of(y["text"]), "text": y["text"]}
                if y.get("items"):
                    c["lampiran"]["items"] = y["items"]
                n_examples += len(y.get("items", []))
            if (key, x["no"]) in APPLIES_TO:
                units_, printed = APPLIES_TO[(key, x["no"])]
                need(printed in c["lampiran"]["label"], f"{key} {x['no']}: '{printed}' not in the Lampiran label")
                c["applies_to"] = units_
                c["applies_to_basis"] = c["lampiran"]["ref"]
            if (key, x["no"]) in MANDATORY:
                a = node(arts, *MANDATORY[(key, x["no"])])
                need("merupakan komponen wajib" in a["text"], f"{key} {x['no']}: not 'komponen wajib'")
                c["mandatory"] = True
                c["mandatory_ref"] = ref(*MANDATORY[(key, x["no"])])
            lim = []
            for sk, sn, lk, pct, (an, aa, ah), unit, purpose in LIMITS:
                if (sk, sn) != (key, x["no"]):
                    continue
                t = node(arts, an, aa, ah)["text"]
                if ah:
                    t = node(arts, an, aa)["text"] + " " + t
                phrase = "paling sedikit" if lk == "min" else "paling banyak"
                need(phrase in t and f"{pct}% ({WORDS[pct]} persen)" in t, f"{key} {sn}: {pct}% not in {ref(an, aa, ah)}")
                if unit:
                    need(unit in t, f"{key} {sn}: '{unit}' not in {ref(an, aa, ah)}")
                if purpose:
                    need(f"untuk {purpose}" in t, f"{key} {sn}: '{purpose}' not in {ref(an, aa, ah)}")
                fund_reg = {"bop_paud_reguler": "Dana BOP PAUD Reguler", "bos_reguler": "Dana BOS Reguler",
                            "bop_kesetaraan_reguler": "Dana BOP Kesetaraan Reguler"}[key]
                need(f"keseluruhan jumlah alokasi {fund_reg}" in t, f"{key} {sn}: basis not in {ref(an, aa, ah)}")
                e = {"kind": lk, "percent": pct, "of": f"keseluruhan jumlah alokasi {fund_reg} yang diterima"}
                if unit:
                    e["applies_to"] = unit
                if purpose:
                    e["for"] = purpose
                e["ref"] = ref(an, aa, ah)
                lim.append(e)
            if lim:
                c["limits"] = lim
            if (key, x["no"]) in HONOR_RULES:
                c["requirements_ref"] = [ref(a, b) for a, b in HONOR_RULES[(key, x["no"])]]
            comps.append(c)
        if key == "bos_kinerja_prestasi":  # Pasal 45 ayat (3): an extra component for sekolah pengimbas
            a3 = node(arts, 45, "(3)")["text"]
            need("komponen pembinaan dan pengembangan prestasi" in a3, "Pasal 45 (3)")
            y = find(lamp["items"], "d")
            m = re.match(r"(.*?) merupakan komponen", y["text"])
            comps.append({"no": None, "label": "pembinaan dan pengembangan prestasi", "ref": "Pasal 45 ayat (3)",
                          "required_for": "sekolah pengimbas", "required_for_ref": "Pasal 45 ayat (4)",
                          "lampiran": {"ref": "Lampiran I huruf B angka 2 huruf d", "page": y["page"],
                                       "label": m.group(1), "text": y["text"], "items": y["items"]}})
            n_examples += len(y["items"])
        known = {c["lampiran"]["ref"] for c in comps if "lampiran" in c}
        unplaced = [{"no": y["no"], "page": y["page"], "text": y["text"]} for y in lamp["items"]
                    if f"Lampiran I huruf {lp} angka {la} huruf {y['no']}" not in known]
        if key == "bop_paud_kinerja":
            need([u["no"] for u in unplaced] == ["d"], "bop_paud_kinerja: Lampiran d expected unplaced")
        else:
            need(not unplaced, f"{key}: Lampiran items without a component: {unplaced}")
        defn = find(defs, str(defno))
        fund_label = {"bop_paud": "Dana BOP PAUD", "bos": "Dana BOS", "bop_kesetaraan": "Dana BOP Kesetaraan"}[fund]
        s = {"key": key, "fund": fund, "label": f"{fund_label} {kind}", "kind": kind}
        need(f"selanjutnya disebut {s['label']} adalah" in defn["text"], f"{key}: definition")
        if group:
            s["recipient_group"] = group
        s["definition"] = {"ref": f"Pasal 1 angka {defno}", "text": defn["text"]}
        s["components_ref"] = ref(pn, ayat)
        s["lampiran_ref"] = f"Lampiran I huruf {lp} angka {la}"
        s["lampiran_title"] = lamp["text"]
        s["components"] = comps
        if unplaced:
            s["lampiran_unplaced"] = unplaced
        n_components += len(comps)
        sets.append(s)

    funds = []
    for key, label, defno, (kn, ka), (un, ua) in FUNDS:
        kinds = [label_of(x["text"]) for x in node(arts, kn, ka)["items"]]
        need(kinds == [f"{label} Reguler", f"{label} Kinerja", f"{label} Afirmasi"], f"{key}: kinds {kinds}")
        defn = find(defs, str(defno))
        funds.append({"key": key, "label": label,
                      "definition": {"ref": f"Pasal 1 angka {defno}", "text": defn["text"]},
                      "units": [label_of(x["text"]) for x in node(arts, un, ua)["items"]], "units_ref": ref(un, ua),
                      "kinds_ref": ref(kn, ka), "sets": [s[0] for s in SETS if s[1] == key]})

    # reporting
    deadlines = []
    for d in DEADLINES:
        t = node(arts, *d["ref"])["text"]
        need(d["printed"] in t, f"deadline {d['key']}: '{d['printed']}' not in {ref(*d['ref'])}")
        e = {"key": d["key"], "report": label_of(re.sub(r"^tanggal \d+ \w+ tahun anggaran \w+ untuk ", "", t)),
             "month": d["month"], "day": d["day"], "year": d["year"], "funds": d["funds"], "ref": ref(*d["ref"]),
             "basis_for": node(arts, *d["basis_for"])["text"], "basis_for_ref": ref(*d["basis_for"])}
        if d.get("contents"):
            e["contents"] = [label_of(x["text"]) for x in arts[d["contents"]]["items"]]
            e["contents_ref"] = ref(d["contents"])
        deadlines.append(e)
    need(len(deadlines[1]["contents"]) == 3, "Pasal 57: 3 reports")
    t58 = node(arts, 58, "(2)")["text"]
    need("minimal 50% (lima puluh persen)" in t58, "Pasal 58 (2): 50%")
    reductions = []
    for stage, pct, frm, to, r, printed in REDUCTIONS:
        t = node(arts, *r)["text"]
        need(f"{pct}% ({PERCENT_WORDS[pct]} persen)" in t and printed in t, f"reduction {ref(*r)}: {t}")
        reductions.append({"stage": stage, "percent": pct, "from": {"month": frm[0], "day": frm[1]},
                           "to": {"month": to[0], "day": to[1]}, "text": t, "ref": ref(*r)})
    cutoffs = []
    for c in CUTOFFS:
        t = node(arts, *c["ref"])["text"]
        need(c["printed"] in t and c["consequence"] in t, f"cutoff {ref(*c['ref'])}")
        cutoffs.append({"report": c["report"], "month": c["month"], "day": c["day"], "year": c["year"],
                        "consequence": c["consequence"], "ref": ref(*c["ref"])})

    prohibitions = []
    for key, who, (pn, pa), count in PROHIBITIONS:
        a = node(arts, pn, pa)
        need(len(a["items"]) == count, f"{ref(pn, pa)}: {len(a['items'])} prohibitions, expected {count}")
        prohibitions.append({"key": key, "who": who, "ref": ref(pn, pa), "text": a["text"],
                             "items": [{"no": x["no"], "text": x["text"], "label": label_of(x["text"])}
                                       for x in a["items"]],
                             "sanction_ref": ref(pn, "(2)"), "sanction": node(arts, pn, "(2)")["text"]})
    need("Pemerintah Daerah dilarang" in node(arts, 69, "(1)")["text"], "Pasal 69 (1)")
    need("kepala Satuan Pendidikan dan tim BOS sekolah dilarang" in node(arts, 66, "(1)")["text"], "Pasal 66 (1)")

    data = {
        "source": {
            "title": "Peraturan Menteri Pendidikan Dasar dan Menengah Republik Indonesia Nomor 8 Tahun 2026 tentang "
                     "Petunjuk Teknis Pengelolaan Dana Bantuan Operasional Satuan Pendidikan",
            "short": REF, "set": "2026-02-05", "promulgated": "2026-02-06", "in_force": "2026-02-06",
            "gazette": "Berita Negara Republik Indonesia Tahun 2026 Nomor 89", "pages": PAGES,
            "revokes": "Peraturan Menteri Pendidikan Dasar dan Menengah Nomor 8 Tahun 2025 tentang Petunjuk Teknis "
                       "Pengelolaan Dana Bantuan Operasional Satuan Pendidikan (Berita Negara Republik Indonesia "
                       "Tahun 2025 Nomor 325)",
            "revokes_ref": "Pasal 75", "file": PDF, "sha256": PDF_SHA256, "url": PDF_URL,
        },
        "codes": {
            "printed": False,
            "note": "Permendikdasmen 8/2026 prints no account codes (kode rekening), activity codes or spending "
                    "types (jenis belanja). A component is identified by its set key and printed letter (no). "
                    "The arkas field contains the application's separately published references.",
        },
        "arkas": build_arkas(src),
        "definitions": definitions,
        "funds": funds,
        "sets": sets,
        "reporting": {
            "deadlines": deadlines,
            "tahap_2_minimum": {"percent": 50, "text": t58, "ref": "Pasal 58 ayat (2)"},
            "late_reductions": reductions,
            "late_reductions_note": "Pasal 59 ayat (1): reductions apply to the next stage of Dana BOP PAUD Reguler, "
                                    "Dana BOS Reguler and Dana BOP Kesetaraan Reguler. The text does not name which "
                                    "report each window follows; by its dates, stage I windows follow the annual "
                                    "report (due 31 January) and stage II windows the stage I report (due 31 July).",
            "cutoffs": cutoffs,
        },
        "prohibitions": prohibitions,
        "management": {"ref": "Lampiran II", "page": l2[0]["page"], "stages": l2},
        "articles": [arts[n] for n in ARTICLES],
        "notes": [
            "Lampiran I gives no details for the component 'pembayaran honor'; its conditions are in Pasal 38 ayat "
            "(5) (BOP PAUD Reguler), Pasal 43 and 44 (BOS Reguler) and Pasal 48 ayat (5) (BOP Kesetaraan Reguler).",
            "Component names in the Pasal and in Lampiran I differ in wording in several places (e.g. 'sekolah' and "
            "'Satuan Pendidikan'); label keeps the Pasal, lampiran.label the Lampiran heading, both as printed.",
            "Percentages are of the whole Reguler allocation the unit receives in the year (as printed), not of "
            "the spending so far.",
            "Pasal 44: the honor limit of Pasal 42 ayat (4) and the NUPTK requirement of Pasal 43 ayat (2) huruf c "
            "may be waived while a natural or non-natural disaster status is in force. Pasal 74: in disaster areas "
            "the use of Reguler funds may be adjusted with the Minister's approval.",
            "Disbursement stages (tahap I, tahap II) and their shares follow the finance minister's regulation on "
            "non-physical DAK (Pasal 32 ayat (2)); this regulation prints no shares.",
        ],
        "errata": [{"ref": r, "printed": p, "reason": w, "resolved": ok} for r, p, w, ok in ERRATA],
    }
    # second reading of the same PDF with pdfplumber: every text unit must occur in it (letters and digits)
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        plumb = " ".join(re.sub(r"(?m)^\s*-\s*\d+\s*-\s*$", " ", pg.extract_text() or "") for pg in pdf.pages)
    plumb = re.sub(r"[^a-z0-9]", "", plumb.lower())
    n_units = 0
    for u in texts(data):
        n_units += 1
        need(re.sub(r"[^a-z0-9]", "", u.lower()) in plumb, f"not in the pdfplumber text: {u[:120]}")
    dump = json.dumps(data, ensure_ascii=False)
    for r, p, w, ok in ERRATA:
        need(p in dump, f"erratum not in the data: {p}")
        need(norm(p) in whole, f"erratum not in the PDF: {p}")
    if bad:
        for b in bad:
            print("check failed:", b[:300])
        sys.exit(1)
    counts = {"funds": len(funds), "sets": len(sets), "components": n_components,
              "lampiran_examples": n_examples, "articles": len(arts), "definitions": len(definitions),
              "prohibitions": sum(len(p["items"]) for p in prohibitions), "deadlines": len(deadlines),
              "late_reductions": len(reductions), "errata": len(ERRATA), "text_units_checked": n_units,
              "arkas_activity_rows": sum(len(rows) for rows in data["arkas"]["activity_codes"].values()),
              "arkas_account_rules": len(data["arkas"]["account_rules"])}
    return data, counts


def main(src, out_dir):
    data, counts = build(src)
    out = os.path.join(out_dir, "komponen-bosp")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "komponen-bosp.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("komponen-bosp:", ", ".join(f"{v} {k}" for k, v in counts.items()))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
