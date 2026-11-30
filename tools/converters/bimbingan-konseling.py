#!/usr/bin/env python3
"""Build the data set `bimbingan-konseling` (ADM-21, ADM-40, ADM-41): a research map of guidance and counselling (BK) for
SD/MI and SMP/MTs, 2024-2026 (F-047), reviewed in F-048: the structure and SKKPD are reference data, the notes are the
evidence behind docs/counselling.md.

Inputs (sources/bimbingan-konseling/):
  - struktur-layanan.json   normative structure of BK services, transcribed from the official documents in DOCS below;
                            every `quote` is checked against the document's text layer and gets its PDF page.
  - regulasi.json           RE-/PG- items: regulations, official documents, government programmes and services
  - penelitian.json         PN- items: research 2024-2026
  - praktik-baik.json       PB- items: documented good practices
  - aplikasi.json           PR- items: apps and online services (public pages only)
  - webinar.json            WB- items: webinars and their summaries
  - instrumen.json          IN- items: assessment instruments (items only when published openly by a government body)
  - fitur-sistem.json       FS- items: candidate features of a school counselling module, each with the ids that support
                            it (`basis`); this is the synthesis to review, not a decision
  - SOURCE.txt              provenance of the pinned documents
  The research files were written in this session from sources read on the date in each file (`read_on`); they are
  curated notes, not machine extracts. The converter enforces the shared schema, unique ids, cross-references, the
  absence of personal data, and the quotes taken from pinned documents.

Pinned documents: the four small ones are kept in sources/; the 2025 BK modules (Kemendikdasmen, Google Drive links on
gtkdikmendiksus.kemendikdasmen.go.id/bk/) are 2-20 MB each, so only their URL and SHA-256 are kept and the converter
downloads them into CACHE_DIR when missing (refusing a file whose SHA-256 differs).

  python3 -I tools/converters/bimbingan-konseling.py sources/bimbingan-konseling data CACHE_DIR
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request

VERSION = "2026-11-30"
SET = "bimbingan-konseling"

DRIVE = "https://drive.usercontent.google.com/download?id={}&export=download&confirm=t"
BK_PAGE = "https://gtkdikmendiksus.kemendikdasmen.go.id/bk/"

DOCS = {
    "p111": {
        "title": "Peraturan Menteri Pendidikan dan Kebudayaan Nomor 111 Tahun 2014 tentang Bimbingan dan Konseling pada "
                 "Pendidikan Dasar dan Pendidikan Menengah",
        "date": "2014-10-08", "promulgated": "2014-10-14",
        "status": "berlaku (JDIH Kemendikdasmen and peraturan.go.id, 2026-11-30: no amendment or revocation recorded; "
                  "being reconceptualised, 2026)",
        "file": "Permendikbud_111_2014_Bimbingan_dan_Konseling.pdf",
        "url": "https://akhmadsudrajat.wordpress.com/wp-content/uploads/2014/11/permendikbud-no-111-tahun-2014-tentang-bimbingan-dan-konseling.pdf",
        "official": "https://peraturan.go.id/files/bn1544-2014.pdf (BN 2014/1544, body and Lampiran in one scan, 53 pages, "
                    "43505683 bytes, sha256 17eafa64f634e120583f332b5290273a3bde41b1da86c8d2645f3ceed7c3534c, found by the "
                    "R-23b browser run on 2026-11-30; body pp. 1-8, Lampiran pp. 9-52, p. 53 blank)",
        "differences_from_official": "Compared page by page on 2026-11-30 (R-23b): wording identical except Pasal 1 "
                                     "angka 5 (the BN text names SD/MI, SMP/MTs, SMA/MA, SMK/MAK; this SALINAN adds "
                                     "SDLB, SMPLB, SMALB, SMKLB), Pasal 13 ('pada jenjang pendidikan dasar dan "
                                     "menengah' in the BN) and list markers of Pasal 2; the BN prints many words run "
                                     "together that this SALINAN corrects. 23 of the 25 quotes from this document and "
                                     "its Lampiran are verbatim in the BN text; the other two differ only by spacing.",
        "sha256": "5cea636ffc62f6787e8eed9235377e5894d71413fab49eaf9876f645fe21a5f4", "bytes": 64594, "pages": 7,
        "kept": True, "copy": "SALINAN (Biro Hukum dan Organisasi Kemendikbud), mirror",
    },
    "p111l": {
        "title": "Lampiran Permendikbud 111/2014: Pedoman Bimbingan dan Konseling",
        "date": "2014-10-08", "status": "berlaku",
        "file": "Lampiran_Permendikbud_111_2014_Pedoman_BK.pdf",
        "url": "https://akhmadsudrajat.wordpress.com/wp-content/uploads/2014/11/lampiran-permendikbud-no-111-tahun-2014-tentang-bimbingan-dan-konseling.pdf",
        "sha256": "9bb055ac316a9d8097842e4568381dce29603bfbc4fbf94ce37bec136933dae9", "bytes": 467378, "pages": 38,
        "kept": True, "copy": "SALINAN, mirror",
        "differences_from_official": "The BN copy (see p111 'official', pp. 9-52) has the same text except: the list of "
                                     "functions in IV.B.1 starts at 'b.' (no 'a.'), item 1 of II Tujuan swaps its word "
                                     "order, item 3 prints 'supersivi', and small punctuation; Table 1 (22 activities) "
                                     "and the room drawings are identical (compared by eye, images only in the BN).",
    },
    "p11": {
        "title": "Peraturan Menteri Pendidikan Dasar dan Menengah Nomor 11 Tahun 2025 tentang Pemenuhan Beban Kerja Guru",
        "date": "2025-06-26", "promulgated": "2025-07-01", "status": "berlaku (tahun ajaran 2025/2026)",
        "file": "Permendikdasmen_11_2025_Pemenuhan_Beban_Kerja_Guru.pdf",
        "url": "https://bgtkaceh.kemendikdasmen.go.id/wp-content/uploads/2025/07/Permendikdasmen_No_11_Tahun_2025_tentang_Pemenuhan_Beban_Kerja_Guru.pdf",
        "sha256": "616ad0175ed4e0ed3e457cebd953b0fc978178353e6cbcd65fa7a96a2cc3ae2a", "bytes": 110124, "pages": 16,
        "kept": True, "copy": "SALINAN (Biro Hukum Kemendikdasmen), published by BGTK Aceh",
    },
    "kd17": {
        "title": "Keputusan Direktur Jenderal Guru, Tenaga Kependidikan, dan Pendidikan Guru Nomor 17/B/HK.03.01/2025 "
                 "tentang Petunjuk Teknis Pengembangan Kompetensi Guru dalam Memberikan Layanan Bimbingan dan/atau "
                 "Konseling pada Satuan Pendidikan Jenjang Pendidikan Dasar dan Pendidikan Menengah",
        "date": "2025-06-26", "status": "berlaku",
        "file": "Kepdirjen_GTKPG_17_B_HK.03.01_2025_Juknis_Bangkom_Layanan_BK.pdf",
        "url": DRIVE.format("1VYuh31cyL5EmdYrSv4Xu6P7NjQ0ETfgU"), "published_on": BK_PAGE + " (Kepdirjen BK)",
        "sha256": "9bc74d20dfce79016efde1c842e2ef9492aa6384b8794db539002e629b0e636f", "bytes": 840278, "pages": 43,
        "kept": True, "copy": "SALINAN (Sekretariat Ditjen GTKPG)",
    },
}
MODULES = [
    ("m1", "01 Modul Jurus 01 - Potensi.pdf", "1iXmVW67BbvuwpV4SV1XxaNIMO4c8p7Ea",
     "cf9a398d9fc064fc6967859205fd7f2ceff8525e605627ac10b670338846b36b", 5166753, 24, "Jurus ke-1: Kenali Potensi"),
    ("m2", "02 Modul Jurus 02.pdf", "1TsxA8Z12ob9BD7IzrHPCFltQDra4fi5Z",
     "767776c59e92415d08af1b91c62414512b81d0518fc5619ff6c14d3accdd16c0", 7896420, 31, "Jurus ke-2: Kelola Emosi"),
    ("m3", "03 Jurus 03 Tumbuhkan Resiliensi.pdf", "1BFrIo9c0SMA4vFaT0mRJaPkTDeewqrsb",
     "3976c4763881567a34f90763690271b9b62760996e7c7b4e131f5eddeeaad3b3", 3812700, 21, "Jurus ke-3: Tumbuhkan Resiliensi"),
    ("m4", "04 Modul Jurus 04.pdf", "1p5sYh0UVKojXDNaE93v_wWQgvhlCX9X5",
     "f5c61f1e08e9c815c9c27513069bc8ef9606c7f2ea40eba6cbe8476ffd1b48ee", 5126622, 20, "Jurus ke-4: Jaga Konsistensi"),
    ("m5", "05 Modul Jurus 05.pdf", "18d45sH_xGLHywVpIDKBaP6qPG74RQ40_",
     "e0fde9a3cd8d799678147f6aac0361982f71704b4a7b7eca0f06549720f462f7", 8232807, 40, "Jurus ke-5: Jalin Koneksi"),
    ("m6", "06 Jurus 06 Bangun Kolaborasi.pdf", "1IT1Ep-MPw3azUOWctSTuUaGNuMyMIptH",
     "a5df4697e56c8818d5bdcea2a7eec605a83b3f7b870fd5b74d01e54c63918422", 9013373, 26, "Jurus ke-6: Bangun Kolaborasi"),
    ("m7", "07 Modul Jurus 07.pdf", "1dUQOikQNX0n5dmoi4M0fUvZQGtXrdDul",
     "d01eec6ee3a638aef1e988b07e5bbd0d9d6e09ece5e3db40a3f56961bcdc1f59", 4478861, 17, "Jurus ke-7: Menata Situasi"),
    ("pu", "Panduan Umum Bimtek BK.pdf", "1cWjlQtF--oIMc-A060nZ5gSky6WJzuig",
     "2979e2edde106fa101ea58329fc0b0e150ba6b6531a432cf21ee225e63e1cd71", 19586093, 42, "Panduan Umum Bimtek BK"),
    ("lk", "Lembar Kerja 7 Jurus BK Hebat.pdf", "1GfLG8TYW1DUetRCwfbgdFunu-trNVZql",
     "a2c61fd356353682159df7eb23c80d2179075b98be913ff88675aa8a2b5c7a03", 1959786, 57, "Lembar Kerja 7 Jurus BK Hebat"),
    ("kk", "Kartu Peran dan Kasus.pdf", "1nBd9yjsB-VkM8Wr24iohnb8URgzOx-DO",
     "77aad900ab73df13c9dca4653da8b111a84e6726bf33c20384c4095b8249eddd", 10927006, 38, "Kartu Peran dan Kasus"),
]
for key, name, drive_id, sha, size, pages, title in MODULES:
    DOCS[key] = {"title": "7 Jurus BK Hebat, " + title + " (Kemendikdasmen, Ditjen GTKPG, Juni 2025)",
                 "date": "2025-06", "status": "materi resmi program pengembangan kompetensi",
                 "file": name, "url": DRIVE.format(drive_id), "published_on": BK_PAGE,
                 "sha256": sha, "bytes": size, "pages": pages, "kept": False}

FILES = {  # source file -> (allowed id prefixes, output file)
    "regulasi.json": (("RE-", "PG-"), "regulasi.json"),
    "penelitian.json": (("PN-",), "penelitian.json"),
    "praktik-baik.json": (("PB-",), "praktik-baik.json"),
    "aplikasi.json": (("PR-",), "aplikasi.json"),
    "webinar.json": (("WB-",), "webinar.json"),
    "instrumen.json": (("IN-",), "instrumen.json"),
    "fitur-sistem.json": (("FS-",), "fitur-sistem.json"),
}
LEVELS = {"SD", "MI", "SMP", "MTs", "SDLB", "SMPLB", "semua", "SMA", "MA", "SMK", "SLB", "PAUD"}
KINDS = {"official", "journal", "news", "vendor", "secondary"}
READS = {"full", "partial", "search-snippet"}
CONFIDENCE = {"high", "medium", "low"}
APP_CATEGORIES = {"aplikasi-bk-sekolah", "konseling-online", "kanal-aduan", "asesmen-minat-karier"}
REQUIRED = ("id", "title", "levels", "sources", "summary", "system_implications", "confidence")
REQUIRED_FS = ("id", "title", "levels", "summary", "basis", "sensitivity", "priority", "roles")
# Official hotlines and service numbers may appear; any other phone-like number is refused as possible personal data.
HOTLINES = {
    "08111129129",   # SAPA 129, KemenPPPA (WhatsApp)
    "081110027727",  # KPAI pengaduan (WhatsApp, since 13 May 2024; kpai.go.id)
    "081218040427",  # ULT Kemendikdasmen (WhatsApp; kemendikdasmen.go.id)
    "081278878812",  # Kemenkes CKG WhatsApp chatbot (Kepmenkes HK.01.07/MENKES/770/2025, p. 23)
}
PHONE = re.compile(r"(?<![\d.])(?:\+62|62|0)8\d[\d \-]{6,12}\d(?!\d)")
NIK = re.compile(r"(?<!\d)\d{16}(?!\d)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def norm(s):
    s = s.replace(" ", " ").replace("–", "-").replace("—", "-").replace("’", "'")
    s = s.replace("“", '"').replace("”", '"').replace("­", "")
    return re.sub(r"\s+", " ", s).strip()


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def locate(src, cache, key):
    d = DOCS[key]
    path = os.path.join(src if d["kept"] else cache, d["file"])
    if not os.path.exists(path):
        if d["kept"]:
            sys.exit(f"{path}: missing (kept in sources/)")
        os.makedirs(cache, exist_ok=True)
        print(f"downloading {d['file']} …", file=sys.stderr)
        req = urllib.request.Request(d["url"], headers={"User-Agent": "Mozilla/5.0 (fondasi converter)"})
        with urllib.request.urlopen(req, timeout=300) as r, open(path + ".part", "wb") as f:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
        os.replace(path + ".part", path)
    got = sha256(path)
    if got != d["sha256"]:
        sys.exit(f"{path}: SHA-256 {got} differs from the pinned {d['sha256']}")
    return path


def pages_of(path):
    out = subprocess.run(["pdftotext", path, "-"], capture_output=True, text=True, check=True).stdout
    return [norm(p) for p in out.split("\f")]


class Texts:
    def __init__(self, src, cache):
        self.src, self.cache, self.pages = src, cache, {}

    def find(self, key, quote):
        if key not in DOCS:
            sys.exit(f"unknown document key {key!r}")
        if key not in self.pages:
            self.pages[key] = pages_of(locate(self.src, self.cache, key))
        q = norm(quote)
        pages = self.pages[key]
        for i, p in enumerate(pages):
            if q in p:
                return i + 1
        # A quote may run over a page break (page number lines in between): try joined neighbours.
        for i in range(len(pages) - 1):
            joined = pages[i] + " " + re.sub(r"^-? ?\d+ ?-? ", "", pages[i + 1])
            if q in joined:
                return i + 1
        return None


def check_quotes(node, texts, doc=None, path="", errors=None):
    """Walk struktur-layanan: every dict with a `quote` (or *_quote) is looked up in its nearest `doc`."""
    if isinstance(node, dict):
        doc = node.get("doc", doc) if isinstance(node.get("doc"), str) else doc
        for k, v in list(node.items()):
            if (k == "quote" or k.endswith("_quote") or k == "capaian") and isinstance(v, str):
                if doc is None:
                    errors.append(f"{path}.{k}: quote without a doc")
                    continue
                page = texts.find(doc, v)
                if page is None:
                    errors.append(f"{path}.{k}: not found in {doc}: {v[:90]!r}")
                elif k == "quote":
                    node["page"] = page
                else:
                    node[k.replace("quote", "page") if k != "capaian" else "capaian_page"] = page
            else:
                check_quotes(v, texts, doc, f"{path}.{k}", errors)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            check_quotes(v, texts, doc, f"{path}[{i}]", errors)


def quotes_checked(node):
    if isinstance(node, dict):
        return sum(1 for k in node if k == "page" or k.endswith("_page")) + sum(quotes_checked(v) for v in node.values())
    if isinstance(node, list):
        return sum(quotes_checked(v) for v in node)
    return 0


def scan_personal(obj, where, errors):
    text = json.dumps(obj, ensure_ascii=False)
    for m in PHONE.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if digits.startswith("62"):
            digits = "0" + digits[2:]
        if digits not in HOTLINES:
            errors.append(f"{where}: phone-like number {m.group(0)!r} (personal data?)")
    for m in NIK.finditer(text):
        errors.append(f"{where}: 16-digit number {m.group(0)!r} (NIK?)")
    for m in EMAIL.finditer(text):
        if not m.group(0).lower().endswith(".go.id"):  # official channels of government bodies are allowed
            errors.append(f"{where}: e-mail address {m.group(0)!r}")


def check_item(item, prefixes, fname, errors):
    iid = item.get("id", "?")
    for f in (REQUIRED_FS if fname == "fitur-sistem.json" else REQUIRED):
        if f not in item or item[f] in (None, "", []):
            errors.append(f"{fname} {iid}: missing {f}")
    if not iid.startswith(prefixes):
        errors.append(f"{fname} {iid}: id prefix not in {prefixes}")
    bad = set(item.get("levels") or []) - LEVELS
    if bad:
        errors.append(f"{fname} {iid}: unknown levels {sorted(bad)}")
    if fname == "fitur-sistem.json":
        if item.get("sensitivity") not in {"R", "P", "S"} or item.get("priority") not in {"Inti", "Lanjutan", "Tambahan"}:
            errors.append(f"{fname} {iid}: sensitivity R/P/S and priority Inti/Lanjutan/Tambahan")
    elif item.get("confidence") not in CONFIDENCE:
        errors.append(f"{fname} {iid}: confidence {item.get('confidence')!r}")
    for s in item.get("sources") or []:
        if not s.get("url") or s.get("kind") not in KINDS or s.get("read") not in READS:
            errors.append(f"{fname} {iid}: source needs url, kind in {sorted(KINDS)}, read in {sorted(READS)}: {s}")
    y = item.get("year")
    if y is not None and not item.get("in_force_base") and not (isinstance(y, int) and 2024 <= y <= 2026):
        errors.append(f"{fname} {iid}: year {y!r} outside 2024-2026 without in_force_base")
    if fname == "aplikasi.json" and item.get("category") not in APP_CATEGORIES:
        errors.append(f"{fname} {iid}: category {item.get('category')!r}")
    if fname == "instrumen.json" and item.get("items") and not item.get("public"):
        errors.append(f"{fname} {iid}: items transcribed but `public` is not true")


def main(src, out_dir, cache):
    errors = []
    texts = Texts(src, cache)
    with open(os.path.join(src, "struktur-layanan.json"), encoding="utf-8") as f:
        struktur = json.load(f)
    check_quotes(struktur, texts, errors=errors)
    scan_personal(struktur, "struktur-layanan.json", errors)

    out = {"struktur-layanan.json": struktur}
    ids, counts = {}, {}
    for fname, (prefixes, out_name) in FILES.items():
        path = os.path.join(src, fname)
        if not os.path.exists(path):
            errors.append(f"{fname}: missing")
            continue
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        items = data.get("items") or []
        for item in items:
            check_item(item, prefixes, fname, errors)
            if item.get("id") in ids:
                errors.append(f"{fname} {item.get('id')}: duplicate id (also in {ids[item['id']]})")
            ids[item.get("id")] = fname
            for s in item.get("sources") or []:
                if s.get("doc"):  # a quote from a pinned document
                    for p in item.get("provisions") or []:
                        if p.get("quote") and p.get("doc", s["doc"]) == s["doc"]:
                            page = texts.find(s["doc"], p["quote"])
                            if page is None:
                                errors.append(f"{fname} {item['id']}: quote not in {s['doc']}: {p['quote'][:80]!r}")
                            else:
                                p["page"] = page
        scan_personal(items, fname, errors)
        items.sort(key=lambda it: (it.get("id", "").split("-")[0], it.get("id", "")))
        data["items"] = items
        out[out_name] = data
        counts[out_name] = len(items)
    # cross-references: `related` and `basis` ids must exist; "struktur:<key>" points into struktur-layanan.json
    for name, data in out.items():
        if name == "struktur-layanan.json":
            continue
        for item in data["items"]:
            for r in (item.get("related") or []) + (item.get("basis") or []):
                if r.startswith("struktur:"):
                    if r.split(":", 1)[1] not in struktur:
                        errors.append(f"{name} {item['id']}: {r!r} is not a key of struktur-layanan.json")
                elif r not in ids:
                    errors.append(f"{name} {item['id']}: referenced id {r!r} does not exist")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        sys.exit(f"{len(errors)} problem(s)")

    dest = os.path.join(out_dir, SET)
    os.makedirs(dest, exist_ok=True)
    documents = {k: {kk: vv for kk, vv in d.items() if kk != "file" or d["kept"]} for k, d in DOCS.items()}
    out["dokumen.json"] = {"version": VERSION, "documents": documents}
    for name, data in out.items():
        with open(os.path.join(dest, name), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
            f.write("\n")
    by_kind = {}
    for data in out.values():
        for item in data.get("items", []) if isinstance(data, dict) else []:
            k = item["id"].split("-")[0]
            by_kind[k] = by_kind.get(k, 0) + 1
    manifest = {
        "version": VERSION,
        "description": "Research map of guidance and counselling (bimbingan dan konseling, BK) for SD/MI and SMP/MTs, "
                       "2024-2026 (F-047, reviewed in F-048; docs/bimbingan-konseling.md, rules in docs/counselling.md). "
                       "struktur-layanan.json: the official structure of BK services (definitions, aim, functions, asas, "
                       "principles, components, fields, strategies, management and problem-solving steps, programme "
                       "systematics, time split per level, 22 activities with evidence and hour equivalents, who delivers BK "
                       "per level, rooms, the 2025 workload and guru wali rules, the 7 Jurus BK Hebat competences, tiered "
                       "support (MTSS) with referral flow), every quote checked against the pinned documents. Research notes: "
                       "regulasi.json (RE regulations and official guidelines, PG programmes and services), penelitian.json "
                       "(PN), praktik-baik.json (PB), aplikasi.json (PR, public pages only), webinar.json (WB), instrumen.json "
                       "(IN; items only when the owner publishes them openly), fitur-sistem.json (FS candidate features with "
                       "their basis). dokumen.json: the pinned documents.",
        "status": "reviewed (F-048): struktur-layanan.json and the SKKPD lists (instrumen.json IN-001, IN-002) are reference data apps follow; the research notes are the evidence behind the rules in docs/counselling.md, not rules themselves",
        "source": "Permendikbud 111/2014 and Lampiran, Permendikdasmen 11/2025, Kepdirjen GTKPG 17/B/HK.03.01/2025 and the "
                  "7 Jurus BK Hebat materials (pinned in dokumen.json; small ones kept in sources/bimbingan-konseling/); "
                  "the sources listed in every item (official documents, journals, reports, news, public pages of online "
                  "services), read 2026-11-29/30.",
        "licence": "Public government documents for the transcribed structure and government instrument items; research "
                   "notes summarise and cite third-party works (facts with references, short quotes); copyrighted "
                   "instruments are referenced only (THIRD_PARTY_NOTICES.md)",
        "procedure": "python3 -I tools/converters/bimbingan-konseling.py sources/bimbingan-konseling data CACHE_DIR "
                     "(downloads the module PDFs into CACHE_DIR, refuses a changed SHA-256, checks every quote of "
                     "struktur-layanan.json against the text layer and records its PDF page, enforces the schema of "
                     "the research notes, unique ids, existing basis/related ids and the absence of personal data), "
                     "then tools/data-check --write.",
        "counts": dict(sorted(by_kind.items()), **{"documents": len(DOCS), "quotes_checked": quotes_checked(struktur)}),
        "files": sorted(out),
        "related": "ADM-21 (Bimbingan konseling), ADM-40 (Budaya sekolah aman), ADM-41 (Pendampingan guru wali) in docs/school-admin.md and docs/counselling.md; ADM-15, ADM-16, ADM-11 for early detection; "
                   "school-data.md (counselling records are specific personal data); kalender from tahun-ajaran; "
                   "schools by NPSN from sekolah; Pokja contacts per regency from wilayah codes.",
    }
    with open(os.path.join(dest, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
        f.write("\n")
    for name, n in counts.items():
        print(f"{name}: {n} items")
    print(f"quotes checked in {len(texts.pages)} documents; wrote {dest}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
