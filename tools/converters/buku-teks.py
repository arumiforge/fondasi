#!/usr/bin/env python3
"""Build data/buku-teks (books listed on SIBI, buku.kemendikdasmen.go.id) from the portal's public JSON APIs.

The portal (a React app) reads two public, unauthenticated APIs; both are named in its own JavaScript bundle:

  * the reading catalogue (books with a PDF/audio/interactive file to read on SIBI):
      https://api.buku.cloudapp.web.id/api/catalogue/getTextBooks           (Buku Teks K-13)
      https://api.buku.cloudapp.web.id/api/catalogue/getPenggerakTextBooks  (Buku Teks Kurikulum Merdeka)
      https://api.buku.cloudapp.web.id/api/catalogue/getNonTextBooks        (Buku Nonteks)
      https://api.buku.cloudapp.web.id/api/catalogue/getDetails?id=<id>     (one book)
      https://api.buku.cloudapp.web.id/api/statistic/getSummary             (total_book shown on the home page)
  * the assessment results with retail price ceilings ("Hasil Penilaian", HET):
      https://api.buku.kemendikdasmen.go.id/<btucatalogue|btpcatalogue|bntpcatalogue>/book?page=1&limit=…
      https://api.buku.kemendikdasmen.go.id/<…>/detail/<id>                 (one book: pages, class, book kind)
    BTU = buku teks utama, BTP = buku teks pendamping, BNT = buku nonteks.

Two steps, so the crawl and the conversion are separate and repeatable:

  python3 -I tools/converters/buku-teks.py fetch RAW_DIR [--threads=3]
      Saves every list and every detail response unchanged under RAW_DIR (outside the repository). Polite:
      THREADS workers (default 3, F-029 for sites other than referensi.data), each waiting at least one second
      between its requests; resumable (responses already saved are skipped); a worker pauses a minute on
      429/502/503/504. Writes RAW_DIR/SHA256SUMS at the end. PDFs are never downloaded.

  python3 -I tools/converters/buku-teks.py build RAW_DIR DATA_DIR
      Parses the saved responses (untrusted input: JSON only, never executed), joins the two catalogues,
      normalises ISBNs, maps subjects to data/mapel keys where the label matches exactly, and writes
      DATA_DIR/buku-teks/<file>.json.gz plus manifest.json. DATA_DIR is the repository's data/ folder
      (data/mapel/mapel.json is read from it).
"""
import collections
import datetime
import gzip
import hashlib
import json
import os
import re
import sys
import threading
import time
import urllib.parse
import urllib.request

SIBI = "https://api.buku.cloudapp.web.id"
HET = "https://api.buku.kemendikdasmen.go.id"
PORTAL = "https://buku.kemendikdasmen.go.id"
UA = "fondasi-data-converter (public reference data; about 1 request/s per worker)"
SIBI_LISTS = {
    "getTextBooks": "k13",
    "getPenggerakTextBooks": "kurmer",
    "getNonTextBooks": "nonteks",
}
HET_LISTS = {"btucatalogue": "btu", "btpcatalogue": "btp", "bntpcatalogue": "bnt"}


# ---------------------------------------------------------------------------------------------------- fetch
def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                body = r.read()
            json.loads(body)  # a valid JSON answer only; an HTML error page is retried, never saved
            return body
        except Exception as e:  # network hiccups: back off and retry; a busy or rate-limiting site gets a long pause
            if attempt == 5:
                raise
            busy = getattr(e, "code", None) in (429, 502, 503, 504)
            time.sleep((60 if busy else 5) * (attempt + 1))
            print(f"  retry {url}: {e}", file=sys.stderr, flush=True)


def save(path, body):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".part"
    with open(tmp, "wb") as f:
        f.write(body)
    os.replace(tmp, path)


def fetch(raw, threads):
    jobs = []
    # lists first (one request each; the portal itself asks for limit=2000 / all rows)
    save(os.path.join(raw, "sibi", "summary.json"), get(f"{SIBI}/api/statistic/getSummary"))
    for name in SIBI_LISTS:
        p = os.path.join(raw, "sibi", "list", name + ".json")
        if not os.path.exists(p):
            save(p, get(f"{SIBI}/api/catalogue/{name}?limit=5000&offset=0"))
            time.sleep(1)
        d = json.load(open(p))
        if int(d["totalSize"]) != len(d["results"]):
            sys.exit(f"{name}: totalSize {d['totalSize']} but {len(d['results'])} rows")
        for b in d["results"]:
            jobs.append((f"{SIBI}/api/catalogue/getDetails?id={urllib.parse.quote(b['id'])}",
                         os.path.join(raw, "sibi", "detail", f"{int(b['id']):05d}.json")))
    for name in HET_LISTS:
        p = os.path.join(raw, "het", name, "list.json")
        if not os.path.exists(p):
            save(p, get(f"{HET}/{name}/book?page=1&limit=20000"))
            time.sleep(1)
        d = json.load(open(p))
        if d["pagination"]["has_next"]:
            sys.exit(f"{name}: list is not complete in one page")
        for i in sorted({b["id"] for b in d["data"]}):
            if not re.fullmatch(r"[0-9a-f-]{36}", i):
                sys.exit(f"{name}: unexpected id {i!r}")
            jobs.append((f"{HET}/{name}/detail/{i}", os.path.join(raw, "het", name, "detail", i + ".json")))
    todo = [j for j in jobs if not os.path.exists(j[1])]
    print(f"{len(jobs)} detail pages, {len(todo)} to fetch with {threads} workers", flush=True)
    lock = threading.Lock()
    done = [0]

    def worker():
        while True:
            with lock:
                if not todo:
                    return
                url, path = todo.pop()
            t0 = time.time()
            try:
                save(path, get(url))
            except Exception as e:
                print(f"  FAILED {url}: {e}", file=sys.stderr, flush=True)
            with lock:
                done[0] += 1
                if done[0] % 250 == 0:
                    print(f"  {done[0]} fetched, {len(todo)} left", flush=True)
            time.sleep(max(0.0, 1.0 - (time.time() - t0)))

    ts = [threading.Thread(target=worker) for _ in range(threads)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    missing = [j for j in jobs if not os.path.exists(j[1])]
    if not missing:
        with open(os.path.join(raw, "FETCHED"), "w") as f:
            f.write(datetime.date.today().isoformat() + "\n")
    print(f"done; {len(missing)} missing", flush=True)
    write_raw_sums(raw)


def write_raw_sums(raw):
    lines = []
    for root, _, files in os.walk(raw):
        for f in files:
            if f == "SHA256SUMS" or f.endswith(".part"):
                continue
            p = os.path.join(root, f)
            lines.append(f"{hashlib.sha256(open(p, 'rb').read()).hexdigest()}  {os.path.relpath(p, raw)}")
    lines.sort(key=lambda s: s[66:])
    with open(os.path.join(raw, "SHA256SUMS"), "w") as f:
        f.write("\n".join(lines) + "\n")


# ---------------------------------------------------------------------------------------------------- build
EMPTY = {"", "-", "--", "#N/A", "N/A", "null", "None", "0000"}


def clean(v):
    """A printed value with its whitespace tidied; spreadsheet placeholders ('#N/A', '-', '') become None."""
    if v is None:
        return None
    if not isinstance(v, str):
        v = str(v)
    v = re.sub(r"[ \t ]*\r?\n[ \t ]*", " ", v)
    v = re.sub(r"[ \t ]{2,}", " ", v).strip()
    return None if v in EMPTY else v


def isbn13_check(d12):
    s = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(d12))
    return str((10 - s % 10) % 10)


def isbn10_valid(d):
    if not re.fullmatch(r"\d{9}[\dX]", d):
        return False
    s = sum((10 - i) * (10 if c == "X" else int(c)) for i, c in enumerate(d))
    return s % 11 == 0


ISBN_RUN = re.compile(r"[0-9Xx](?:[0-9Xx \-\u2013.]*[0-9Xx])?")


def parse_isbn(printed):
    """→ (normalised 13-digit ISBNs, valid flag or None, note). Runs of digits (with '-', '.', spaces) holding fewer
    than 9 digits are volume numbers and the like ('(jil.1)') and are skipped. Never guesses a missing digit."""
    if printed is None:
        return [], None, None
    out, notes = [], []
    for run in ISBN_RUN.findall(printed):
        d = re.sub(r"[^0-9X]", "", run.upper())
        if len(re.sub(r"X", "", d)) < 9:
            continue
        chunks = [d]
        if len(d) == 26 and d[:3] in ("978", "979") and d[13:16] in ("978", "979"):
            chunks = [d[:13], d[13:]]  # two ISBNs separated by a space only
        for c in chunks:
            if len(c) == 13 and c.isdigit():
                if c[:3] not in ("978", "979"):
                    notes.append("prefix_not_978_979")
                    continue
                out.append(c)
                if isbn13_check(c[:12]) != c[12]:
                    notes.append("check_digit")
            elif len(c) == 10:
                c13 = "978" + c[:9]
                out.append(c13 + isbn13_check(c13))
                if not isbn10_valid(c):
                    notes.append("check_digit_isbn10")
            else:
                notes.append(f"{len(c)}_digits")
    seen = []
    for c in out:
        if c not in seen:
            seen.append(c)
    if not seen and not notes:
        notes.append("no_isbn_found")
    note = ", ".join(sorted(set(notes))) or None
    return seen, (note is None), note


ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10, "XI": 11,
         "XII": 12, "XIII": 13}


def parse_class(printed):
    """Printed class → list of grade numbers (1–13), [] when the value is no grade (PAUD, empty, 0, -1)."""
    if printed is None:
        return []
    grades = []
    for tok in re.split(r"[,;/&]|\s+dan\s+|\s+-\s+|\s+", printed.strip().upper()):
        tok = re.sub(r"^KELAS", "", tok).strip(" .")
        if tok.isdigit() and 1 <= int(tok) <= 13:
            grades.append(int(tok))
        elif tok in ROMAN:
            grades.append(ROMAN[tok])
    return sorted(set(grades))


# Levels as printed → the six Fondasi level groups. Madrasah forms count with their school level (MI → SD …);
# special education (SDLB, SMPLB, SMALB, 'SMA/KLB' as printed, Diksus) → SLB; 'Semua Jenjang' → all six.
LEVEL_TOKENS = {
    "PAUD": ["PAUD"], "TK": ["PAUD"], "SD": ["SD"], "MI": ["SD"], "SMP": ["SMP"], "MTS": ["SMP"], "SMA": ["SMA"],
    "MA": ["SMA"], "SMK": ["SMK"], "MAK": ["SMK"], "SDLB": ["SLB"], "SMPLB": ["SLB"], "SMALB": ["SLB"],
    "SLB": ["SLB"], "DIKSUS": ["SLB"], "SEMUA JENJANG": ["PAUD", "SD", "SMP", "SMA", "SMK", "SLB"],
}
LEVEL_ORDER = ["PAUD", "SD", "SMP", "SMA", "SMK", "SLB"]
READING_LEVEL = re.compile(r"^(A|B1|B2|B3|C|D|D1|E)$")


def parse_level(printed, unknown):
    if printed is None:
        return []
    s = printed.upper().replace("SMA/KLB", "SMALB")
    out = set()
    for tok in re.split(r"[,/;]|\s+DAN\s+", s):
        tok = tok.strip()
        if not tok:
            continue
        if tok in LEVEL_TOKENS:
            out.update(LEVEL_TOKENS[tok])
        else:
            unknown[printed] += 1
    return [lv for lv in LEVEL_ORDER if lv in out]


def norm_label(s):
    return re.sub(r"[\s_]+", " ", s).strip().casefold()


# The portal's subject slugs for religion (SIBI Kurikulum Merdeka) name one variant of Pendidikan Agama.
RELIGION_SLUGS = {"agama_islam", "agama_kristen", "agama_katolik", "agama_hindu", "agama_buddha", "agama_khonghucu"}
# K-13 entries of Hasil Penilaian print '<subject> <level> <two-digit class>', e.g. 'IPA SMP/MTs 07'.
SUBJECT_SUFFIX = re.compile(r"(.+?)\s+(?:SD/MI|SMP/MTs|SMA/MA|SMK/MAK|SMA/SMK|SMA/MA/SMK/MAK|SD|SMP|SMA|SMK)\s+\d{2}")


# Publisher names of the ministry and its units as the portal prints them (books the central government provides are
# buku teks utama; PP 75/2019, Permendikbudristek 25/2022).
MINISTRY = re.compile(r"kementerian pendidikan|kemendik|pusat kurikulum|pusat perbukuan|pusbuk|balitbang|balibang|"
                      r"badan standar|direktorat sekolah|badan pengembangan", re.I)


def text_kind(tab, publisher, sk):
    """→ (jenis, jenis_dasar) for a text book of Hasil Penilaian."""
    if tab == "btu":
        return "teks_utama", "tab_btu"
    if publisher and MINISTRY.search(publisher):
        return "teks_utama", "penerbit_kementerian"
    if sk and re.search(r"/H/P/|^\d{3}(\.[A-Z])? Tahun \d{4}$", sk):
        return "teks_pendamping", "penerbit_swasta_sk_kementerian"
    return "teks", None


def mapel_index(data_dir):
    m = json.load(open(os.path.join(data_dir, "mapel", "mapel.json")))
    idx = {}
    for s in m["subjects"]:
        for lab in [s["label"], s["key"]] + s.get("variants", []):
            idx[norm_label(lab)] = s["key"]
    return idx


def to_int(v):
    v = clean(v)
    return int(v) if v is not None and re.fullmatch(r"\d{1,5}", v) and int(v) > 0 else None


def het_prices(rows):
    out = {}
    for p in rows or []:
        z, price = clean(p.get("zone")), clean(p.get("price"))
        if z and price and re.fullmatch(r"\d+", str(price)):
            out[z.lower()] = int(price)
    return dict(sorted(out.items())) or None


def load(path):
    with open(path, "rb") as f:
        return json.loads(f.read())


def date_of(*vals):
    ds = [v[:10] for v in vals if isinstance(v, str) and re.match(r"\d{4}-\d{2}-\d{2}", v)]
    return max(ds) if ds else None


def convert(raw, data_dir):
    out_dir = os.path.join(data_dir, "buku-teks")
    os.makedirs(out_dir, exist_ok=True)
    mapel = mapel_index(data_dir)
    unknown_levels = collections.Counter()
    report = collections.Counter()
    records = {"sibi": [], "btu": [], "btp": [], "bnt": []}

    def subject(label):
        """data/mapel key when the printed subject equals a mapel label, variant or key (case, spaces and
        underscores ignored), after removing a K-13 '<level> <class>' suffix; religion slugs → pendidikan_agama."""
        if label is None:
            return None
        if label in RELIGION_SLUGS:
            return "pendidikan_agama"
        m = SUBJECT_SUFFIX.fullmatch(label)
        return mapel.get(norm_label(m.group(1) if m else label))

    # --- Hasil Penilaian (BTU, BTP, BNT): list rows + detail responses
    het_lists = {name: load(os.path.join(raw, "het", name, "list.json")) for name in HET_LISTS}
    btu_ids = {r["id"] for r in het_lists["btucatalogue"]["data"]}
    pid_index = {"teks": {}, "nonteks": {}}
    linked_kind = {}
    by_pid_rec = {}
    link_diff = []
    empty_detail = []
    norm_title = lambda s: re.sub(r"[^0-9a-z]", "", (s or "").lower())  # noqa: E731
    for name, key in HET_LISTS.items():
        rows = {}
        for r in het_lists[name]["data"]:
            if r["id"] in rows and rows[r["id"]] != r:
                sys.exit(f"{name}: two different rows share id {r['id']}")
            rows[r["id"]] = r
        report[f"{key}_rows_printed"] = len(het_lists[name]["data"])
        for i in sorted(rows):
            if key == "btp" and i in btu_ids:
                continue  # the BTP list repeats every BTU book; it is kept once, under btu
            r = rows[i]
            dp = os.path.join(raw, "het", name, "detail", i + ".json")
            d = load(dp)["data"] if os.path.exists(dp) else None
            if d is None:
                report["missing_detail"] += 1
            elif not isinstance(d, dict) or not d:
                empty_detail.append(f"{key}:{i}")  # the detail answer holds no book
            if not isinstance(d, dict):
                d = {}
            isbn_p = clean(r.get("isbn"))
            isbns, valid, note = parse_isbn(isbn_p)
            level_p = clean((d.get("school_level") or {}).get("name")) or clean(r.get("level"))
            class_p = clean((d.get("school_class") or {}).get("name"))
            subj_p = clean((d.get("subjects") or {}).get("name")) or clean(r.get("subject"))
            cat = clean((d.get("category") or {}).get("name"))
            reading = clean(r.get("book_level"))
            publisher = clean((d.get("publisher") or {}).get("name")) or clean(r.get("publisher"))
            kind = ("nonteks", "tab_bnt") if key == "bnt" else text_kind(key, publisher, clean(r.get("sk_number")))
            rec = {
                "id": f"{key}:{i}",
                "sumber": "hasil_penilaian",
                "katalog": key,
                "jenis": kind[0],
                "jenis_dasar": kind[1],
                "peruntukan": {"Buku Siswa": "siswa", "Buku Guru": "guru"}.get(cat) if cat else None,
                "kategori": cat,
                "klasifikasi": clean((d.get("classification") or {}).get("name")),
                "judul": clean(r.get("title")),
                "isbn": isbn_p,
                "isbn13": isbns,
                "isbn_valid": valid,
                "isbn_catatan": note,
                "nuib": clean(d.get("nuib") or r.get("nuib")),
                "penulis": clean(r.get("author")),
                "penerbit": publisher,
                "tahun_terbit": clean(r.get("publication_year")),
                "edisi": clean(r.get("edition")),
                "jenjang": level_p,
                "jenjang_kode": parse_level(level_p, unknown_levels),
                "jenjang_pembaca": reading,
                "kelas": class_p,
                "kelas_angka": parse_class(class_p),
                "semester": clean(r.get("semester")),
                "mapel": subj_p,
                "mapel_kode": subject(subj_p),
                "halaman": to_int(d.get("page_content")),
                "ukuran": clean(d.get("size")),
                "keterangan": clean(r.get("descriptions")),
                "sk_penetapan": clean(r.get("sk_number")),
                "het": het_prices(r.get("book_prices") or d.get("book_prices")),
                "harga": to_int(r.get("price")) if key == "bnt" else None,
                "sampul": clean(r.get("cover_image")),
                "halaman_portal": f"{PORTAL}/hasil-penilaian/{i}?type={name}",
                "pid": clean(r.get("pid")),
                "dibuat": date_of(r.get("created_at")),
                "diperbarui": date_of(r.get("updated_at")),
            }
            if key == "bnt" and rec["harga"] is None and rec["het"] is None:
                report["bnt_without_price"] += 1
            records[key].append(rec)
            pid_index["nonteks" if key == "bnt" else "teks"][rec["pid"]] = rec["id"]
            linked_kind[rec["id"]] = rec["jenis"]
            by_pid_rec[rec["id"]] = rec

    # --- SIBI reading catalogue (K-13, Kurikulum Merdeka, Nonteks)
    summary = load(os.path.join(raw, "sibi", "summary.json"))
    for name, key in SIBI_LISTS.items():
        lst = load(os.path.join(raw, "sibi", "list", name + ".json"))
        report[f"sibi_{key}_totalSize"] = int(lst["totalSize"])
        for r in sorted(lst["results"], key=lambda x: int(x["id"])):
            dp = os.path.join(raw, "sibi", "detail", f"{int(r['id']):05d}.json")
            d = load(dp)["results"] if os.path.exists(dp) else None
            if d is None:
                report["missing_detail"] += 1
            elif not isinstance(d, dict) or not d:
                empty_detail.append(f"sibi:{int(r['id'])}")
            if not isinstance(d, dict):
                d = {}
            isbn_p = clean(r.get("isbn"))
            isbns, valid, note = parse_isbn(isbn_p)
            lv = clean(r.get("level"))
            reading = None
            if key == "nonteks" and lv and READING_LEVEL.match(lv):
                reading, lv = lv, None
            bt = clean(r.get("book_type"))
            class_p = clean(r.get("class"))
            subj_p = clean(r.get("subject"))
            het_id = clean(r.get("het_id"))
            link = pid_index["nonteks" if key == "nonteks" else "teks"].get(het_id) if het_id else None
            if het_id and not link:
                report["sibi_het_id_unmatched"] += 1
            if key == "nonteks":
                kind = ("nonteks", "katalog_nonteks")
            elif link:
                kind = (linked_kind[link], "hasil_penilaian")
            elif clean(r.get("publisher")) and MINISTRY.search(clean(r.get("publisher"))):
                kind = ("teks_utama", "penerbit_kementerian")
            else:
                kind = ("teks", None)
            tags = d.get("tags")
            rec = {
                "id": f"sibi:{int(r['id'])}",
                "sumber": "sibi",
                "katalog": key,
                "jenis": kind[0],
                "jenis_dasar": kind[1],
                "peruntukan": {"buku_siswa": "siswa", "buku_guru": "guru"}.get(bt),
                "kategori": bt,
                "judul": clean(r.get("title")),
                "isbn": isbn_p,
                "isbn13": isbns,
                "isbn_valid": valid,
                "isbn_catatan": note,
                "penulis": clean(r.get("writer")),
                "penyunting": clean(r.get("editor")),
                "ilustrator": clean(r.get("ilustrator")),
                "penelaah": clean(r.get("reviewer")),
                "penerjemah": clean(r.get("translator")),
                "penyadur": clean(r.get("adapter")),
                "penata_letak": clean(r.get("designer")),
                "desainer_sampul": clean(r.get("cover_designer")),
                "penerbit": clean(r.get("publisher")),
                "tahun_terbit": clean(r.get("published_year")),
                "edisi": clean(r.get("edition")),
                "kurikulum": clean(r.get("curriculum")),
                "kurikulum_portal": {"k13": "Kurikulum 2013", "kurmer": "Kurikulum Merdeka"}.get(key),
                "jenjang": lv,
                "jenjang_kode": parse_level(lv, unknown_levels),
                "jenjang_pembaca": reading,
                "kelas": class_p,
                "kelas_angka": parse_class(class_p),
                "mapel": subj_p,
                "mapel_kode": subject(subj_p) if key != "nonteks" else None,
                "bahasa": clean(r.get("language")),
                "keterangan": clean(r.get("description")),
                "media": clean(r.get("type")),
                "tag": [t for t in (clean(x) for x in tags.split(",")) if t] if isinstance(tags, str) else [],
                "het": het_prices(r.get("het")),
                "pdf": clean(r.get("attachment")) if clean(r.get("type")) == "pdf" else None,
                "berkas": clean(r.get("attachment")) if clean(r.get("type")) != "pdf" else None,
                "sampul": clean(r.get("image")),
                "slug": clean(r.get("slug")),
                "halaman_portal": f"{PORTAL}/katalog/{urllib.parse.quote(r['slug'])}" if clean(r.get("slug")) else None,
                "hasil_penilaian": link,
                "dibuat": date_of(r.get("created_at")),
                "diperbarui": date_of(r.get("updated_at")),
            }
            records["sibi"].append(rec)
            if link:
                other = by_pid_rec[link]
                same_title = norm_title(other["judul"]) in (norm_title(rec["judul"]), norm_title(clean(r.get("het_title"))))
                if not same_title and not set(rec["isbn13"]) & set(other["isbn13"]):
                    link_diff.append(rec["id"])

    # --- duplicates: the same ISBN on several entries (all kept, flagged)
    by_isbn = collections.defaultdict(list)
    for recs in records.values():
        for rec in recs:
            for d in rec["isbn13"]:
                by_isbn[d].append(rec["id"])
    for recs in records.values():
        for rec in recs:
            others = sorted({o for d in rec["isbn13"] for o in by_isbn[d] if o != rec["id"]})
            rec["isbn_sama"] = others

    # --- write
    files = {}
    for key, recs in records.items():
        recs.sort(key=lambda x: x["id"])
        fn = f"{key}.json.gz"
        body = json.dumps(recs, ensure_ascii=False, indent=None, separators=(",", ":")).encode()
        with open(os.path.join(out_dir, fn), "wb") as f:
            with gzip.GzipFile(fileobj=f, mode="wb", mtime=0, filename="") as g:
                g.write(body)
        files[fn] = len(recs)

    allrecs = [r for recs in records.values() for r in recs]
    newest = max(d for r in allrecs for d in (r["dibuat"], r["diperbarui"]) if d)
    counts = {
        "books": len(allrecs),
        "per_file": files,
        "per_katalog_jenis": dict(sorted(collections.Counter(f"{r['katalog']}/{r['jenis']}" for r in allrecs).items())),
        "per_peruntukan": dict(sorted(collections.Counter(f"{r['katalog']}/{r['peruntukan']}" for r in allrecs).items())),
        "per_jenjang_kode": {lv: sum(1 for r in allrecs if lv in r["jenjang_kode"]) for lv in LEVEL_ORDER},
        "without_jenjang_kode": sum(1 for r in allrecs if not r["jenjang_kode"]),
        "with_isbn": sum(1 for r in allrecs if r["isbn13"]),
        "isbn_invalid": sum(1 for r in allrecs if r["isbn_valid"] is False),
        "distinct_isbn13": len(by_isbn),
        "isbn13_on_several_entries": sum(1 for v in by_isbn.values() if len(v) > 1),
        "with_mapel_kode": sum(1 for r in allrecs if r["mapel_kode"]),
        "with_halaman": sum(1 for r in allrecs if r.get("halaman")),
        "with_jenjang_pembaca": sum(1 for r in allrecs if r.get("jenjang_pembaca")),
        "sibi_linked_to_hasil_penilaian": sum(1 for r in records["sibi"] if r["hasil_penilaian"]),
        "sibi_with_pdf": sum(1 for r in records["sibi"] if r["pdf"]),
        "portal_totals": {
            "getSummary.total_book": int(summary["total_book"]),
            "sibi_totalSize": {k: report[f"sibi_{k}_totalSize"] for k in SIBI_LISTS.values()},
            "hasil_penilaian_pagination_total_items": {
                HET_LISTS[n]: het_lists[n]["pagination"]["total_items"] for n in HET_LISTS},
            "hasil_penilaian_rows_printed": {k: report[f"{k}_rows_printed"] for k in HET_LISTS.values()},
        },
        "missing_detail": report["missing_detail"],
        "sibi_het_id_unmatched": report["sibi_het_id_unmatched"],
    }
    if unknown_levels:
        counts["unmapped_level_labels"] = dict(sorted(unknown_levels.items()))

    # --- errata: what the source prints wrongly or oddly; nothing is corrected silently (F-031)
    link_diff.sort()
    smaklb = sum(1 for r in allrecs if r["jenjang"] and "SMA/KLB" in r["jenjang"])
    antro = sum(1 for r in records["sibi"] if r["katalog"] == "nonteks" and (r["mapel"] or "").casefold() == "antropologi")
    invalid = sorted(r["id"] for r in allrecs if r["isbn_valid"] is False)
    errata = [
        {"where": "btucatalogue/book pagination", "printed": {"total_items": het_lists["btucatalogue"]["pagination"]["total_items"]},
         "stored": {"entries": len(records["btu"])}, "status": "resolved",
         "reason": "total_items equals the btpcatalogue total; the rows the list returns were counted."},
        {"where": "btpcatalogue/book rows", "printed": {"rows": report["btp_rows_printed"]},
         "stored": {"distinct_ids": len({r["id"] for r in het_lists["btpcatalogue"]["data"]})}, "status": "resolved",
         "reason": "Some rows are returned twice, identical; each id is kept once."},
        {"where": "jenjang 'SDLB, SMPLB, SMA/KLB'", "count": smaklb, "status": "resolved",
         "reason": "'SMA/KLB' read as SMALB for jenjang_kode (SLB); jenjang keeps the printed text."},
        {"where": "SIBI nonteks mapel", "count": antro, "status": "unresolved",
         "reason": "Story and reference books carry the subject 'antropologi', apparently the form's default; kept as printed, not mapped to data/mapel."},
        {"where": "ISBN check digit", "count": len(invalid), "ids": invalid, "status": "unresolved",
         "reason": "The printed ISBN fails its check digit or is not 10/13 digits; kept as printed with isbn_valid false."},
        {"where": "detail answer", "count": len(empty_detail), "ids": sorted(empty_detail), "status": "unresolved",
         "reason": "The list shows the entry but its detail answer is empty; kept with the list's fields only (no class, kind or page count)."},
        {"where": "SIBI entry vs linked Hasil Penilaian entry", "count": len(link_diff), "ids": link_diff,
         "status": "unresolved",
         "reason": "The portal links the entries (het_id) but title and ISBN differ (e.g. a translation or a print vs digital ISBN); the link is kept as published."},
    ]
    counts["na_values_in_lists"] = sum(
        1 for n in HET_LISTS for row in het_lists[n]["data"] for v in row.values() if isinstance(v, str) and v.strip() == "#N/A")
    return newest, counts, records, errata


FIELDS = {
    "id": "'<katalog>:<portal id>': sibi:<number> (reading catalogue) or btu|btp|bnt:<uuid> (Hasil Penilaian)",
    "sumber": "sibi (books to read on SIBI) | hasil_penilaian (assessed books with their SK and HET)",
    "katalog": "k13 | kurmer | nonteks (the portal's 'Buku Teks K-13', 'Buku Teks Kurikulum Merdeka', 'Buku Nonteks') | btu | btp | bnt (the portal's BTU, BTP, BNT tabs of Hasil Penilaian)",
    "jenis": "teks_utama | teks_pendamping | nonteks | teks (a text book whose kind the portal does not settle)",
    "jenis_dasar": "why jenis was chosen: tab_btu (listed in the BTU tab), penerbit_kementerian (published by the ministry or one of its units), penerbit_swasta_sk_kementerian (another publisher, assessed by a Pusat Perbukuan decree), hasil_penilaian (SIBI: from the linked entry), tab_bnt / katalog_nonteks; null for teks",
    "peruntukan": "siswa | guru | null (Buku Siswa / Buku Guru as published; null when the portal shows another or no kind)",
    "kategori": "book kind as published (buku_siswa, buku_guru, 'Buku PDF', 'Buku Siswa', 'Buku Guru' …)",
    "klasifikasi": "BNT only: PENGAYAAN | REFERENSI | PANDIK (panduan pendidik) as published",
    "judul": "title as published",
    "isbn": "ISBN as printed (null when empty, '-' or '#N/A')",
    "isbn13": "list of normalised 13-digit ISBNs found in isbn (ISBN-10 converted; several when several are printed)",
    "isbn_valid": "true when every ISBN printed in isbn is a well-formed ISBN-13 (978/979) or ISBN-10 with a correct check digit; false otherwise; null without isbn",
    "isbn_catatan": "why isbn_valid is false: check_digit, check_digit_isbn10, prefix_not_978_979 (13 digits not starting 978/979; left out of isbn13), <n>_digits (not 10 or 13 digits; left out), no_isbn_found",
    "isbn_sama": "ids of other entries with one of the same isbn13 (all entries are kept)",
    "nuib": "Hasil Penilaian: the portal's NUIB code as published",
    "penulis": "authors as published (public credits; no contact details exist in the source)",
    "penyunting, ilustrator, penelaah, penerjemah, penyadur, penata_letak, desainer_sampul": "SIBI only: editor, illustrator, reviewer, translator, adapter, designer, cover designer as published",
    "penerbit": "publisher as published",
    "tahun_terbit": "publication year as published (often empty)",
    "edisi": "edition as published (K-13 books print a year here)",
    "kurikulum": "SIBI only: curriculum as published ('2013', '2021'…'2024' = year of the Kurikulum Merdeka edition, 'Kurikulum 2021')",
    "kurikulum_portal": "SIBI text books: the portal's own grouping, Kurikulum 2013 | Kurikulum Merdeka",
    "jenjang": "level as published (SD, SD/MI, SMP/MTs, 'SMA/MA, SMK/MAK', 'Semua Jenjang', Diksus …)",
    "jenjang_kode": "levels derived from jenjang: PAUD, SD, SMP, SMA, SMK, SLB (MI→SD, MTs→SMP, MA→SMA, MAK→SMK, SDLB/SMPLB/SMALB/Diksus→SLB, 'Semua Jenjang'→all six)",
    "jenjang_pembaca": "nonteks reading level (penjenjangan) as published: SIBI 'A'…'E', Hasil Penilaian 'C (Pembaca Semenjana)' …",
    "kelas": "class as published (6, VII, …)",
    "kelas_angka": "grades derived from kelas (1–13)",
    "semester": "Hasil Penilaian text books: semester as published ('1', '2', '1 DAN 2', '1 Fase')",
    "mapel": "subject as published (SIBI prints slugs such as bahasa_indonesia; SIBI nonteks books mostly carry 'antropologi', see errata)",
    "mapel_kode": "data/mapel subject key when mapel equals a mapel label, variant or key (case, spaces and underscores ignored; a K-13 '<level> <class>' suffix such as ' SMP/MTs 07' removed first; the SIBI slugs agama_<religion> → pendidikan_agama), else null",
    "halaman": "Hasil Penilaian text books: number of content pages (page_content) as published",
    "ukuran": "Hasil Penilaian text books: page size as published (e.g. '175 x 250')",
    "keterangan": "description as published (Hasil Penilaian: e.g. 'Untuk SMP/MTs Kelas VII Semester 2' or the physical specification of a BNT book; SIBI: description), null when empty",
    "bahasa": "SIBI: language as published",
    "media": "SIBI: pdf | audio | interactive",
    "tag": "SIBI: the portal's tags as a list (STEM, Transisi, Buku Pusbuk, Buku Kurasi, Buku Model …), [] when none",
    "sk_penetapan": "Hasil Penilaian: number of the decree that assessed the book, as published",
    "het": "highest retail price per zone (1, 2, 3, 4, 5a, 5b) in rupiah as published, null when none",
    "harga": "BNT: single price in rupiah as published",
    "pdf": "SIBI: link to the PDF (not downloaded)",
    "berkas": "SIBI: link to the audio or interactive file",
    "sampul": "link to the cover image",
    "slug": "SIBI page slug",
    "halaman_portal": "the book's page on buku.kemendikdasmen.go.id",
    "hasil_penilaian": "SIBI: id of the Hasil Penilaian entry the portal links (het_id), null when none",
    "pid": "Hasil Penilaian: the portal's numeric id",
    "dibuat, diperbarui": "created_at / updated_at dates of the entry as the API returns them",
}


def build(raw, data_dir):
    newest, counts, records, errata = convert(raw, data_dir)
    out_dir = os.path.join(data_dir, "buku-teks")
    fetched = open(os.path.join(raw, "FETCHED")).read().strip()
    raw_sums = open(os.path.join(raw, "SHA256SUMS"), "rb").read()
    manifest = {
        "version": newest,
        "description": "Books listed on SIBI, the Kemendikdasmen book portal (buku.kemendikdasmen.go.id): the reading catalogue (Buku Teks K-13, Buku Teks Kurikulum Merdeka, Buku Nonteks, with PDF links) and the Hasil Penilaian catalogue (buku teks utama, buku teks pendamping, buku nonteks with decree number and HET), with printed and normalised ISBNs, for filling a library record from a scanned ISBN.",
        "status": "ready",
        "source": f"{PORTAL} — public JSON APIs read by the portal's own pages: {SIBI}/api/catalogue/(getTextBooks|getPenggerakTextBooks|getNonTextBooks|getDetails) and {HET}/(btucatalogue|btpcatalogue|bntpcatalogue)/(book|detail/<id>); crawled {fetched}",
        "licence": "Public government catalogue data (Pusat Perbukuan, Kemendikdasmen); no personal data beyond the published credits of books. The portal shows no licence per book; each PDF prints its own licence.",
        "version_basis": "newest created_at/updated_at date of any entry as the API returns it",
        "crawled": fetched,
        "raw_sha256sums_sha256": hashlib.sha256(raw_sums).hexdigest(),
        "procedure": "python3 -I tools/converters/buku-teks.py fetch RAW_DIR (raw responses outside the repository, sources/buku-teks/SOURCE.txt) then build RAW_DIR data",
        "files": {fn: f"{n} entries, gzipped JSON array" for fn, n in counts["per_file"].items()},
        "fields": FIELDS,
        "counts": counts,
        "notes": [
            "The btpcatalogue list (the portal's BTP tab) repeats every btucatalogue book (same ids) and also holds further books of the ministry; each book is kept once, under btu when it is in both. katalog is the portal's tab, not a legal category: jenis gives the kind (buku teks utama are the books the central government provides, PP 75/2019; other publishers' assessed text books are buku teks pendamping).",
            "The API's pagination total_items is wrong for btucatalogue (it returns the btpcatalogue total); the rows were counted instead (portal_totals).",
            "The btpcatalogue list returns some rows twice (identical); they are kept once.",
            "The same ISBN may appear on several entries (a SIBI book and its Hasil Penilaian entry, editions, catalogue errors): all are kept and linked in isbn_sama; an app scanning an ISBN should offer every match.",
            "Values '#N/A', '-' and empty strings in the source are stored as null.",
            "kurikulum of SIBI Merdeka books is the edition year the portal prints (2021–2024); the portal shows no separate label for the 2025 curriculum changes (Permendikdasmen 13/2025).",
        ],
        "errata": errata,
        "related": ["mapel", "tahun-ajaran"],
    }
    with open(os.path.join(out_dir, "manifest.json"), "w") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(json.dumps(counts, ensure_ascii=False, indent=1))


# ---------------------------------------------------------------------------------------------------- main
def main(argv):
    opts = {a.split("=", 1)[0]: a.split("=", 1)[1] if "=" in a else "" for a in argv if a.startswith("--")}
    args = [a for a in argv if not a.startswith("--")]
    if len(args) == 2 and args[0] == "fetch":
        fetch(args[1], int(opts.get("--threads", "3")))
    elif len(args) == 3 and args[0] == "build":
        build(args[1], args[2])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
