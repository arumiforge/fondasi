#!/usr/bin/env python3
"""Build the data set `klasifikasi-ddc`: Dewey Decimal Classification captions for school libraries (catalog feature
ADM-27, docs/school-library.md): the 10 main classes, 100 divisions and 1,000 sections of the DDC 23 Summaries.

Source (sources/klasifikasi-ddc/SOURCE.txt; untrusted input, parsed only):
  - OCLC, "DDC 23 Summaries" (ddc23-summaries.pdf, 17 pages), linked as "Dewey Summaries" from OCLC's Dewey
    resources page. © OCLC. The PDF is not kept in the repository (OCLC copyright; Arumi Studios' permission covers use
    in its apps, not redistribution of OCLC's document): the converter downloads it into CACHE_DIR when missing and
    stops unless its SHA-256 matches.

Parsing: `pdftotext -layout`, page 6 (Main Classes, one column), page 7 (Hundred Divisions) and pages 8-17 (Thousand
Sections, one page per main class), two columns of "number caption" each. The script stops unless every summary line
parses, the counts are 10 / 100 / 1,000, every number of each level is present once and in order, every parent exists,
each section page carries its class number as heading, every number-caption pair equals an independent reading of
the word coordinates (pdfplumber: words on the number's line, inside its column), and every erratum applies once.
Captions stay exactly as printed. Two captions are split wrongly across lines in the PDF (a word printed at the end of
the line above); `label_en` holds the caption as meant, `label_en_printed` the printed text, and `errata` lists them
(F-031). Status is read from the printed caption: "[Unassigned]" -> unassigned, "(Optional number)" -> optional.

Indonesian captions (`label_id`) come only from an official Indonesian source (Perpustakaan Nasional). None was
reachable (see INDONESIAN below), so every `label_id` is null; nothing is translated here.

  python3 -I tools/converters/klasifikasi-ddc.py sources/klasifikasi-ddc data/klasifikasi-ddc CACHE_DIR
"""
import collections
import hashlib
import json
import os
import re
import subprocess
import sys

PDF_NAME = "ddc23-summaries.pdf"
PDF_URL = "https://www.oclc.org/content/dam/oclc/dewey/ddc23-summaries.pdf"
PDF_SHA256 = "87d9b5a163404878b05b675271a4b86ec3218e7646aa155657beac303c2bc455"
PDF_PAGES = 17
PAGE_CLASSES, PAGE_DIVISIONS, FIRST_SECTION_PAGE = 6, 7, 8

PAGE_NOTE = "Consult schedules for complete and exact headings"
INTRO_NOTE = ("The headings associated with the numbers in the summaries have been edited for browsing purposes, and "
              "do not necessarily match the complete headings found in the schedules.")

# OCLC's current notice for posting the DDC23 Summaries ("the first three levels of the DDC"): WebDewey Commercial
# License Agreement, version date 2026-07-10, section 4.2 ("display the following notice verbatim on the initial screen
# where the DDC23 Summaries are first presented"; "Company will update [YYYY] annually as appropriate"). The Summaries
# PDF itself prints no notice.
NOTICE_TEMPLATE = ("The Dewey Decimal Classification is © 2003–[YYYY] OCLC, Inc. Used with Permission. DDC, Dewey, "
                   "Dewey Decimal Classification and WebDewey are registered trademarks/service marks of OCLC, Inc.")
NOTICE_YEAR = "2026"
LICENCE = ("DDC captions © OCLC, used under a permission held by Arumi Studios for education and community service "
           "(document kept outside the repository); not for redistribution outside Arumi Studios apps.")

# Printing errors (F-031): (level, number, printed caption) -> caption as meant, reason.
ERRATA = [
    ("division", "350", "Public administration & military science Social",
     "Public administration & military science",
     "the first word of the 360 caption is printed at the end of the 350 line (p. 7); section 350 prints "
     "'Public administration and military science' (p. 11)"),
    ("division", "360", "problems & social services",
     "Social problems & social services",
     "'Social' is printed at the end of the 350 line above (p. 7); section 361 prints 'Social problems and "
     "services' (p. 11)"),
    ("section", "710", "Area planning and landscape architecture Area",
     "Area planning and landscape architecture",
     "the first word of the 711 caption is printed at the end of the 710 line (p. 15); division 710 prints "
     "'Area planning & landscape architecture' (p. 7)"),
    ("section", "711", "planning (Civic art)",
     "Area planning (Civic art)",
     "'Area' is printed at the end of the 710 line above (p. 15)"),
]

STATUS_BY_CAPTION = {"[Unassigned]": "unassigned", "(Optional number)": "optional"}

INDONESIAN = {
    "status": "not available: no official Indonesian caption reached; every label_id is null",
    "rule": "label_id only from a Perpustakaan Nasional publication, with source and page; never translated by Arumi "
            "Studios or taken from university, school or blog copies.",
    "checked": [
        {"title": "Pedoman Pengolahan Bahan Perpustakaan (edisi revisi)", "publisher": "Perpustakaan Nasional RI",
         "year": 2013, "isbn": "978-979-008-458-2",
         "copy": "repository.unsri.ac.id/37116 (mirror of the Perpusnas publication)",
         "sha256": "690d3426a8dc73013f11f16043e37b6cc0f9c1de17d7292e57a8660f53ec7bdd",
         "finding": "Names DDC edition 23 as the scheme (3.12.2) and prints a few full notations for Indonesian "
                    "subjects (3.12.3, e.g. 499.221, 899.221, 959.8); prints no main classes, divisions or sections."},
        {"title": "Perluasan dan penyesuaian notasi DDC untuk wilayah Indonesia, Ed. 4", "publisher":
         "Perpustakaan Nasional RI", "year": 2015, "isbn": "978-979-008-680-7",
         "copy": "lib.unair.ac.id/wplib/wp-content/uploads/2023/07/PERPUSNAS_DDC_2015.pdf",
         "sha256": "44f0b6d367a62b66c043689969ce5e219e40f68f7ce1d593350ed49486d39a4a",
         "finding": "Only the area table -598 (Indonesia to kabupaten/kota); no three-digit captions."},
        {"title": "Peraturan Perpustakaan Nasional 4/2024 (Standar Nasional Perpustakaan Sekolah/Madrasah)",
         "publisher": "Perpustakaan Nasional RI", "year": 2024,
         "copy": "sources/standar-perpustakaan/",
         "finding": "Names the 'bagan klasifikasi Dewey (Dewey Decimal Classification)'; no captions."},
    ],
    "not_reached": [
        "Terjemahan Klasifikasi Desimal Dewey: DDC ringkas edisi ke-14 (Perpustakaan Nasional RI, 2011/2013; "
        "library catalogue records only, no digital copy found)",
        "Terjemahan Klasifikasi Desimal Dewey: DDC ringkas edisi ke-15 (Perpustakaan Nasional RI, 2018 per one "
        "library catalogue record; OCLC's translations page lists an Indonesian Abridged Edition 15 by the National "
        "Library of Indonesia)",
        "perpusnas.go.id, jdih.perpusnas.go.id, ejournal.perpusnas.go.id, opac.perpusnas.go.id (Cloudflare 403 from "
        "this cloud, also in a headless browser)",
    ],
    "copyright": "OCLC's translations page states that all copyright rights in the DDC are owned by OCLC, Inc.; the "
                 "Perpusnas translations are OCLC-licensed translations.",
}


def run(args):
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(cache):
    os.makedirs(cache, exist_ok=True)
    path = os.path.join(cache, PDF_NAME)
    if not os.path.exists(path):
        subprocess.run(["curl", "-sSfL", "--retry", "3", "-m", "300", "-o", path + ".part", PDF_URL], check=True)
        os.replace(path + ".part", path)
    got = sha256(path)
    if got != PDF_SHA256:
        raise SystemExit(f"{path}: SHA-256 {got}, expected {PDF_SHA256} (OCLC changed the file: review, then update)")
    return path


def pages(pdf, mode):
    text = run(["pdftotext", mode, "-enc", "UTF-8", pdf, "-"])
    parts = text.split("\f")
    if len(parts) < PDF_PAGES:
        raise SystemExit(f"{len(parts)} pages in pdftotext {mode}, expected {PDF_PAGES}")
    return parts


ONE = re.compile(r"^\s*(\d{3})\s+(\S.*?)\s*$")
TWO = re.compile(r"^\s*(\d{3})\s+(\S.*?)\s{2,}(\d{3})\s+(\S.*?)\s*$")


def parse_layout(pdf):
    """Return {level: [(number, caption, page)]} from the layout text, columns read left then right."""
    text = pages(pdf, "-layout")
    out = {"class": [], "division": [], "section": []}
    headings = {}
    for pno in range(PAGE_CLASSES, PDF_PAGES + 1):
        level = "class" if pno == PAGE_CLASSES else "division" if pno == PAGE_DIVISIONS else "section"
        left, right = [], []
        for line in text[pno - 1].splitlines():
            s = line.strip()
            if not s or s == PAGE_NOTE:
                continue
            if s in ("DDC 23 Summaries", "Main Classes", "Second Summary", "Hundred Divisions", "Third Summary",
                     "Thousand Sections"):
                continue
            if level == "section" and re.fullmatch(r"\d00", s):
                headings[pno] = s
                continue
            m = TWO.match(line) if level != "class" else None
            if m:
                left.append((m[1], m[2], pno))
                right.append((m[3], m[4], pno))
                continue
            m = ONE.match(line)
            if m and level == "class":
                left.append((m[1], m[2], pno))
                continue
            raise SystemExit(f"p. {pno}: line not parsed: {line!r}")
        out[level].extend(left + right)
    for pno in range(FIRST_SECTION_PAGE, PDF_PAGES + 1):
        want = f"{pno - FIRST_SECTION_PAGE}00"
        if headings.get(pno) != want:
            raise SystemExit(f"p. {pno}: heading {headings.get(pno)!r}, expected {want}")
    return out


def coordinate_pairs(pdf):
    """Independent reading with pdfplumber: every number word at a column's left edge, paired with the words whose
    vertical centre lies within 3.5 pt of the number's, right of it and inside the same column."""
    import pdfplumber  # noqa: E402 (only needed here)

    pairs = {}
    with pdfplumber.open(pdf) as doc:
        for pno in range(PAGE_CLASSES, PDF_PAGES + 1):
            words = doc.pages[pno - 1].extract_words(x_tolerance=1.5, y_tolerance=1)
            nums = [w for w in words if re.fullmatch(r"\d{3}", w["text"]) and (w["x0"] < 60 or 315 < w["x0"] < 335)]
            for n in nums:
                cy = (n["top"] + n["bottom"]) / 2
                hi = 315 if n["x0"] < 60 else 10_000
                cap = sorted((w for w in words if w is not n and n["x1"] < w["x0"] < hi
                              and abs((w["top"] + w["bottom"]) / 2 - cy) < 3.5), key=lambda w: w["x0"])
                pairs[(pno, n["text"])] = " ".join(w["text"] for w in cap)
    return pairs


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def expected_numbers(level):
    if level == "class":
        return [f"{i}00" for i in range(10)]
    if level == "division":
        return [f"{i:02d}0" for i in range(100)]
    return [f"{i:03d}" for i in range(1000)]


def parent_of(level, number):
    if level == "class":
        return None
    if level == "division":
        return number[0] + "00"
    return number[:2] + "0"


def build(pdf):
    parsed = parse_layout(pdf)
    pairs = coordinate_pairs(pdf)
    n_layout = sum(len(v) for v in parsed.values())
    if len(pairs) != n_layout:
        raise SystemExit(f"{n_layout} entries from the layout text, {len(pairs)} numbers found by coordinates")
    for level, rows in parsed.items():
        for number, caption, page in rows:
            if norm(pairs.get((page, number), "")) != norm(caption):
                raise SystemExit(f"p. {page} {number}: layout {caption!r}, coordinates {pairs.get((page, number))!r}")

    errata_index = {(lv, n): (printed, meant, reason) for lv, n, printed, meant, reason in ERRATA}
    used = set()
    entries, errata = [], []
    for level in ("class", "division", "section"):
        rows = parsed[level]
        numbers = [n for n, _, _ in rows]
        if numbers != expected_numbers(level):
            dup = [n for n, c in collections.Counter(numbers).items() if c > 1]
            raise SystemExit(f"{level}: {len(numbers)} numbers, duplicates {dup}, expected the full ordered list")
        for number, caption, page in rows:
            caption = norm(caption)
            entry = {"number": number, "level": level, "parent": parent_of(level, number)}
            key = (level, number)
            if key in errata_index:
                printed, meant, reason = errata_index[key]
                if caption != printed:
                    raise SystemExit(f"erratum {key}: printed {caption!r}, listed {printed!r}")
                used.add(key)
                entry["label_en"] = meant
                entry["label_en_printed"] = printed
                errata.append({"level": level, "number": number, "page": page, "printed": printed, "meant": meant,
                               "reason": reason, "status": "resolved"})
            else:
                entry["label_en"] = caption
            entry["label_id"] = None
            entry["label_id_source"] = None
            entry["status"] = STATUS_BY_CAPTION.get(caption, "assigned")
            entry["page"] = page
            entries.append(entry)
    if used != set(errata_index):
        raise SystemExit(f"errata not used: {sorted(set(errata_index) - used)}")

    index = {(e["level"], e["number"]) for e in entries}
    up = {"division": "class", "section": "division"}
    for e in entries:
        if e["parent"] is not None and (up[e["level"]], e["parent"]) not in index:
            raise SystemExit(f"no parent for {e['level']} {e['number']}")
        if e["status"] == "assigned" and (e["label_en"].startswith("[") or e["label_en"].startswith("(Optional")):
            raise SystemExit(f"unexpected marker in {e['level']} {e['number']}: {e['label_en']!r}")

    notice = NOTICE_TEMPLATE.replace("[YYYY]", NOTICE_YEAR)
    return {
        "name": "Dewey Decimal Classification: DDC 23 Summaries",
        "edition": "DDC 23 (Dewey Decimal Classification and Relative Index, Edition 23)",
        "publisher": "OCLC, Inc.",
        "notice": notice,
        "notice_template": NOTICE_TEMPLATE,
        "licence": LICENCE + " " + notice,
        "notice_rules": [
            "Show `notice` verbatim on the first screen (and in every file or print-out) where DDC captions appear; "
            "update the year to the current year each January (`notice_template`, [YYYY]).",
            "DDC numbers alone (a class number on a catalogue record, spine label or call number) need no captions; "
            "captions (label_en, label_id) are shown only inside Arumi Studios apps, never exported or published "
            "for others to reuse.",
            "OCLC's wording comes from its WebDewey Commercial License Agreement (version date 2026-07-10, section "
            "4.2). If the permission held by Arumi Studios prescribes other wording, that wording wins.",
        ],
        "caption_note": PAGE_NOTE,
        "caption_note_intro": INTRO_NOTE,
        "levels": {
            "class": {"summary": "DDC 23 Summaries: Main Classes", "count": 10, "number": "X00", "page": PAGE_CLASSES},
            "division": {"summary": "Second Summary: Hundred Divisions", "count": 100, "number": "XY0",
                         "page": PAGE_DIVISIONS},
            "section": {"summary": "Third Summary: Thousand Sections", "count": 1000, "number": "XYZ",
                        "pages": [FIRST_SECTION_PAGE, PDF_PAGES]},
        },
        "numbering": "Numbers are three-digit strings as printed. 000, 100 … 900 appear at all three levels (main "
                     "class, its first division, its first section), each with its own caption; an entry is "
                     "identified by level + number. parent: division -> its class (X00), section -> its division "
                     "(XY0).",
        "status_values": {
            "assigned": "a caption is printed",
            "unassigned": "printed '[Unassigned]': the number is not used",
            "optional": "printed '(Optional number)': an option to standard practice; the caption is not printed "
                        "in the Summaries",
        },
        "entries": entries,
        "indonesian": INDONESIAN,
        "errata": errata,
        "source": {
            "title": "DDC 23 Summaries",
            "publisher": "OCLC, Inc.",
            "url": PDF_URL,
            "page": "https://www.oclc.org/en/dewey/resources.html (\"Dewey Summaries\")",
            "sha256": PDF_SHA256,
            "pages": PDF_PAGES,
            "pdf_created": "2015-02-18",
            "pdf_modified": "2024-08-01",
            "printed_date": None,
            "kept_in_sources": False,
        },
    }


def main():
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    src, out, cache = sys.argv[1], sys.argv[2], sys.argv[3]
    if not os.path.isfile(os.path.join(src, "SOURCE.txt")):
        raise SystemExit(f"{src}/SOURCE.txt missing")
    pdf = fetch(cache)
    data = build(pdf)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "klasifikasi-ddc.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    by = collections.Counter((e["level"], e["status"]) for e in data["entries"])
    for level in ("class", "division", "section"):
        print(level, {s: by[(level, s)] for s in ("assigned", "unassigned", "optional")})
    print(f"entries {len(data['entries'])}, errata {len(data['errata'])}, "
          f"label_id filled {sum(e['label_id'] is not None for e in data['entries'])}")


if __name__ == "__main__":
    main()
