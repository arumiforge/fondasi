#!/usr/bin/env python3
"""Build the content set `angket-kebutuhan-bk` (F-049; docs/counselling.md I-02): the need-assessment questionnaire for
guidance and counselling written by Arumi Studios, in three versions (SD/MI kelas 1-3, SD/MI kelas 4-6, SMP/MTs), by
the four bidang and the ten SKKPD aspects.

Source: sources/angket-kebutuhan-bk/angket.json, written by Arumi Studios (not transcribed from anyone). The converter
checks the writing rules and the structure, cross-checks the SKKPD aspect names with data/bimbingan-konseling
(instrumen.json IN-001 and IN-002), and writes the set.

  python3 -I tools/converters/angket-kebutuhan-bk.py sources/angket-kebutuhan-bk data
"""
import json
import os
import re
import sys

SET = "angket-kebutuhan-bk"
PREFIX = {"sd-awal": "DW-", "sd-atas": "DA-", "smp": "MP-"}
MAX_WORDS = {"sd-awal": 12, "sd-atas": 16, "smp": 16}
FORBIDDEN = ["nakal", "malas", "bodoh", "bermasalah", "stres", "depresi", "gangguan", "cacat", "normal", "gila"]
HOTLINES = {"08111129129"}
PHONE = re.compile(r"(?<![\d.])0\d[\d\-]{6,13}\d(?!\d)")


def words(text):
    return len(text.replace("—", " ").split())


def main(src, out_dir):
    with open(os.path.join(src, "angket.json"), encoding="utf-8") as f:
        a = json.load(f)
    errors = []
    bidang = {b["key"]: set(b["aspek"]) for b in a["framework"]["bidang"]}
    names = a["framework"]["aspek"]

    # SKKPD names must match the official lists in bimbingan-konseling
    skkpd_path = os.path.join(out_dir, "bimbingan-konseling", "instrumen.json")
    with open(skkpd_path, encoding="utf-8") as f:
        inst = {it["id"]: it for it in json.load(f)["items"]}
    for ref in ("IN-001", "IN-002"):
        for row in inst[ref]["items"]:
            if names.get(str(row["no"])) != row["aspek"]:
                errors.append(f"aspek {row['no']}: {names.get(str(row['no']))!r} differs from {ref} {row['aspek']!r}")

    ids, counts = set(), {}
    for v in a["versions"]:
        key = v["key"]
        if v["scale"] not in a["scales"]:
            errors.append(f"{key}: unknown scale {v['scale']}")
        per_bidang, aspects = {}, set()
        for it in v["items"]:
            iid, text = it["id"], it["text"]
            if iid in ids:
                errors.append(f"{iid}: duplicate id")
            ids.add(iid)
            if not iid.startswith(PREFIX[key]):
                errors.append(f"{iid}: prefix should be {PREFIX[key]}")
            if it["bidang"] not in bidang:
                errors.append(f"{iid}: unknown bidang {it['bidang']}")
            elif it["aspek"] not in bidang[it["bidang"]]:
                errors.append(f"{iid}: aspek {it['aspek']} is not in bidang {it['bidang']}")
            if not text.startswith("Aku ingin "):
                errors.append(f"{iid}: must start with 'Aku ingin'")
            if words(text) > MAX_WORDS[key]:
                errors.append(f"{iid}: {words(text)} words (max {MAX_WORDS[key]})")
            if not text.endswith("."):
                errors.append(f"{iid}: must end with a full stop")
            low = text.lower()
            for w in FORBIDDEN:
                if re.search(r"\b" + w + r"\b", low):
                    errors.append(f"{iid}: forbidden word {w!r}")
            per_bidang[it["bidang"]] = per_bidang.get(it["bidang"], 0) + 1
            aspects.add(it["aspek"])
        if len(set(per_bidang.values())) != 1 or set(per_bidang) != set(bidang):
            errors.append(f"{key}: items per bidang must be equal over all four bidang: {per_bidang}")
        if key != "sd-awal" and aspects != set(range(1, 11)):
            errors.append(f"{key}: SKKPD aspects not covered: {sorted(set(range(1, 11)) - aspects)}")
        counts[key] = len(v["items"])
        if v["safety_block"] and v["safety_block"] not in {b["key"] for b in a["safety_blocks"]}:
            errors.append(f"{key}: unknown safety block {v['safety_block']}")
    for b in a["safety_blocks"]:
        for it in b["items"]:
            if it["id"] in ids:
                errors.append(f"{it['id']}: duplicate id")
            ids.add(it["id"])
            if words(it["text"]) > 18:
                errors.append(f"{it['id']}: too long")
        counts[b["key"]] = len(b["items"])
    text = json.dumps(a, ensure_ascii=False)
    for m in PHONE.finditer(text):
        if re.sub(r"\D", "", m.group(0)) not in HOTLINES:
            errors.append(f"phone-like number {m.group(0)!r}")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        sys.exit(f"{len(errors)} problem(s)")

    dest = os.path.join(out_dir, SET)
    os.makedirs(dest, exist_ok=True)
    with open(os.path.join(dest, "angket-kebutuhan-bk.json"), "w", encoding="utf-8") as f:
        json.dump(a, f, ensure_ascii=False, indent=1)
        f.write("\n")
    manifest = {
        "version": a["written"],
        "description": "Need-assessment questionnaire for guidance and counselling (angket kebutuhan BK) written by "
                       "Arumi Studios (docs/counselling.md I-02, F-049): need statements ('Aku ingin ...') on a 4-point "
                       "scale (3-point with pictures for SD/MI kelas 1-3), by the four bidang (pribadi, sosial, belajar, "
                       "karier) and the ten SKKPD aspects; three versions (sd-awal, sd-atas, smp); an optional safety "
                       "block for named mode only (sd-atas, smp) routed to ADM-21 or ADM-40; intro and closing texts "
                       "per version and mode; administration, scoring and calibration rules.",
        "status": a["status"] + " (not calibrated: for class and grade programme planning only until the pilot is done)",
        "source": "Written by Arumi Studios (sources/angket-kebutuhan-bk/angket.json); SKKPD aspect names from "
                  "data/bimbingan-konseling instrumen.json IN-001 and IN-002 (Ditjen GTK 2016 guides).",
        "licence": "Proprietary, (c) Arumi Studios (LICENSE); SKKPD aspect names from public government documents",
        "procedure": "python3 -I tools/converters/angket-kebutuhan-bk.py sources/angket-kebutuhan-bk data (checks "
                     "the writing rules, equal items per bidang, SKKPD coverage and names), then tools/data-check --write.",
        "counts": dict(counts, items=sum(len(v["items"]) for v in a["versions"]),
                       safety_items=sum(len(b["items"]) for b in a["safety_blocks"])),
        "files": ["angket-kebutuhan-bk.json"],
        "related": "ADM-21 in docs/school-admin.md and docs/counselling.md (K-03, K-14, I-02); bimbingan-konseling "
                   "(SKKPD, struktur-layanan); answers are pupils' personal data (docs/school-data.md).",
    }
    with open(os.path.join(dest, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(json.dumps(manifest["counts"]))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
