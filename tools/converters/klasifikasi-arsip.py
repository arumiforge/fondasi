#!/usr/bin/env python3
"""Build the data set `klasifikasi-arsip`: archive classification codes schools use to number letters and file records
(catalog feature ADM-24, docs/school-admin.md).

Sources (sources/klasifikasi-arsip/, SOURCE.txt; untrusted input, parsed only):
  - Permendagri 83/2022 (2022-09-12), Kode Klasifikasi Arsip di Lingkungan Kementerian Dalam Negeri dan Pemerintah
    Daerah, SALINAN of the Biro Hukum Kemendagri as published by JDIH Kota Bandung. Lampiran A (Kementerian Dalam
    Negeri) and B (Pemerintah Daerah) are read from the PDF's text layer (pdftotext -layout, p. 6-129).
  - KMA 44/2010, Pedoman Penataan Kearsipan di Lingkungan Kementerian Agama (Ditjen Bimas Islam printing, 2011),
    a scan published by Kanwil Kemenag Sulawesi Tengah. Its classification (p. 41-73) is transcribed by hand from
    the page images in klasifikasi_arsip_kemenag.py and checked against the scan's OCR layer.
  - PMA 12/2026, Tata Naskah Dinas pada Kementerian Agama (JDIH BPK), for the use of classifications and
    numbering authority in madrasah, not for the code list.

Kemendagri: every line that starts with a code opens an entry; following lines continue its label. Spaces are
collapsed, a line ending in letter + hyphen joins the next without a space. The script stops unless every code is
unique, every parent exists, children are numbered 1..n without gaps, the count equals an independent count over
`pdftotext -raw`, and every erratum below is used exactly once. Printing errors in codes are corrected only where the
structure shows the code meant (F-031): `code` holds the meant code, `printed_code` the printed one, and `errata`
lists each case. Labels stay exactly as printed (typos included).

  python3 -I tools/converters/klasifikasi-arsip.py sources/klasifikasi-arsip data/klasifikasi-arsip
"""
import collections
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import klasifikasi_arsip_kemenag as KEMENAG  # noqa: E402

PDF_KEMENDAGRI = "Permendagri_No_83_Tahun_2022_Kode_Klasifikasi_Arsip.pdf"
PDF_KEMENAG = "KMA_No_44_Tahun_2010_Pedoman_Penataan_Kearsipan_Kemenag.pdf"
PDF_TATA_NASKAH = "permenag-no-12-tahun-2026.pdf"
SOURCE_HASHES = {
    PDF_KEMENDAGRI: "868da02a73a2ba93fb2d5cbc7a12cde453094d348a7501f166349af4291959d8",
    PDF_KEMENAG: "a1e8eb6d404c66f9f2df1d1c339ab7c95916fa3f3ab07971e3e723fdc3c9ead1",
    PDF_TATA_NASKAH: "01ec67f6a48a6261550eaa4eee511ce3182221a824c5675b227dba2e41d454d9",
}
FIRST_PAGE, LAST_PAGE = 6, 129  # Lampiran

CODE_LINE = re.compile(r"^(\s*)(\d{3}(?:\.\d+)*)\s+(\S.*)$")
SECTION_LINE = re.compile(r"^([AB])\.\s+(KODE KLASIFIKASI ARSIP.*)$")
PAGE_NUMBER = re.compile(r"^\d{1,3}$")

# Printing errors in codes (F-031). (section, page, printed code, label as printed starts with) -> meant code, reason
CODE_ERRATA = [
    ("B", 42, "000.2.2.2", "Laporan dan evaluasi inventarisasi",
     "000.2.1.2", "printed under 000.2.1 right after 000.2.1.1 and before 000.2.2; 000.2.2.2 is printed again "
                  "further down under 000.2.2"),
    ("B", 49, "100.2.1", "Fasilitasi, Koordinasi, Pembinaan dan",
     "100.2.2.1", "printed as a child of 100.2.2 Dekonsentrasi dan Kerjasama (child column) with a three-part code; "
                  "the five children print 100.2.1-100.2.5"),
    ("B", 49, "100.2.2", "Fasilitasi, Koordinasi, Pembinaan dan",
     "100.2.2.2", "second child of 100.2.2, printed 100.2.2"),
    ("B", 49, "100.2.3", "Fasilitasi, Koordinasi, Pembinaan dan",
     "100.2.2.3", "third child of 100.2.2, printed 100.2.3 (100.2.3 Wilayah Administrasi dan Perbatasan follows)"),
    ("B", 49, "100.2.4", "Fasilitasi Kecamatan", "100.2.2.4", "fourth child of 100.2.2, printed 100.2.4"),
    ("B", 49, "100.2.5", "Fasilitasi Pelayanan Umum", "100.2.2.5", "fifth child of 100.2.2, printed 100.2.5"),
    ("B", 52, "270.04.05", "Peta Daerah Pemilihan",
     "200.2.4.5", "printed after 200.2.4.4 as the last child of 200.2.4 (election districts); 270.04.05 has no "
                  "parent in this classification and follows the older pattern of Permendagri 78/2012"),
    ("B", 58, "400.3.11", "Penilaian Akademik",
     "400.3.11.1", "printed as a child of 400.3.11 Penilaian Pendidikan with a three-part code; the three children "
                   "print 400.3.11-400.3.13, which are also the codes of the next two siblings"),
    ("B", 58, "400.3.12", "Penilaian Non Akademik", "400.3.11.2", "second child of 400.3.11, printed 400.3.12"),
    ("B", 58, "400.3.13", "Analisis", "400.3.11.3", "third child of 400.3.11, printed 400.3.13"),
]

# Labels kept as printed although they look misspelt; listed for the education branch schools use (not corrected).
LABEL_NOTES = [
    ("B", "400.3.7.1", "Pemeetaan", "'Pemeetaan' for 'Pemetaan'"),
    ("B", "400.3.10.3", "Setifikasi", "'Setifikasi' for 'Sertifikasi'"),
    ("B", "400.3.9.9", "(Unit kesehatan sekolah", "the parenthesis opened in the label is not closed"),
]

SECTION_USE = {
    "A": "Units of the Kementerian Dalam Negeri (the ministry itself).",
    "B": "Regional governments (provinsi, kabupaten/kota) and their units, which include public schools: SD and SMP "
         "of the kabupaten/kota, SMA, SMK and SLB of the provinsi.",
}


def run(args):
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout


def join(parts):
    out = ""
    for p in parts:
        p = re.sub(r"\s+", " ", p.strip())
        if not out:
            out = p
        elif re.search(r"[A-Za-z0-9(]-$", out):
            out += p
        else:
            out += " " + p
    return out


def parse_kemendagri(pdf):
    sections = []
    cur_sec = None
    cur = None
    header = False
    for page in range(FIRST_PAGE, LAST_PAGE + 1):
        text = run(["pdftotext", "-layout", "-f", str(page), "-l", str(page), pdf, "-"])
        for line in text.split("\n"):
            s = line.strip()
            if not s or PAGE_NUMBER.match(s):
                continue
            if page == LAST_PAGE and s == "MENTERI DALAM NEGERI":
                return sections  # signature block
            m = SECTION_LINE.match(s)
            if m:
                cur_sec = {"key": m.group(1), "title": [m.group(2)], "entries": []}
                sections.append(cur_sec)
                cur, header = None, True
                continue
            if cur_sec is None:
                continue  # Lampiran heading
            m = CODE_LINE.match(line)
            if m:
                cur = {"printed_code": m.group(2), "label": [m.group(3)], "page": page}
                cur_sec["entries"].append(cur)
                header = False
                continue
            if header:
                cur_sec["title"].append(s)
            elif cur is not None:
                cur["label"].append(s)
            else:
                raise SystemExit(f"text before the first code on p. {page}: {s!r}")
    raise SystemExit("signature block not found")


def independent_count(pdf):
    raw = run(["pdftotext", "-raw", "-f", str(FIRST_PAGE), "-l", str(LAST_PAGE), pdf, "-"])
    raw = raw.split("MENTERI DALAM NEGERI\nREPUBLIK INDONESIA,")[0]
    return len(re.findall(r"(?m)^[ \t]*\d{3}(?:\.\d+)*[ \t]+\S", raw))


def build_kemendagri(src):
    pdf = os.path.join(src, PDF_KEMENDAGRI)
    sections = parse_kemendagri(pdf)
    if [s["key"] for s in sections] != ["A", "B"]:
        raise SystemExit("expected sections A and B")
    used = collections.Counter()
    errata = []
    out_sections = []
    total = 0
    for sec in sections:
        codes = []
        seen = {}
        for e in sec["entries"]:
            label = join(e["label"])
            code = e["printed_code"]
            row = {"code": code, "label": label, "page": e["page"]}
            for i, (s, page, printed, start, meant, reason) in enumerate(CODE_ERRATA):
                if s == sec["key"] and page == e["page"] and printed == code and label.startswith(start):
                    used[i] += 1
                    row = {"code": meant, "printed_code": printed, "label": label, "page": e["page"]}
                    errata.append({"section": s, "page": page, "printed": printed, "code": meant, "label": label,
                                   "reason": reason, "status": "resolved"})
            if row["code"] in seen:
                raise SystemExit(f"duplicate code {sec['key']} {row['code']} p. {e['page']} (add an erratum)")
            seen[row["code"]] = row
            codes.append(row)
        # hierarchy
        children = collections.defaultdict(list)
        for row in codes:
            parts = row["code"].split(".")
            row["level"] = len(parts)
            row["parent"] = ".".join(parts[:-1]) if len(parts) > 1 else None
            if row["parent"] and row["parent"] not in seen:
                raise SystemExit(f"no parent for {sec['key']} {row['code']} p. {row['page']}")
            children[row["parent"]].append(row["code"])
        tops = children[None]
        if tops != [f"{i}00" for i in range(10)]:
            raise SystemExit(f"primary codes of {sec['key']}: {tops}")
        for parent, kids in children.items():
            if parent is None:
                continue
            nums = [int(k.split(".")[-1]) for k in kids]
            if nums != list(range(1, len(kids) + 1)):
                raise SystemExit(f"children of {sec['key']} {parent} are numbered {nums}")
        for row in codes:
            row["children"] = len(children.get(row["code"], []))
        total += len(codes)
        ordered = [{k: r[k] for k in ("code", "printed_code", "level", "parent", "label", "children", "page")
                    if k in r} for r in codes]
        out_sections.append({"key": sec["key"], "title": join(sec["title"]), "used_by": SECTION_USE[sec["key"]],
                             "codes": ordered})
    missing = [CODE_ERRATA[i][2] for i in range(len(CODE_ERRATA)) if used[i] != 1]
    if missing:
        raise SystemExit(f"errata not used exactly once: {missing}")
    n_raw = independent_count(pdf)
    if n_raw != total:
        raise SystemExit(f"{total} codes parsed, {n_raw} code lines in pdftotext -raw")
    by_code = {(s["key"], r["code"]): r for s in out_sections for r in s["codes"]}
    for sec, code, printed, reason in LABEL_NOTES:
        if printed not in by_code[(sec, code)]["label"]:
            raise SystemExit(f"label note {code}: {printed!r} not in the label")
        errata.append({"section": sec, "page": by_code[(sec, code)]["page"], "code": code, "printed": printed,
                       "reason": reason, "status": "kept_as_printed"})
    return {
        "scheme": "kemendagri",
        "title": "Kode Klasifikasi Arsip di Lingkungan Kementerian Dalam Negeri dan Pemerintah Daerah",
        "regulation": {
            "type": "Peraturan Menteri Dalam Negeri", "number": "83 Tahun 2022",
            "set": "2022-09-12", "promulgated": "2022-09-23", "gazette": "Berita Negara RI Tahun 2022 Nomor 969",
            "in_force": "2022-09-23",
            "replaces": "Pasal 8 dan Lampiran huruf C Permendagri 78/2012 tentang Tata Kearsipan di Lingkungan "
                        "Kementerian Dalam Negeri dan Pemerintah Daerah (Pasal 5)",
            "purpose": "Pasal 3 ayat (6): kode klasifikasi arsip berfungsi sebagai dasar penomoran surat, "
                       "pemberkasan, penataan, penyusutan, dan penemuan kembali arsip.",
        },
        "code_format": "Numbers: a three-digit primary code (000-900), then secondary, tertiary and further levels "
                       "joined by dots (400.3.5.5). Levels 1-4.",
        "retention": None,
        "sections": out_sections,
        "errata": errata,
    }


def classification_use(src):
    pdf = os.path.join(src, PDF_TATA_NASKAH)
    refs = (
        (52, "Lampiran angka 4",
         "kode Klasifikasi Arsip dalam bentuk kombinasi huruf dan angka",
         "Kode klasifikasi arsip berbentuk gabungan huruf dan angka. Kode dipakai untuk penomoran naskah dinas, "
         "pemeliharaan arsip aktif dan inaktif, serta penyusutan arsip."),
        (53, "Lampiran angka 6 huruf b angka 6",
         "Pemberian nomor Naskah Dinas UPT yang ditandatangani Kepala UPT dilakukan oleh fungsi tata usaha pada UPT.",
         "Tata usaha madrasah sebagai UPT memberi nomor pada naskah dinas yang ditandatangani kepala UPT."),
    )
    rules = []
    for page, ref, evidence, text in refs:
        extracted = run(["pdftotext", "-f", str(page), "-l", str(page), pdf, "-"])
        if evidence not in " ".join(extracted.split()):
            raise SystemExit(f"{PDF_TATA_NASKAH} p. {page}: missing {ref}")
        rules.append({"page": page, "ref": ref, "text": text})
    return {
        "source": {"title": "Peraturan Menteri Agama Nomor 12 Tahun 2026 tentang Tata Naskah Dinas pada Kementerian Agama",
                   "set": "2026-07-13", "file": PDF_TATA_NASKAH, "sha256": SOURCE_HASHES[PDF_TATA_NASKAH],
                   "url": "https://peraturan.bpk.go.id/Download/417834/permenag-no-12-tahun-2026.pdf"},
        "rules": rules,
    }


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    src, out = sys.argv[1], sys.argv[2]
    for name, expected in SOURCE_HASHES.items():
        path = Path(src, name)
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise SystemExit(f"{path}: SHA-256 differs from the pinned source")
    kd = build_kemendagri(src)
    km = KEMENAG.build(os.path.join(src, PDF_KEMENAG))
    km["classification_use"] = classification_use(src)
    os.makedirs(out, exist_ok=True)
    for name, obj in (("kemendagri.json", kd), ("kemenag.json", km)):
        with open(os.path.join(out, name), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)
            f.write("\n")
    for s in kd["sections"]:
        lv = collections.Counter(r["level"] for r in s["codes"])
        print(f"kemendagri {s['key']}: {len(s['codes'])} codes, by level {dict(sorted(lv.items()))}")
    print(f"kemendagri errata: {len(kd['errata'])}")
    lv = collections.Counter(r["level"] for r in km["codes"])
    print(f"kemenag: {len(km['codes'])} codes, by level {dict(sorted(lv.items()))}, errata {len(km['errata'])}")


if __name__ == "__main__":
    main()
