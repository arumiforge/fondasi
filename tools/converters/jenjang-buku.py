#!/usr/bin/env python3
"""Build the data set `jenjang-buku` (ADM-27): the official reading levels of books (perjenjangan buku).

Sources (sources/jenjang-buku/SOURCE.txt):
  - Keputusan Menteri Pendidikan Dasar dan Menengah Nomor 225 Tahun 2026 tentang Pedoman Perjenjangan Buku,
    ditetapkan 15 Juli 2026: the current guideline (levels A1, A2, B1, B2, B3, C, D, E). Scanned SALINAN with an
    OCR layer, 84 pages; kept in sources/. Units are checked against the OCR layer with a fuzzy match (fuzzy());
    numbers, codes, CMYK values and the date were read on the page images and are listed in `read_from_images`.
  - Peraturan Kepala BSKAP Nomor 030/P/2022 tentang Pedoman Perjenjangan Buku, ditetapkan 2 Juni 2022: the previous
    guideline (levels A, B1, B2, B3, C, D, E), not revoked by 225/2026 and still on books printed under it; stored
    under `previous`. Word-made PDF with a text layer (except PDF pages 4 and 49, scans); kept in sources/. Units are
    checked against `pdftotext -raw` (letters and digits; a unit may run over one page break).
  - Permendikbudristek 22/2022, the parent act of 030/P/2022: only the passages on the level label on the cover.
    25.9 MB scan, so only its URL and SHA-256 are kept: the converter downloads it into CACHE_DIR when missing and
    refuses a file whose SHA-256 differs; checked against its OCR layer after explicit OCR corrections.

Everything is transcribed below as printed, with the PDF page of every unit. Printing errors and gaps are kept as
printed and listed in `errata` (F-031); where documents or parts differ, both are kept in `conflicts`; the changes from
2022 to 2026 are in `differences_2022_2026` and `mapping_2022`.

  python3 -I tools/converters/jenjang-buku.py sources/jenjang-buku data CACHE_DIR
"""
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys

# ------------------------------------------------------------------ documents

STATIC = "https://static.sc.cloudapp.web.id/content/undang-undang/"
DOCS = {
    "k225": {
        "title": "Keputusan Menteri Pendidikan Dasar dan Menengah Republik Indonesia Nomor 225 Tahun 2026 tentang "
                 "Pedoman Perjenjangan Buku",
        "number": "225 Tahun 2026", "date": "2026-07-15",
        "date_printed": "Ditetapkan di Jakarta pada tanggal 15 Juli 2026",
        "file": "Kepmendikdasmen_No_225_Tahun_2026.pdf",
        "url": STATIC + "Kepmendikdasmen_No_225_Tahun_2026.pdf",
        "url_published": "SIBI (buku.kemendikdasmen.go.id), Kebijakan: post 552 'Pedoman Perjenjangan Buku', "
                         "sk_number 'Nomor 225 Tahun 2026', published 2026-07-23, isvalid 1 "
                         "(https://api.buku.kemendikdasmen.go.id/api/post/552)",
        "sha256": "62da01d40482177daa6959bb3c038ccdd3b04dfc3cb7d1f02cd73ac9786f10d0", "bytes": 8131467, "pages": 84,
        "kept": True, "text": "scan (SALINAN, Biro Hukum) with an OCR layer; read on the page images",
    },
    "perkabadan": {
        "title": "Peraturan Kepala Badan Standar, Kurikulum, dan Asesmen Pendidikan Kementerian Pendidikan, "
                 "Kebudayaan, Riset, dan Teknologi Nomor 030/P/2022 tentang Pedoman Perjenjangan Buku",
        "number": "030/P/2022", "date": "2022-06-02",
        "date_printed": "Ditetapkan di Jakarta Pada tanggal 2 Juni 2022",
        "file": "Perkabadan_BSKAP_No_030_P_2022_Pedoman_Perjenjangan_Buku.pdf",
        "url": STATIC + "No_030_P_2022.pdf",
        "mirrors": [STATIC + "SK%20030_P_2022%20Salinan%20Peraturan%20Kabadan%20tentang%20Pedoman%20Perjenjangan"
                    "%20Buku.pdf",
                    "https://static-sc.cloudapp.web.id/content/undang-undang/No_030_P_2022.pdf"],
        "url_ministry": "https://static.buku.kemdikbud.go.id/content/undang-undang/No_030_P_2022.pdf (the Pusat "
                        "Perbukuan host this CDN serves; not reachable from the build environment, 2026-11-30)",
        "sha256": "d601fecdaae03d5a925abad6d0a3a449d551d61f27810b28486bc6b34f69c2d2", "bytes": 659268, "pages": 49,
        "url_published": "SIBI (buku.kemendikdasmen.go.id), Kebijakan: post 405 'Pedoman Perjenjangan Buku', "
                         "sk_number '030/P/2022', published 2024-08-13, isvalid 1 "
                         "(https://api.buku.kemendikdasmen.go.id/api/post/405)",
        "kept": True, "text": "text layer (Word 2019); PDF pages 4 and 49 are scans without text",
    },
    "p22": {
        "title": "Peraturan Menteri Pendidikan, Kebudayaan, Riset, dan Teknologi Nomor 22 Tahun 2022 tentang Standar "
                 "Mutu Buku, Standar Proses dan Kaidah Pemerolehan Naskah, serta Standar Proses dan Kaidah Penerbitan "
                 "Buku (Berita Negara Republik Indonesia Tahun 2022 Nomor 527)",
        "number": "22 Tahun 2022", "date": "2022-05-10",
        "date_printed": "Ditetapkan di Jakarta pada tanggal 10 Mei 2022; diundangkan 25 Mei 2022",
        "file": "PERMENDIKBUDRISTEK NOMOR 22 TAHUN 2022.pdf",
        "url": STATIC + "PERMENDIKBUDRISTEK%20NOMOR%2022%20TAHUN%202022.pdf",
        "url_ministry": "https://static.buku.kemdikbud.go.id/content/undang-undang/PERMENDIKBUDRISTEK%20NOMOR%2022%20"
                        "TAHUN%202022.pdf",
        "sha256": "671e486fd3f645c3af16993285277a2d942d1520146800d54f51ec882146a64a", "bytes": 25915418, "pages": 87,
        "kept": False, "text": "scan with OCR layer",
    },
}

CHECKS = []   # (doc, pages, text, mode): "norm" letters/digits of the raw text layer, "ocr" for Permendikbudristek 22/2022
IMAGE = []    # (doc, page, text): read on the page image or the embedded symbol picture


def t(pages, text, doc="perkabadan", mode="norm"):
    CHECKS.append((doc, pages if isinstance(pages, (list, tuple)) else [pages], text, mode))
    return text


def img(page, text, doc="perkabadan"):
    IMAGE.append((doc, page, text))
    return text


def lst(pages, *items):
    return [t(pages, x) for x in items]


# ------------------------------------------------------------------ regulation (batang tubuh)

REGULATION = {
    "doc": "perkabadan",
    "issuer": "Kepala Badan Standar, Kurikulum, dan Asesmen Pendidikan Kementerian Pendidikan, Kebudayaan, Riset, "
              "dan Teknologi",
    "number": t(1, "NOMOR 030/P/2022"),
    "title": t(1, "PEDOMAN PERJENJANGAN BUKU"),
    "signed": "2022-06-02",
    "signed_printed": img(4, "Ditetapkan di Jakarta Pada tanggal 2 Juni 2022"),
    "in_force": img(4, "Peraturan Kepala Badan ini mulai berlaku pada tanggal ditetapkan."),
    "considering": t(1, "bahwa dalam rangka melaksanakan Ketentuan Pasal 10 dan Pasal 62 Peraturan Menteri "
                        "Pendidikan, Kebudayaan, Riset, dan Teknologi Nomor 22 Tahun 2022 tentang Standar Mutu Buku, "
                        "Standar Proses dan Kaidah Pemerolehan Naskah, serta Standar Proses dan Kaidah Penerbitan "
                        "Buku, perlu menetapkan Peraturan Kepala Badan Standar, Kurikulum, dan Asesmen Pendidikan "
                        "tentang Pedoman Perjenjangan Buku;"),
    "basis": [
        t(1, "Undang-Undang Nomor 3 Tahun 2017 tentang Sistem Perbukuan (Lembaran Negara Republik Indonesia Tahun "
             "2017 Nomor 102, Tambahan Lembaran Negara Republik Indonesia Nomor 6053)"),
        t(1, "Peraturan Pemerintah Nomor 75 Tahun 2019 tentang Peraturan Pelaksanaan Undang-Undang Nomor 3 Tahun 2017 "
             "tentang Sistem Perbukuan (Lembaran Negara Republik Indonesia Tahun 2019 Nomor 193, Tambahan Lembaran "
             "Negara Republik Indonesia Nomor 6408)"),
        t(1, "Peraturan Presiden Nomor 62 Tahun 2021 tentang Kementerian Pendidikan, Kebudayaan, Riset, dan "
             "Teknologi (Lembaran Negara Republik Indonesia Tahun 2021 Nomor 156)"),
        t(2, "Keputusan Presiden Republik Indonesia Nomor 116/TPA Tahun 2021 tentang Pemberhentian dan Pengangkatan "
             "Dari dan Dalam Jabatan Pimpinan Tinggi Madya di Lingkungan Kementerian Pendidikan, Kebudayaan, Riset, "
             "dan Teknologi"),
        t(2, "Peraturan Menteri Pendidikan, Kebudayaan, Riset, dan Teknologi Nomor 28 Tahun 2021 tentang Organisasi "
             "dan Tata Kerja Kementerian Pendidikan, Kebudayaan, Riset, dan Teknologi (Berita Negara Republik "
             "Indonesia Tahun 2021 Nomor 963)"),
        t(2, "Peraturan Menteri Pendidikan, Kebudayaan, Riset, dan Teknologi Nomor 22 Tahun 2022 tentang Standar Mutu "
             "Buku, Standar Proses dan Kaidah Pemerolehan Naskah, serta Standar Proses dan Kaidah Penerbitan Buku"),
    ],
    "articles": [
        {"pasal": 2, "page": 3,
         "text": t(3, "Pedoman Perjenjangan Buku ini disusun dengan tujuan sebagai acuan untuk:"),
         "items": lst(3, "pemerolehan naskah dan penerbitan Buku bermutu sesuai dengan pembaca sasaran;",
                      "penilaian Buku Pendidikan atau penilaian Buku secara umum;", "penyediaan Buku; dan",
                      "penggunaan Buku.")},
        {"pasal": 3, "page": 3,
         "text": t(3, "Ruang lingkup Pedoman Perjenjangan Buku mencakup Buku Pendidikan dan Buku Umum.")},
        {"pasal": 4, "page": 3,
         "text": t(3, "Pedoman Perjenjangan Buku sebagaimana dimaksud dalam Pasal 3 meliputi:"),
         "items": lst(3, "Jenjang A atau Jenjang Pembaca Dini;", "Jenjang B atau Jenjang Pembaca Awal;",
                      "Jenjang C atau Jenjang Pembaca Semenjana;", "Jenjang D atau Jenjang Pembaca Madya; dan",
                      "Jenjang E atau Jenjang Pembaca Mahir.")},
        {"pasal": 5, "page": 4,
         "text": img(4, "Setiap jenjang perbukuan sebagaimana dimaksud dalam Pasal 4 digambarkan dengan simbol untuk "
                        "ditampilkan pada kover setiap Buku yang diterbitkan.")},
        {"pasal": 6, "page": 4,
         "text": img(4, "Ketentuan lebih lanjut tentang Pedoman Perjenjangan Buku tercantum dalam Lampiran yang "
                        "merupakan bagian tidak terpisahkan dari Peraturan Kepala Badan ini.")},
        {"pasal": 7, "page": 4,
         "text": img(4, "Peraturan Kepala Badan ini mulai berlaku pada tanggal ditetapkan.")},
    ],
    "lampiran_sections": ["A. Pendahuluan", "B. Peristilahan dalam Perjenjangan Buku", "C. Tujuan",
                          "D. Landasan Pemikiran", "E. Matriks Perjenjangan Buku", "F. Perihal Jenjang Kebahasaan",
                          "G. Penggunaan Label Perjenjangan", "H. Penutup", "DAFTAR PUSTAKA"],
    "pages_note": "PDF pages 1-4 are the regulation (printed - 2 - to - 4 -), PDF pages 5-49 the Lampiran (printed "
                  "- 1 - to - 45 -, so Lampiran page n = PDF page n + 4). Pages in this data are PDF pages.",
}
for s in REGULATION["lampiran_sections"]:
    t(list(range(5, 49)), s)

# ------------------------------------------------------------------ terms: Pasal 1 and Lampiran B

TERMS = [  # (no, term, Pasal 1 (PDF pages 2-3), Lampiran B (PDF pages 6-7))
    (1, "Perjenjangan Buku",
     "Perjenjangan Buku adalah pemadupadanan antara buku dan pembaca sasaran sesuai dengan tahap kemampuan membaca.",
     "Perjenjangan Buku adalah pemadupadanan antara buku dan pembaca sasaran sesuai dengan tahap kemampuan membaca."),
    (2, "Buku",
     "Buku adalah karya tulis dan/atau karya gambar yang diterbitkan berupa cetakan berjilid atau berupa publikasi "
     "elektronik yang diterbitkan secara tidak berkala.",
     "Buku adalah karya tulis dan/atau karya gambar yang diterbitkan berupa cetakan berjilid atau berupa publikasi "
     "elektronik yang diterbitkan secara tidak berkala."),
    (3, "Buku Pendidikan",
     "Buku Pendidikan adalah Buku yang digunakan dalam pendidikan umum, pendidikan kejuruan, pendidikan akademik, "
     "pendidikan profesi, pendidikan vokasi, pendidikan keagamaan, dan pendidikan khusus.",
     "Buku Pendidikan adalah Buku yang digunakan dalam pendidikan umum, pendidikan kejuruan, pendidikan akademik, "
     "pendidikan profesi, pendidikan vokasi, pendidikan keagamaan, dan pendidikan khusus."),
    (4, "Buku Umum", "Buku Umum adalah jenis Buku di luar Buku Pendidikan.",
     "Buku Umum adalah jenis Buku di luar Buku Pendidikan."),
    (5, "Buku Ramah Cerna",
     "Buku Ramah Cerna adalah karakteristik Buku berisikan materi teks/gambar yang mudah dicerna oleh Jenjang "
     "Pembaca Dini dan Jenjang Pembaca Awal.",
     "Buku ramah cerna adalah Buku dengan karakteristik berisikan materi teks/gambar yang mudah dicerna oleh Jenjang "
     "Pembaca Dini dan Jenjang Pembaca Awal."),
    (6, "Buku Berjenjang",
     "Buku Berjenjang adalah Buku yang berisikan materi teks/gambar dan bahasa yang meningkat secara bertahap dari "
     "yang sederhana hingga lebih rumit sebagai tantangan membaca.",
     "Buku berjenjang adalah Buku yang berisikan materi teks/gambar dengan penggunaan bahasa yang meningkat secara "
     "bertahap dari sederhana hingga lebih rumit sebagai tantangan membaca."),
    (7, "Jenjang A atau Jenjang Pembaca Dini",
     "Jenjang A atau Jenjang Pembaca Dini adalah jenjang pembaca yang baru kali pertama mengenal buku yang "
     "memerlukan Perancah (scaffolding) untuk mendampingi anak membaca.",
     "Jenjang A atau Jenjang Pembaca Dini adalah jenjang pembaca yang baru kali pertama mengenal buku dan belum "
     "mampu membaca sehingga memerlukan perancah (scaffolding) untuk membaca."),
    (8, "Jenjang B atau Jenjang Pembaca Awal",
     "Jenjang B atau Jenjang Pembaca Awal adalah jenjang pembaca yang memerlukan Perancah (scaffolding) dan mampu "
     "membaca teks berupa kata/frasa dengan kombinasi bunyi huruf, klausa, dan kalimat sederhana.",
     "Jenjang B atau Jenjang Pembaca Awal adalah jenjang pembaca yang sudah mampu membaca teks berupa kata/frasa "
     "dengan kombinasi bunyi huruf, klausa, kalimat sederhana, dan paragraf sederhana, serta memerlukan perancah "
     "(scaffolding) untuk membaca."),
    (9, "Jenjang C atau Jenjang Pembaca Semenjana",
     "Jenjang C atau Jenjang Pembaca Semenjana adalah jenjang pembaca yang mampu membaca teks secara lancar "
     "berbentuk paragraf dalam satu wacana.",
     "Jenjang C atau Jenjang Pembaca Semenjana adalah jenjang pembaca yang mampu membaca teks secara lancar "
     "berbentuk paragraf-paragraf dalam satu wacana."),
    (10, "Jenjang D atau Jenjang Pembaca Madya",
     "Jenjang D atau Jenjang Pembaca Madya adalah jenjang pembaca yang mampu memahami beragam teks dengan tingkat "
     "kesulitan menengah.",
     "Jenjang D atau Jenjang Pembaca Madya adalah jenjang pembaca yang mampu memahami beragam teks dengan tingkat "
     "kesulitan menengah."),
    (11, "Jenjang E atau Jenjang Pembaca Mahir",
     "Jenjang E atau Jenjang Pembaca Mahir adalah jenjang pembaca yang mampu membaca secara analitis dan kritis "
     "berbagai sumber bacaan untuk menyintesis pemikiran secara lebih baik.",
     "Jenjang E atau Jenjang Pembaca Mahir adalah jenjang pembaca yang mampu membaca beragam teks secara analitis "
     "dan kritis serta mampu menyintesis berbagai pemikiran secara lebih baik."),
    (12, "Perancah",
     "Perancah adalah strategi untuk mendampingi anak dalam melakukan sesuatu dengan bantuan hingga akhirnya menjadi "
     "mandiri.",
     "Perancah (scaffolding) adalah strategi untuk mendampingi anak dalam membaca dengan bantuan hingga akhirnya anak "
     "menjadi mandiri."),
    (13, "Pendamping perancah", None,
     "Pendamping perancah adalah pembaca mahir yang mampu membantu anak atau peserta didik untuk membaca, memahami "
     "bacaan, dan menstimulus pengetahuan mereka melalui teks serta gambar."),
]


def terms():
    out = []
    for no, term, p1, lb in TERMS:
        e = {"no": no, "term": term}
        if p1:
            e["pasal_1"] = t([2, 3], p1)
        e["lampiran"] = t([6, 7], lb)
        e["same"] = p1 == lb
        out.append(e)
    return out


# ------------------------------------------------------------------ Tabel 1 Klasifikasi Pembaca Berjenjang (PDF 16-17)

CLASSES = [
    {"class": "A", "label": t(15, "Pembaca Dini"), "levels": ["A"],
     "karakteristik": t(15, "Jenjang pembaca yang baru kali pertama mengenal buku yang memerlukan perancah "
                            "(scaffolding) untuk mendampingi anak membaca.")},
    {"class": "B", "label": t(16, "Pembaca Awal"), "levels": ["B1", "B2", "B3"],
     "karakteristik": "Jenjang pembaca yang memerlukan perancah (scaffolding) dan mampu membaca teks berupa "
                      "kata/frasa dengan kombinasi bunyi huruf, klausa, kalimat sederhana, dan paragraf sederhana."},
    {"class": "C", "label": t(16, "Pembaca Semenjana"), "levels": ["C"],
     "karakteristik": t(16, "Jenjang pembaca yang mampu membaca teks secara lancar berbentuk paragraf dalam satu "
                            "wacana.")},
    {"class": "D", "label": t(16, "Pembaca Madya"), "levels": ["D"],
     "karakteristik": t(16, "Jenjang pembaca yang mampu memahami beragam teks dengan tingkat kesulitan menengah.")},
    {"class": "E", "label": t(16, "Pembaca Mahir"), "levels": ["E"],
     "karakteristik": t(16, "Jenjang pembaca yang mampu membaca secara analitis dan kritis berbagai sumber bacaan "
                            "untuk menyintesis pemikiran secara lebih baik.")},
]
# Tabel 1 prints the B codes B1, B2, B3 in their own column, interleaved with the first lines of the text
for x in ("B1", "B2", "B3", "Jenjang pembaca yang memerlukan perancah (scaffolding) dan mampu membaca teks",
          "berupa kata/frasa dengan kombinasi bunyi huruf, klausa, kalimat sederhana, dan paragraf sederhana."):
    t(16, x)
t(15, "Tabel 1 Klasifikasi Pembaca Berjenjang")

# ------------------------------------------------------------------ Tabel 2 Matriks Perjenjangan Buku (PDF 17-43)

PLACEMENT = "Simbol diletakkan di kover depan dengan posisi yang disesuaikan agar mudah dikenali pembaca sasaran."
CAVEAT = ("meskipun pendekatan kesetaraan ini tidak selalu dapat digunakan, terutama untuk {who} dengan kemampuan "
          "membaca {how} pada usia yang sama.")
PERANCAH_B = ("Buku pada jenjang ini masih memerlukan perancah (scaffolding) yaitu keterlibatan aktif dan intensif "
              "pembaca mahir {where}.")
EXPLISIT = "Buku pada jenjang ini digunakan sebagai media pembelajaran membaca secara eksplisit dan sistematis."
B_DEVELOP = ("Buku pada jenjang ini untuk mengembangkan kemampuan belajar membaca secara benar, memahami alur tulisan, "
             "dan mengenali lingkungan sekitar.")
FORM_B = "Bentuk buku bervariasi, seperti buku kertas, buku munculan (pop-up book), dan buku buka-tutup (flap book)."
FONT_FREE = "Fon tidak berkait (sanserif), berkait (serif), dan dekoratif dengan ukuran yang disesuaikan penggunaannya."
PARA_DE = ("Menggunakan variasi paragraf berdasarkan bentuk (deduktif, induktif, ineraktif, campuran, naratif) dan "
           "berdasarkan penyajian (narasi, deskripsi, eksposisi, argumentasi, dan persuasi).")
SENT_VAR = "Menggunakan variasi kalimat tunggal dan kalimat majemuk."
NO_BALLOON = "Tidak menggunakan balon dialog/balon pikiran."
STRONG_IMG = "Ilustrasi garis atau foto yang bercerita atau secara kuat menggambarkan teks."


def comp(name, pages, *items):
    return {"component": t(pages, name), "items": [t(pages, x) for x in items]}


LEVELS = [
    {
        "code": "A", "class": "A", "order": 1, "pages": [17, 18, 19, 20], "heading": t(17, "1. Pembaca Dini (Jenjang A)"),
        "name": t(17, "Pembaca Dini"), "jenjang": t(17, "Jenjang A"), "english": t(17, "(Emergent Reader)").strip("()"),
        "symbol": {"printed": t(17, "Simbol Pembaca Dini adalah bintang berwarna merah dengan huruf A."),
                   "shape": "bintang", "colour": "merah", "text": "A"},
        "age": {"from": 0, "to": 7, "printed": t(18, "adalah untuk anak rentang usia 0–7 tahun")},
        "caveat": t(18, CAVEAT.format(who="anak-anak", how="lebih tinggi")),
        "karakteristik": [
            t(17, "Buku pada jenjang ini memerlukan perancah (scaffolding) yaitu keterlibatan aktif dan intensif "
                  "pembaca mahir dalam aktivitas membaca."),
            t([17, 18], "Buku pada jenjang ini untuk menstimulus perkembangan fisiologis, psikologis, keterampilan "
                        "bersosialisasi, dan kemampuan berpikir sederhana melalui bimbingan perancah."),
            t(18, EXPLISIT),
            t(18, "Perkiraan kesetaraan (approximate grade) pada jenjang ini adalah untuk anak rentang usia 0–7 tahun "
                  "meskipun pendekatan kesetaraan ini tidak selalu dapat digunakan, terutama untuk anak-anak dengan "
                  "kemampuan membaca lebih tinggi pada usia yang sama."),
        ],
        "components": [
            comp("Materi (Konten)", 17, "Tanpa Genre",
                 "Materi buku untuk pembaca usia dini dapat mengangkat tema pengenalan diri sendiri, pengenalan "
                 "lingkungan sekitar, cerita rakyat/folklor (dongeng) sederhana, dan cerita fantasi sederhana yang "
                 "mengandung nilai-nilai, sikap, pengetahuan, dan keterampilan, serta konsep secara konkret sesuai "
                 "dengan perkembangan dan minat anak usia dini (misalnya cerita jenaka, bunyi-bunyian, teks "
                 "berima)."),
            comp("Bentuk, Jenis, dan Ukuran Buku", 18,
                 "Bentuk buku bervariasi, seperti buku tegar/papan (board book), buku kain (cloth book), dan buku "
                 "kertas.",
                 "Jenis buku bervariasi, seperti buku bergambar nirkata (wordless picture book), buku bergambar "
                 "(picture book), buku konsep sederhana, dan buku aktivitas.",
                 "Ukuran buku bervariasi disesuaikan dengan penggunaan untuk kanak-kanak, terutama bentuk bujur "
                 "sangkar (square)."),
            {"component": t(18, "Kosakata"),
             "items": [t(18, "Bersifat sederhana dan akrab (familiar) untuk pembaca jenjang A."),
                       t(18, "Diksi (pilihan kata) berupa kata umum terdiri atas kata dasar dan kata bentukan yang "
                             "sering digunakan."),
                       t(19, "Terdapat 5–20 kosakata yang sering digunakan.")]},
            comp("Struktur Bahasa", 19,
                 "Menggunakan kombinasi fonem, suku kata, dan kata yang mudah dicerna/didekode oleh pembaca dini.",
                 "Menggunakan kata, frasa, klausa, atau kalimat tunggal."),
            {"component": t(19, "Gambar"),
             "items": [t(19, "Gambar dua dimensi (2D) atau tiga dimensi (3D)."),
                       t(19, "Ilustrasi garis atau foto yang bercerita atau menggambarkan suatu tema/konsep yang "
                             "sesuai."),
                       t(19, "Ilustrasi garis atau foto yang dapat memperkuat dan memperkaya teks."),
                       t(19, "Berwarna penuh (full color), kecuali untuk contrast book yang dapat menggunakan warna "
                             "hitam putih."),
                       t(20, "Proporsi gambar lebih dominan dibandingkan teks."),
                       t(20, NO_BALLOON)]},
            comp("Panjang dan Format", 20, "Maksimal 5 kata per kalimat.", "Maksimal 3 kalimat per halaman.",
                 "Tebal antara 8–24 halaman.",
                 "Menggunakan fon tidak berkait (sanserif) berukuran minimal 24 pt dan spasi yang memadai.",
                 "Penempatan atau posisi teks konsisten pada setiap halaman."),
        ],
        "limits": {"words_per_sentence_max": 5, "sentences_per_page_max": 3, "pages_min": 8, "pages_max": 24,
                   "font": "sanserif", "font_size_min_pt": 24, "vocabulary_min": 5, "vocabulary_max": 20,
                   "vocabulary_unit": "kosakata yang sering digunakan", "illustration_share": "lebih dominan",
                   "dialogue_balloons": False},
    },
    {
        "code": "B1", "class": "B", "order": 2, "pages": [21, 22, 23, 24], "heading": t(21, "2. PEMBACA AWAL (JENJANG B)"),
        "subheading": t(21, "a. Pembaca Awal Jenjang B1"),
        "name": t(21, "Pembaca Awal"), "jenjang": t(21, "Jenjang B1"),
        "english": t(21, "(Early/Beginning Reader)").strip("()"),
        "symbol": {"printed": t(21, "Simbol Pembaca Awal B1 adalah lingkaran berwarna ungu dan kode B1."),
                   "shape": "lingkaran", "colour": "ungu", "text": "B1"},
        "age": {"from": 6, "to": 8, "printed": t(22, "adalah untuk usia 6–8 tahun")},
        "caveat": t(22, CAVEAT.format(who="anak-anak", how="lebih rendah atau lebih tinggi")),
        "karakteristik": [
            t(21, PERANCAH_B.format(where="dalam aktivitas membaca")),
            t(21, B_DEVELOP),
            t(22, EXPLISIT),
            t(22, "Perkiraan kesetaraan (approximate grade) pada jenjang ini adalah untuk usia 6–8 tahun meskipun "
                  "pendekatan kesetaraan ini tidak selalu dapat digunakan, terutama untuk anak-anak dengan kemampuan "
                  "membaca lebih rendah atau lebih tinggi pada usia yang sama."),
        ],
        "components": [
            comp("Materi (Konten)", 21, "Genre: Puisi, Prosa/Fiksi, dan Nonfiksi.",
                 "Materi buku untuk jenjang B1 dapat mengangkat pengalaman keseharian, cerita rakyat/folklor "
                 "(dongeng), cerita fantasi, dan konsep sederhana yang mengandung nilai-nilai, sikap, pengetahuan, "
                 "dan keterampilan secara konkret sesuai dengan perkembangan dan minat anak (misalnya cerita jenaka, "
                 "petualangan, puisi berima)."),
            {"component": t(21, "Bentuk, Jenis, dan Ukuran Buku"),
             "items": [t([21, 22], FORM_B),
                       t(22, "Jenis buku bervariasi, seperti buku bergambar (picture book), buku konsep sederhana, "
                             "dan buku aktivitas."),
                       t(22, "Ukuran buku bervariasi disesuaikan dengan penggunaan untuk anak.")]},
            comp("Kosakata", 22, "Bersifat sederhana dan akrab (familiar) dengan pembaca jenjang B1.",
                 "Diksi (pilihan kata) berupa kata umum terdiri atas kata dasar dan kata bentukan yang sering "
                 "digunakan.",
                 "Memuat 25–40 kosakata yang sering digunakan."),
            {"component": t(22, "Struktur Bahasa"),
             "items": [t(22, "Menggunakan kombinasi fonem, suku kata, dan kata yang mudah dicerna/didekode oleh "
                             "pembaca jenjang B1."),
                       t(23, "Menggunakan kata, frasa, klausa, kalimat tunggal, dan kalimat majemuk setara.")]},
            comp("Gambar", 23, "Gambar dua dimensi (2D) atau tiga dimensi (3D).", STRONG_IMG,
                 "Berwarna penuh (full color).", "Proporsi gambar lebih dominan dibandingkan teks.", NO_BALLOON),
            {"component": t(23, "Panjang dan Format"),
             "items": [t(23, "Maksimal 5 kalimat per halaman."), t(23, "Maksimal 7 kata per kalimat."),
                       t(23, "Tebal 16–32 halaman."),
                       t(23, "Fon tidak berkait (sanserif) dengan ukuran minimal 20 pt dan spasi yang memadai."),
                       t(24, "Penempatan atau posisi teks konsisten pada setiap halaman.")]},
        ],
        "limits": {"words_per_sentence_max": 7, "sentences_per_page_max": 5, "pages_min": 16, "pages_max": 32,
                   "font": "sanserif", "font_size_min_pt": 20, "vocabulary_min": 25, "vocabulary_max": 40,
                   "vocabulary_unit": "kosakata yang sering digunakan", "illustration_share": "lebih dominan",
                   "dialogue_balloons": False},
    },
    {
        "code": "B2", "class": "B", "order": 3, "pages": [24, 25, 26, 27], "subheading": t(24, "b. Pembaca Awal (Jenjang B2)"),
        "name": t(24, "Pembaca Awal"), "jenjang": t(24, "Jenjang B2"),
        "english": t(24, "(Early/Beginning Reader)").strip("()"),
        "symbol": {"printed": t(24, "Simbol Pembaca Awal B2 ditandai dengan lingkaran berwarna ungu dan kode B2."),
                   "shape": "lingkaran", "colour": "ungu", "text": "B2"},
        "age": {"from": 7, "to": 9, "printed": t(25, "adalah untuk usia 7–9 tahun")},
        "caveat": t(25, CAVEAT.format(who="anak-anak", how="lebih rendah atau lebih tinggi")),
        "karakteristik": [
            t(24, PERANCAH_B.format(where="dalam membaca")),
            t([24, 25], B_DEVELOP),
            t(25, EXPLISIT),
            t(25, "Perkiraan kesetaraan (approximate grade) pada jenjang ini adalah untuk usia 7–9 tahun meskipun "
                  "pendekatan kesetaraan ini tidak selalu dapat digunakan, terutama untuk anak-anak dengan kemampuan "
                  "membaca lebih rendah atau lebih tinggi pada usia yang sama."),
        ],
        "components": [
            {"component": t(24, "Materi (Konten)"),
             "items": [t(24, "Genre: Puisi, Prosa/Fiksi, dan Nonfiksi."),
                       t([24, 25], "Materi buku untuk jenjang B2 dapat mengangkat tema pengalaman keseharian, cerita "
                                   "rakyat/folklor (dongeng), cerita sejarah, cerita fantasi, dan konsep lebih "
                                   "kompleks yang mengandung nilai-nilai, sikap, pengetahuan, dan keterampilan secara "
                                   "konkret sesuai dengan perkembangan dan minat anak (misalnya cerita jenaka, sastra "
                                   "anak, sejarah, cara kerja sesuatu).")]},
            comp("Bentuk, Jenis, dan Ukuran Buku", 25, FORM_B,
                 "Jenis buku bervariasi, seperti buku bergambar (picture book), buku konsep sederhana, dan buku "
                 "aktivitas.",
                 "Ukuran buku bervariasi disesuaikan dengan penggunaan untuk anak."),
            {"component": t(25, "Kosakata"),
             "items": [t(25, "Bersifat sederhana dan akrab (familiar) dengan pembaca jenjang B2."),
                       t(25, "Diksi (pilihan kata) berupa kata umum dan kata khusus yang berhubungan dengan materi "
                             "terdiri atas kata dasar dan kata bentukan."),
                       t(26, "Memuat 50–100 kata yang sering digunakan.")]},
            comp("Struktur Bahasa", 26,
                 "Menggunakan kombinasi fonem, suku kata, dan kata yang mudah dicerna/didekode oleh pembaca jenjang "
                 "B2.",
                 "Menggunakan kata, frasa, klausa, kalimat tunggal, dan kalimat majemuk setara."),
            comp("Gambar", 26, "Gambar tiga dimensi (3D).", STRONG_IMG, "Berwarna penuh (full color).",
                 "Proporsi gambar lebih dominan dibandingkan teks.", NO_BALLOON),
            {"component": t(26, "Panjang dan Format"),
             "items": [t(26, "Maksimal 9 kata per kalimat."), t(27, "Maksimal 7 kalimat per halaman."),
                       t(27, "Tebal 24–48 halaman."),
                       t(27, "Fon tidak berkait (sanserif) dengan ukuran minimal 18 pt dan spasi yang memadai."),
                       t(27, "Penempatan atau posisi teks di setiap halaman terstruktur dan mudah terbaca "
                             "(keterbacaan tinggi).")]},
        ],
        "limits": {"words_per_sentence_max": 9, "sentences_per_page_max": 7, "pages_min": 24, "pages_max": 48,
                   "font": "sanserif", "font_size_min_pt": 18, "vocabulary_min": 50, "vocabulary_max": 100,
                   "vocabulary_unit": "kata yang sering digunakan", "illustration_share": "lebih dominan",
                   "dialogue_balloons": False},
    },
    {
        "code": "B3", "class": "B", "order": 4, "pages": [27, 28, 29, 30, 31],
        "subheading": t(27, "c. Pembaca Awal (Jenjang B3)"),
        "name": t(27, "Pembaca Awal"), "jenjang": t(27, "Jenjang B3"),
        "english": t(27, "(Early/Beginning Reader)").strip("()"),
        "symbol": {"printed": t([27, 28], "Simbol Pembaca Awal B3 ditandai dengan lingkaran berwarna ungu dan kode "
                                          "B3."),
                   "shape": "lingkaran", "colour": "ungu", "text": "B3"},
        "age": {"from": 8, "to": 10, "printed": t(28, "adalah untuk usia 8–10 tahun")},
        "caveat": t([28, 29], CAVEAT.format(who="anak-anak", how="lebih rendah atau lebih tinggi")),
        "karakteristik": [
            t([27, 28], PERANCAH_B.format(where="dalam membaca")),
            t(28, B_DEVELOP),
            t(28, EXPLISIT),
            t([28, 29], "Perkiraan kesetaraan (approximate grade) pada jenjang ini adalah untuk usia 8–10 tahun "
                        "meskipun pendekatan kesetaraan ini tidak selalu dapat digunakan, terutama untuk anak-anak "
                        "dengan kemampuan membaca lebih rendah atau lebih tinggi pada usia yang sama."),
        ],
        "components": [
            {"component": t(27, "Materi (Konten)"),
             "items": [t(27, "Genre: Puisi, Drama, Prosa/Fiksi, dan Nonfiksi."),
                       t([27, 28], "Materi buku untuk jenjang B3 dapat mengangkat tema pengalaman keseharian, cerita "
                                   "rakyat/folklor (dongeng), cerita sejarah, cerita fantasi, dan nonfiksi yang "
                                   "mengandung nilai-nilai, sikap, pengetahuan, serta keterampilan, baik secara "
                                   "konkret maupun abstrak sesuai dengan perkembangan dan minat anak (misalnya cerita "
                                   "jenaka, sejarah, cara kerja sesuatu, gejala alam).")]},
            comp("Bentuk, Jenis, dan Ukuran Buku", 28, FORM_B,
                 "Jenis buku bervariasi, seperti buku berbab (chapter book), buku konsep yang lebih abstrak, dan "
                 "buku aktivitas.",
                 "Ukuran buku bervariasi disesuaikan dengan penggunaan untuk pembaca jenjang B3."),
            comp("Kosakata", 29, "Bersifat sederhana dan akrab (familiar) dengan pembaca jenjang B3.",
                 "Diksi (pilihan kata) berupa kata umum dan kata khusus yang berhubungan dengan materi terdiri atas "
                 "kata dasar dan kata bentukan.",
                 "Memuat 100–200 kata yang sering digunakan."),
            comp("Struktur Bahasa", 29,
                 "Menggunakan kombinasi fonem, suku kata, dan kata yang mudah dicerna/didekode oleh pembaca jenjang "
                 "B3.",
                 "Menggunakan kata, frasa, klausa, kalimat tunggal, kalimat majemuk, dan paragraf sederhana.",
                 "Dapat menggunakan dialog/percakapan."),
            {"component": t(29, "Gambar"),
             "items": [t(29, "Gambar tiga dimensi (3D)."), t(30, STRONG_IMG), t(30, "Berwarna penuh (full color)."),
                       t(30, "Proporsi gambar seimbang atau lebih kecil dibandingkan teks."),
                       t(30, "Ilustrasi menggambarkan tokoh (karakter) dan latar (tempat dan suasana)."),
                       t(30, NO_BALLOON)]},
            {"component": t(30, "Panjang dan Format"),
             "items": [t(30, "Maksimal 12 kata per kalimat."),
                       t(30, "Maksimal 3 paragraf per halaman (maksimal 3 kalimat per paragraf)."),
                       t(30, "Tebal 32–48 halaman."),
                       t(30, "Fon tidak berkait (sanserif) dengan ukuran minimal 16 pt dan spasi yang memadai."),
                       t([30, 31], "Penempatan kalimat dan paragraf di setiap halaman terstruktur dan mudah terbaca "
                                   "(keterbacaan tinggi).")]},
        ],
        "limits": {"words_per_sentence_max": 12, "paragraphs_per_page_max": 3, "sentences_per_paragraph_max": 3,
                   "pages_min": 32, "pages_max": 48, "font": "sanserif", "font_size_min_pt": 16,
                   "vocabulary_min": 100, "vocabulary_max": 200, "vocabulary_unit": "kata yang sering digunakan",
                   "illustration_share": "seimbang atau lebih kecil", "dialogue_balloons": False},
    },
    {
        "code": "C", "class": "C", "order": 5, "pages": [32, 33, 34, 35], "heading": t(32, "3. Pembaca Semenjana (Jenjang C)"),
        "name": t(32, "Pembaca Semenjana"), "jenjang": t(32, "Jenjang C"),
        "english": t(32, "(Intermediate Reader)").strip("()"),
        "symbol": {"printed": t(32, "Simbol Pembaca Semenjana ditandai dengan lingkaran berwarna biru dan kode C."),
                   "shape": "lingkaran", "colour": "biru", "text": "C"},
        "age": {"from": 10, "to": 13, "printed": t(32, "adalah untuk usia 10–13 tahun")},
        "caveat": t([32, 33], CAVEAT.format(who="anak-anak", how="lebih rendah atau lebih tinggi")),
        "karakteristik": [
            t(32, "Buku pada jenjang ini untuk mengembangkan kemampuan berpikir logis, menguasai ilmu pengetahuan "
                  "umum, dan belajar secara mandiri."),
            t([32, 33], "Perkiraan kesetaraan (approximate grade) pada jenjang ini adalah untuk usia 10–13 tahun "
                        "meskipun pendekatan kesetaraan ini tidak selalu dapat digunakan, terutama untuk anak-anak "
                        "dengan kemampuan membaca lebih rendah atau lebih tinggi pada usia yang sama."),
        ],
        "components": [
            comp("Materi (Konten)", 32, "Genre: Puisi, Drama, Prosa/Fiksi, dan Nonfiksi.",
                 "Materi buku untuk jenjang C dapat mengangkat tema lebih kompleks berupa cerita keseharian, cerita "
                 "rakyat/folklor, cerita sejarah, cerita fantasi, kisah hidup (autobiografi, biografi, memoar), "
                 "serta karya nonfiksi yang mengandung nilai-nilai, sikap, pengetahuan, dan keterampilan, baik "
                 "secara konkret maupun abstrak yang sesuai dengan perkembangan dan minat anak pembaca jenjang C."),
            {"component": t(32, "Jenis dan Ukuran Buku"),
             "items": [t([32, 33], "Jenis buku bervariasi, seperti buku berbab (chapter book), novel awal (first "
                                   "novel), buku sejarah (biografi, autobiografi), buku aktivitas, buku referensi "
                                   "(kamus, ensiklopedia), komik, dan buku konsep yang sesuai dengan tahap "
                                   "perkembangan pembaca jenjang C."),
                       t(33, "Ukuran buku standar (A3, A4, A5, B5) dan variasi ukuran lainnya yang disesuaikan "
                             "dengan penggunaan untuk pembaca jenjang C.")]},
            comp("Kosakata", 33, "Bersifat sederhana dan akrab (familiar) dengan pembaca jenjang C.",
                 "Diksi (pilihan kata) berupa kata umum dan kata khusus yang berhubungan dengan materi terdiri atas "
                 "kata dasar dan kata bentukan.",
                 "Memuat lebih dari 300 kata yang sering digunakan."),
            comp("Struktur Bahasa", 34, "Maksimal 12 kata per kalimat.",
                 "Maksimal 4 paragraf per halaman (maksimal 5 kalimat per paragraf).",
                 "Menggunakan variasi kalimat tunggal dan kalimat majemuk.",
                 "Menggunakan variasi penyajian paragraf (narasi, deskripsi, eksposisi, argumentasi, dan persuasi) "
                 "dan bentuk paragraf (deduktif dan induktif)."),
            comp("Gambar", 34, "Ilustrasi garis, fotografi, atau infografik yang mendukung teks.",
                 "Berwarna hitam putih, dua warna (duotone), atau berwarna penuh (fullcolor).",
                 "Dapat menggunakan balon dialog/balon pikiran."),
            comp("Panjang dan Format", 35, "Ketebalan disesuaikan dengan materi.", FONT_FREE),
        ],
        "limits": {"words_per_sentence_max": 12, "paragraphs_per_page_max": 4, "sentences_per_paragraph_max": 5,
                   "pages_min": None, "pages_max": None, "pages_printed": "Ketebalan disesuaikan dengan materi.",
                   "font": "sanserif, serif, dekoratif", "font_size_min_pt": None, "vocabulary_min": 301,
                   "vocabulary_printed": "lebih dari 300", "vocabulary_unit": "kata yang sering digunakan",
                   "illustration_share": None, "dialogue_balloons": True},
    },
    {
        "code": "D", "class": "D", "order": 6, "pages": [36, 37, 38], "heading": t(36, "4. Pembaca Madya (Jenjang D)"),
        "name": t(36, "Pembaca Madya"), "jenjang": t(36, "Jenjang D"), "english": t(36, "(Advanced Reader)").strip("()"),
        "symbol": {"printed": t(36, "Simbol pembaca madya D ditandai dengan segitiga berwarna hijau dan kode D."),
                   "shape": "segitiga", "colour": "hijau", "text": "D"},
        "age": {"from": 13, "to": 15, "printed": t(36, "adalah untuk usia 13–15 tahun")},
        "caveat": t([36, 37], CAVEAT.format(who="remaja", how="lebih rendah atau lebih tinggi")),
        "karakteristik": [
            t(36, "Buku pada jenjang ini untuk mengembangkan penguasaan konsep dasar keilmuan, menguatkan minat dan "
                  "bakat, serta mengembangkan wawasan dan kesadaran tentang kehidupan berorganisasi dan "
                  "bermasyarakat."),
            t([36, 37], "Perkiraan kesetaraan (approximate grade) pada jenjang ini adalah untuk usia 13–15 tahun "
                        "meskipun pendekatan kesetaraan ini tidak selalu dapat digunakan, terutama untuk remaja "
                        "dengan kemampuan membaca lebih rendah atau lebih tinggi pada usia yang sama."),
        ],
        "components": [
            comp("Materi (Konten)", 36, "Genre: Puisi, Drama, Prosa/Fiksi, dan Nonfiksi.",
                 "Materi buku ini dapat mengangkat tema lebih kompleks berupa cerita realistis, cerita "
                 "rakyat/folklor, cerita sejarah, cerita fantasi, sastra remaja, kisah hidup (autobiografi, "
                 "biografi, memoar), dan karya nonfiksi yang mengandung nilai-nilai, sikap, pengetahuan, serta "
                 "keterampilan khas untuk jenjang D, baik secara konkret maupun abstrak yang sesuai dengan "
                 "perkembangan dan minat pembaca jenjang D."),
            {"component": t(36, "Jenis dan Ukuran Buku"),
             "items": [t([36, 37], "Jenis buku bervariasi, seperti antologi puisi, antologi drama, antologi cerpen, "
                                   "novel, komik, kamus, ensiklopedia, buku how to, dan buku lainnya yang sesuai "
                                   "dengan perkembangan psikologi pembaca jenjang D."),
                       t(37, "Ukuran buku standar (A4, A5, A6, B5) dan variasi ukuran lainnya yang disesuaikan "
                             "dengan penggunaan untuk pembaca jenjang D.")]},
            comp("Kosakata", 37, "Bersifat akrab (familiar) untuk pembaca jenjang D.",
                 "Diksi (pilihan kata) berupa kata umum dan kata khusus yang lebih kompleks, termasuk kata serapan "
                 "dari bahasa asing dan bahasa daerah.",
                 "Memuat lebih dari 600 kata."),
            {"component": t(37, "Struktur Bahasa"), "items": [t([37, 38], PARA_DE), t(38, SENT_VAR)]},
            comp("Gambar", 38, "Ilustrasi garis, fotografi, diagram/grafik, atau infografik yang mendukung teks.",
                 "Berwarna hitam putih, dua warna (duotone), atau berwarna penuh (fullcolor)."),
            comp("Panjang dan Format", 38, "Ketebalan disesuaikan dengan materi.", FONT_FREE),
        ],
        "limits": {"words_per_sentence_max": None, "pages_min": None, "pages_max": None,
                   "pages_printed": "Ketebalan disesuaikan dengan materi.", "font": "sanserif, serif, dekoratif",
                   "font_size_min_pt": None, "vocabulary_min": 601, "vocabulary_printed": "lebih dari 600",
                   "vocabulary_unit": "kata", "illustration_share": None, "dialogue_balloons": None},
    },
    {
        "code": "E", "class": "E", "order": 7, "pages": [39, 40, 41, 42, 43], "heading": t(39, "5. Pembaca Mahir (Jenjang E)"),
        "name": t(39, "Pembaca Mahir"), "jenjang": t(39, "Jenjang E"), "english": t(39, "(Skilled Reader)").strip("()"),
        "symbol": {"printed": t(39, "Simbol pembaca mahir ditandai dengan segi empat berwarna kuning dan kode E."),
                   "shape": "segi empat", "colour": "kuning", "text": "E"},
        "age": {"from": 16, "from_exclusive": True, "to": None, "printed": t(39, "adalah untuk usia lebih dari 16 tahun")},
        "caveat": t([39, 40], CAVEAT.format(who="pembaca", how="lebih rendah atau lebih tinggi")),
        "karakteristik": [
            t(39, "Buku pada jenjang ini untuk mengembangkan keilmuan lanjutan, menguatkan minat dan bakat, "
                  "meningkatkan kemampuan menganalisis, serta mengembangkan wawasan dan kesadaran tentang kehidupan "
                  "berorganisasi dan bermasyarakat."),
            t([39, 40], "Perkiraan kesetaraan (approximate grade) pada jenjang ini adalah untuk usia lebih dari 16 "
                        "tahun meskipun pendekatan kesetaraan ini tidak selalu dapat digunakan, terutama untuk "
                        "pembaca dengan kemampuan membaca lebih rendah atau lebih tinggi pada usia yang sama."),
        ],
        "components": [
            comp("Materi (Konten)", 39, "Genre: Puisi, Drama, Prosa/Fiksi, dan Nonfiksi",
                 "Materi buku untuk jenjang E dapat mengangkat tema lebih kompleks berupa cerita keseharian, cerita "
                 "rakyat/folklor, cerita sejarah, cerita fantasi, sastra remaja, kisah hidup (autobiografi, "
                 "biografi, memoar), dan karya nonfiksi yang mengandung nilai-nilai, sikap, pengetahuan, serta "
                 "keterampilan khas untuk pembaca jenjang E, baik secara konkret maupun abstrak yang sesuai dengan "
                 "perkembangan dan minat pembaca jenjang E."),
            {"component": t(39, "Jenis dan Ukuran Buku"),
             "items": [t([39, 40], "Jenis buku bervariasi, seperti antologi puisi, antologi drama, antologi cerpen, "
                                   "novel, komik, sastra kanon, kamus, ensiklopedia, buku how to, dan buku lainnya "
                                   "yang sesuai dengan perkembangan psikologi pembaca jenjang E."),
                       t(40, "Ukuran buku standar (A4, A5, A6, B5) dan variasi ukuran lainnya yang disesuaikan "
                             "dengan penggunaan untuk pembaca jenjang E.")]},
            comp("Kosakata", 40, "Bersifat akrab (familiar) untuk pembaca jenjang E.",
                 "Diksi (pilihan kata) berupa kata umum dan kata khusus bidang keilmuan, termasuk penggunaan kata "
                 "serapan dan kata asing (bahasa daerah/bahasa asing).",
                 "Memuat lebih dari 900 kata yang sering digunakan."),
            comp("Struktur Bahasa", 41, PARA_DE, SENT_VAR),
            comp("Gambar", 41, "Ilustrasi garis, fotografi, diagram/grafik, atau infografik yang mendukung teks.",
                 "Berwarna hitam putih, dua warna (duotone), dan berwarna penuh (fullcolor)"),
            {"component": t(41, "Panjang dan Format"),
             "items": [t(41, "Ketebalan disesuaikan dengan materi."), t([41, 42], FONT_FREE)]},
        ],
        "limits": {"words_per_sentence_max": None, "pages_min": None, "pages_max": None,
                   "pages_printed": "Ketebalan disesuaikan dengan materi.", "font": "sanserif, serif, dekoratif",
                   "font_size_min_pt": None, "vocabulary_min": 901, "vocabulary_printed": "lebih dari 900",
                   "vocabulary_unit": "kata yang sering digunakan", "illustration_share": None,
                   "dialogue_balloons": None},
    },
]
for lv in LEVELS:
    t(lv["pages"][:2], PLACEMENT)
t(17, "Tabel 2 Matriks Perjenjangan Buku")

LIMITS_NOTE = ("Numbers parsed from the printed items of each level's components (the printed text is the source; "
               "where the matrix gives none, the field is null). 'lebih dari N' is stored as N + 1 with the printed "
               "words. The age of E 'lebih dari 16 tahun' is stored as from 16 (exclusive) with no upper bound. The level of a "
               "book is decided by holistic expert judgment (Lampiran D.2), not by these numbers alone.")

# ------------------------------------------------------------------ Tabel 3 Penggunaan Unsur Ejaan (PDF 44-45)

SPELLING = [
    {"class": "A", "label": t(44, "Pembaca Dini (A)"),
     "jenis_kata": lst(44, "Kata dasar dan kata bentukan", "Kata umum", "Tidak ada kata khusus"),
     "tanda_baca": lst(44, "Tanda titik", "Tanda koma", "Tanda tanya", "Tanda seru"),
     "huruf_kapital": lst(44, "Awal kalimat", "Nama diri"),
     "kalimat": [t(44, "Hanya klausa atau kalimat tunggal")],
     "paragraf": [t(44, "Belum ada paragraf")]},
    {"class": "B", "label": t(44, "Pembaca Awal (B)"),
     "jenis_kata": lst(44, "Kata dasar dan kata bentukan", "Kata umum dan kata khusus", "Kelompok kata (frasa)"),
     "tanda_baca": lst(44, "Tanda titik", "Tanda koma", "Tanda tanya", "Tanda seru", "Tanda kutip"),
     "huruf_kapital": lst(44, "Awal kalimat", "Nama diri"),
     "kalimat": lst(44, "Kalimat tunggal", "Kalimat majemuk setara pada jenjang B2"),
     "paragraf": lst(44, "Belum ada paragraf pada jenjang B1 dan B2",
                     "Sudah menggunakan paragraf sederhana pada jenjang B3")},
    {"class": "C", "label": t(44, "Pembaca Semenjana (C)"),
     "jenis_kata": lst(44, "Kata dasar dan kata bentukan", "Kata umum dan kata khusus", "Kelompok kata (frasa)"),
     "tanda_baca": [t(44, "Semua tanda baca.")],
     "huruf_kapital": [t(44, "Semua kata yang menggunakan huruf kapital")],
     "kalimat": lst(44, "Kalimat tunggal", "Kalimat majemuk setara"),
     "paragraf": [t(44, "Sudah menggunakan berbagai variasi paragraf")]},
    {"class": "D", "label": t(45, "Pembaca Madya (D)"),
     "jenis_kata": lst(45, "Kata dasar dan kata bentukan", "Kata umum dan kata khusus"),
     "tanda_baca": [t(45, "Semua tanda baca.")],
     "huruf_kapital": [t(45, "Semua kata yang menggunakan huruf kapital")],
     "kalimat": lst(45, "Kalimat tunggal", "Kalimat majemuk setara", "Kalimat majemuk bertingkat"),
     "paragraf": [t(45, "Sudah menggunakan berbagai variasi paragraf")]},
    {"class": "E", "label": t(45, "Pembaca Mahir €"), "label_meant": "Pembaca Mahir (E)",
     "jenis_kata": lst(45, "Kata dasar dan kata bentukan", "Kata umum dan kata khusus bidang keilmuan",
                       "Kelompok kata (frasa)"),
     "tanda_baca": [t(45, "Semua tanda baca.")],
     "huruf_kapital": [t(45, "Semua kata yang menggunakan huruf kapital")],
     "kalimat": lst(45, "Kalimat tunggal", "Kalimat majemuk setara", "Kalimat majemuk bertingkat"),
     "paragraf": [t(45, "Sudah menggunakan berbagai variasi paragraf")]},
]
t(44, "Tabel 3 Penggunaan Unsur Ejaan")

LANGUAGE = {
    "unsur_bahasa": t(43, "Unsur bahasa dibagi atas lima hal, yaitu diksi (pilihan kata), tata tulis/tata aksara "
                          "(ejaan), tata bentuk, tata kalimat, dan tata paragraf."),
    "diksi": t(43, "Pengenalan kosakata kepada anak, terutama pada jenjang pembaca dini, pembaca awal, dan pembaca "
                   "madya harus memperhatikan pilihan kata yang akrab (familiar) atau sering digunakan oleh "
                   "anak-anak."),
    "ramah_cerna": t(43, "Di dalam buku ramah cerna, kata-kata tersebut dapat ditandai dengan adanya korespondensi "
                         "(hubungan) antara kata dan huruf/bunyi secara teratur. Artinya, terdapat penggunaan kata "
                         "yang mudah dilafalkan dan berulang. Selain itu, terdapat pula korespondensi antara teks "
                         "yang disajikan dan gambar."),
    "progression_intro": t(43, "Buku untuk pembaca secara berjenjang dapat mengenalkan tata tulis/tata aksara yang "
                               "standar, yaitu"),
    "progression": lst(43, "kata dasar → kata bentukan (berimbuhan);", "kata → kelompok kata (frasa);",
                       "kata umum → kata khusus;", "kata → klausa → kalimat; dan",
                       "kalimat tunggal → kalimat majemuk → kalimat majemuk bertingkat."),
    "ejaan_baku": t(43, "Di dalam buku nonteks yang bukan merupakan buku teks untuk pembelajaran bahasa sudah dapat "
                        "digunakan ejaan baku sesuai dengan tingkat perkembangan pembaca."),
    "spelling_by_class": SPELLING,
}

# ------------------------------------------------------------------ G. Penggunaan Label Perjenjangan, Tabel 4 (PDF 45-46)

CMYK = {"A": (0, 100, 100, 0), "B": (25, 100, 0, 0), "C": (100, 100, 0, 0), "D": (100, 0, 100, 50),
        "E": (0, 0, 100, 0)}
# Colours seen in the embedded symbol pictures (dominant opaque pixel of each picture on PDF pages 17-39 and in
# Tabel 4); NOT printed as text. They differ from the printed CMYK standard (see conflicts).
OBSERVED = {"A": ("#ff1616", "#ffffff"), "B": ("#8c52ff", "#ffffff"), "C": ("#0621a0", "#ffffff"),
            "D": ("#008037", "#ffffff"), "E": ("#ffde59", "#000000")}

LABEL = {
    "pasal_5": REGULATION["articles"][3]["text"],
    "placement": t(45, "Label perjenjangan ditempatkan pada kover depan buku dengan posisi yang fleksibel di antara "
                       "judul, gambar, dan logo penerbit."),
    "size": t(45, "Ukuran label perjenjangan dapat disesuaikan dengan ukuran buku dengan dimensi minimal 1 cm."),
    "size_min_cm": 1,
    "matrix_placement": PLACEMENT,
    "table": t(45, "Tabel 4 Penggunaan Label Perjenjangan"),
    "colour_standard": [
        {"label_shown": code, "classes": [code[0]], "cmyk": dict(zip("cmyk", CMYK[code[0]])),
         "printed": "C = {} M = {} Y = {} K = {}".format(*CMYK[code[0]]),
         "page": 45 if code == "A" else 46}
        for code in ("A", "B1", "C", "D", "E")],
    "colour_standard_note": "Tabel 4 shows five labels (A, B1, C, D, E) as pictures with their 'Standar Warna'; the "
                            "label shown in each row was read on the picture. B2 and B3 have no row: the matrix "
                            "gives them the same purple circle as B1, so the B1 colour applies to them.",
    "observed_in_pdf_images": {
        "note": "Colours of the embedded symbol pictures (not printed as text, read from the pictures): fill and "
                "letter colour. For screens only; the printed CMYK is the standard.",
        "levels": {c: {"fill": OBSERVED[c][0], "letter": OBSERVED[c][1]} for c in OBSERVED}},
    "draw_your_own": "Apps draw the symbol from this description (shape, colour, code); the official pictures are "
                     "not copied into Fondasi.",
}
for code, desc in (("A", "five-pointed star, white letter A"), ("B1", "circle, white B1"), ("B2", "circle, white B2"),
                   ("B3", "circle, white B3"), ("C", "circle, white C"), ("D", "triangle (point up), white D"),
                   ("E", "square, black E")):
    img({"A": 17, "B1": 21, "B2": 24, "B3": 27, "C": 32, "D": 36, "E": 39}[code], f"symbol picture {code}: {desc}")
img(45, "Tabel 4 row 1 picture: red star A")
img(46, "Tabel 4 rows 2-5 pictures: purple circle B1, blue circle C, green triangle D, yellow square E")

# ------------------------------------------------------------------ assessment, purpose, closing

ASSESSMENT = {
    "who_assigns_level": None,
    "note": "The regulation names no body that assigns or checks a book's level. Pasal 5 makes the symbol part of "
            "the cover of every published book; Pasal 2 makes the guideline the reference for writing and "
            "publishing, assessing (penilaian), providing and using books; the closing lets Pusat Perbukuan write "
            "technical guidelines. For the books the ministry approves, its decisions list the level per title "
            "(column 'JENJANG BUKU', e.g. Kepmendikdasmen 006/H/P/2025). For a library app: record the level printed "
            "on the cover; a book without a symbol has no official level.",
    "tujuan": lst(8, "pemerolehan naskah dan penerbitan buku bermutu sesuai dengan pembaca sasaran;",
                  "penilaian buku pendidikan atau penilaian buku secara umum;", "penyediaan buku; dan",
                  "penggunaan buku."),
    "method": t(12, "Buku bacaan berjenjang menggunakan prosedur penilaian ahli kualitatif dengan pedoman standar "
                    "yang jelas."),
    "ordinal": t(13, "Jenjang buku diidentifikasi dengan urutan numerik atau alfabet dari yang mudah ke yang lebih "
                     "sulit, bukan dengan label jenjang kelas."),
    "penutup": t(47, "Pedoman ini bersifat dinamis dan terbuka untuk penyempurnaan agar dapat disesuaikan dengan "
                     "berbagai kebutuhan. Pusat Perbukuan dapat menyusun petunjuk teknis yang memerinci lebih lanjut "
                     "mengenai indikator-indikator perjenjangan/peruntukan buku berdasarkan jenis buku dan/atau bidang "
                     "keilmuan."),
}

SCHOOL_GRADES = {
    "printed": t(16, "Tingkatan kemampuan membaca tersebut dapat dihubungkan dengan jenjang pendidikan (program "
                     "pendidikan, satuan pendidikan, dan pendidikan tinggi) sebagai penyetaraan."),
    "table": None,
    "note": "The regulation gives no school grade or school level per reading level, only the approximate ages "
            "(levels[].age) with the caveat that they do not always apply. Apps must not derive grades from it.",
}

# ------------------------------------------------------------------ Permendikbudristek 22/2022 (the parent act)

P22_OCR = [("(21", "(2)"), ("fiudul", "(judul"), ("pen1rrsunan", "penyusunan")]
PARENT = [
    {"where": "Pasal 10 ayat (3)", "page": 8,
     "text": t(8, "Kelayakan penggunaan bahasa yang tepat dan komunikatif sesuai dengan tingkat penguasaan bahasa "
                  "peserta didik sebagaimana dimaksud pada ayat (1) huruf b meliputi tingkat kesederhanaan atau "
                  "tingkat kerumitan bahasa sesuai dengan kemampuan berbahasa peserta didik dan perjenjangan Buku.",
               doc="p22", mode="ocr")},
    {"where": "Lampiran, Bagian Kover, kover depan", "page": 71,
     "text": t(71, "Kover depan sekurang-kurangnya memuat informasi nama penulis, judul buku (judul utama dan "
                   "subjudul), dan logo perjenjangan buku (untuk buku pendidikan).", doc="p22", mode="ocr")},
    {"where": "Lampiran, Bagian Kover, kover belakang (g)", "page": 72,
     "text": t([71, 72], "Kover belakang dapat memuat informasi berikut ini:", doc="p22", mode="ocr"),
     "item": t(72, "perjenjangan buku; dan", doc="p22", mode="ocr")},
]

# ------------------------------------------------------------------ Kepmendikdasmen 225/2026 (the current guideline)
# Scan with an OCR layer: every unit is checked with k() against the OCR text of its pages, letters and digits only,
# allowing OCR errors (at least 90 % of the unit's characters must match in order within one stretch of text; see
# fuzzy()). Numbers, codes and CMYK values were read on the page images (read_from_images).


def k(pages, text):
    return t(pages, text, doc="k225", mode="fuzzy")


def kl(pages, *items):
    return [k(pages, x) for x in items]


REG225 = {
    "doc": "k225",
    "issuer": "Menteri Pendidikan Dasar dan Menengah Republik Indonesia",
    "kind": "Keputusan Menteri",
    "number": "225 Tahun 2026",
    "number_printed": k(1, "NOMOR 225 TAHUN 2026"),
    "title": k(1, "PEDOMAN PERJENJANGAN BUKU"),
    "signed": "2026-07-15",
    "signed_printed": img(2, "Ditetapkan di Jakarta pada tanggal 15 Juli 2026", doc="k225"),
    "in_force": k(2, "Keputusan Menteri ini berlaku pada tanggal ditetapkan."),
    "considering": kl(1,
        "bahwa kelayakan penggunaan bahasa yang tepat dan komunikatif sesuai dengan tingkat penguasaan bahasa "
        "peserta didik disesuaikan dengan perjenjangan buku;",
        "bahwa perjenjangan buku sebagaimana dimaksud dalam huruf a menjadi syarat pemenuhan ketaatasasan substantif "
        "dalam kaidah pengeditan buku;",
        "bahwa berdasarkan pertimbangan sebagaimana dimaksud dalam huruf a dan huruf b serta untuk mendukung dan "
        "menciptakan lingkungan belajar yang efektif agar proses membaca menjadi efektif dan bermakna, perlu "
        "menetapkan Keputusan Menteri Pendidikan Dasar dan Menengah tentang Pedoman Perjenjangan Buku;"),
    "basis": [
        k(1, "Undang-Undang Nomor 3 Tahun 2017 tentang Sistem Perbukuan (Lembaran Negara Republik Indonesia Tahun "
             "2017 Nomor 102, Tambahan Lembaran Negara Republik Indonesia Nomor 6053)"),
        k(1, "Peraturan Pemerintah Nomor 75 Tahun 2019 tentang Peraturan Pelaksanaan Undang-Undang Nomor 3 Tahun 2017 "
             "tentang Sistem Perbukuan (Lembaran Negara Republik Indonesia Tahun 2019 Nomor 193 Tambahan Lembaran "
             "Negara Republik Indonesia Nomor 6408)"),
        k(1, "Peraturan Presiden Nomor 188 Tahun 2024 tentang Kementerian Pendidikan Dasar dan Menengah (Lembaran "
             "Negara Republik Indonesia Tahun 2024 Nomor 385) sebagaimana telah diubah dengan Peraturan Presiden "
             "Nomor 6 Tahun 2026 tentang Perubahan atas Peraturan Presiden Nomor 188 Tahun 2024 tentang Kementerian "
             "Pendidikan Dasar dan Menengah (Lembaran Negara Republik Indonesia Tahun 2026 Nomor 13)"),
        k(1, "Peraturan Menteri Pendidikan, Kebudayaan, Riset, dan Teknologi Nomor 22 Tahun 2022 tentang Standar Mutu "
             "Buku, Standar Proses dan Kaidah Pemerolehan Naskah, serta Standar Proses dan Kaidah Penerbitan Buku "
             "(Berita Negara Republik Indonesia Tahun 2022 Nomor 527)"),
        k(2, "Peraturan Menteri Pendidikan Dasar dan Menengah Nomor 13 Tahun 2026 tentang Organisasi dan Tata Kerja "
             "Kementerian Pendidikan Dasar dan Menengah (Berita Negara Republik Indonesia Tahun 2026 Nomor 407)"),
    ],
    "diktum": [
        {"diktum": "KESATU", "text": k(2, "Menetapkan Pedoman Perjenjangan Buku yang terdiri atas:"),
         "items": kl(2, "matriks perjenjangan buku sebagaimana tercantum dalam Lampiran I;",
                     "pedoman perjenjangan buku bagi pelaku perbukuan sebagaimana tercantum dalam Lampiran II; dan",
                     "pedoman perjenjangan buku bagi pengguna perbukuan sebagaimana tercantum dalam Lampiran III,")},
        {"diktum": "KEDUA", "text": k(2, "Matriks Perjenjangan Buku sebagaimana dimaksud dalam Diktum KESATU huruf a "
                                         "terdiri atas:"),
         "items": kl(2, "buku berjenjang; dan", "buku dekode.")},
        {"diktum": "KETIGA", "text": k(2, "Keputusan Menteri ini berlaku pada tanggal ditetapkan.")},
    ],
    "revokes": None,
    "revokes_note": "No diktum revokes or names Perkabadan BSKAP 030/P/2022 (three diktum only, read on the page "
                    "image of PDF page 2); the Lampiran do not mention it either.",
    "lampiran": [{"no": "I", "title": "Matriks Perjenjangan Buku", "pages": [3, 43]},
                 {"no": "II", "title": "Pedoman Perjenjangan Buku bagi Pelaku Perbukuan", "pages": [44, 66]},
                 {"no": "III", "title": "Pedoman Perjenjangan Buku bagi Pengguna Perbukuan", "pages": [67, 84]}],
    "pages_note": "PDF pages of the scan (84). PDF pages 1-2 are the decision, 3-43 Lampiran I, 44-66 Lampiran II, "
                  "67-84 Lampiran III; the printed page numbers run on through the Lampiran (printed n = PDF n - 2).",
}
k(3, "MATRIKS PERJENJANGAN BUKU")
k(44, "LAMPIRAN II")
k(67, "LAMPIRAN III")

BUKU_BERJENJANG = k(3, "Buku berjenjang (leveled book) merupakan buku yang disusun dan/atau diklasifikasikan berdasarkan "
                       "tingkat kompleksitas teks dan kecocokannya dengan kemampuan membaca bagi pembaca sasaran.")
BUKU_DEKODE = k(39, "Buku dekode (decodable book) merupakan buku yang dirancang secara khusus untuk pembaca awal dengan "
                    "menyesuaikan teks pada pola bunyi-huruf (fonem-grafem) yang telah dipelajari.")

FONT_SERIF = ("menggunakan tipe fon tidak berkait (sanserif) dan berkait (serif) dengan bentuk yang jelas, berukuran "
              "minimal {pt} pt, dengan jarak spasi antarbaris yang memadai untuk keterbacaan, dan latar halaman teks "
              "(warna) yang tidak mengganggu keterbacaan;")
BAHAN_KERTAS = "berdasarkan bahan: buku kertas (konvensional);"
FRONT = "Simbol diletakkan di kover depan dengan posisi yang disesuaikan agar mudah dikenali oleh pembaca sasaran."
FRONT_JENJANG = ("Simbol jenjang ini diletakkan di kover depan dengan posisi yang disesuaikan agar mudah dikenali oleh "
                 "pembaca sasaran.")
FRONT_BACK = ("Simbol diletakkan di kover depan atau kover belakang dengan posisi yang disesuaikan agar mudah dikenali "
              "oleh pembaca sasaran.")
KONTEN_DE = ("berdasarkan konten: antologi puisi, antologi drama, antologi cerpen, drama, novel, buku informasi, buku "
             "referensi (kamus, ensiklopedia, atlas, dan sebagainya), dan buku aktivitas; dan")
WORDS = ("menggunakan maksimal {n} kata dalam 1 kalimat dengan tetap mempertimbangkan keterbacaan teks dan kemudahan "
         "untuk dipahami;")
ONE_IDEA = "menggunakan jumlah kalimat yang memadai untuk 1 paragraf dengan hanya ada satu pokok pikiran;"
THICK_48 = ("menggunakan format ketebalan isi/materi ≥48 halaman untuk dapat menampung alur/penjelasan yang lebih "
            "lengkap, tetapi tetap {how} bagi pembaca {code}.")

# (code, pages, name, symbol: (printed, shape, colour, cmyk, placement), karakteristik, age (from, to, printed),
#  genre, bentuk[], illustration share (printed or None), format[], limits)
L26 = [
    ("A1", [7, 8, 9], "Pembaca Dini",
     ("Simbol Pembaca Dini yakni bentuk bintang berwarna merah dengan kode A1.", "bintang", "merah", (0, 100, 100, 0),
      "Simbol jenjang ini diletakkan di kover depan dengan posisi yang disesuaikan agar mudah dikenali oleh pemberi "
      "dukungan/perancah (scaffolder)."),
     "Pembaca membangun fondasi bahasa yang mudah diterima (kemampuan bahasa reseptif).",
     (0, 3, "Peruntukan usia: 0–3 tahun (batita)."),
     "tanpa genre (belum ada penjenisan karya); dan",
     ["berdasarkan bahan: buku kain, buku tegar/buku papan;",
      "berdasarkan penyajian: buku interaktif, buku indra (buku stimulus peraba dan stimulus pendengaran);",
      "berdasarkan konten: buku gambar bercerita nirkata atau teks sangat minim dan buku konsep konkret (sederhana);",
      "buku khusus: buku kontras, satu objek atau gambar; dan",
      "ukuran buku bervariasi disesuaikan dengan penggunaan untuk batita, termasuk ukuran manasuka dengan bentuk "
      "unik."],
     "proporsi gambar sangat dominan dibandingkan teks; dan",
     ["menggunakan maksimal 6 kata dalam satu kalimat;",
      "menggunakan maksimal 3 kalimat dalam 1 halaman yang disusun sebagai baris, bukan paragraf;",
      "menggunakan format ketebalan isi/materi maksimal 16 halaman; dan",
      "menggunakan tipe fon tidak berkait (sanserif) berukuran minimal 24 pt dan spasi yang memadai untuk "
      "keterbacaan."],
     {"words_per_sentence_max": 6, "sentences_per_page_max": 3, "paragraphs": False, "pages_min": None,
      "pages_max": 16, "font": "sanserif", "font_size_min_pt": 24, "illustration_share": "gambar sangat dominan"}),
    ("A2", [9, 10, 11, 12], "Pembaca Dini",
     ("Simbol Pembaca Dini yakni bentuk bintang berwarna merah dengan kode A2.", "bintang", "merah", (0, 100, 100, 0),
      "Simbol jenjang ini diletakkan di kover depan dengan posisi yang disesuaikan agar mudah dikenali oleh pemberi "
      "dukungan/perancah dan pembaca sasaran."),
     "Pembaca mengembangkan kemampuan sosial dan kemampuan berpikir sederhana.",
     (3, 7, "Peruntukan usia: 3–7 tahun."),
     "bergenre fiksi sederhana (satu tokoh utama, plot tunggal, alur linier) dan nonfiksi (pengenalan konsep dasar);",
     ["berdasarkan bahan: buku kain, buku tegar/buku papan, dan buku kertas (konvensional);",
      "berdasarkan penyajian: buku interaktif, buku indra (buku stimulus peraba dan stimulus pendengaran);",
      "berdasarkan konten: buku gambar bercerita nirkata atau teks sangat minim, buku konsep konkret (sederhana), "
      "dan buku aktivitas; dan",
      "ukuran buku bervariasi disesuaikan dengan penggunaan untuk batita, termasuk ukuran manasuka dengan bentuk "
      "unik."],
     "proporsi gambar sangat dominan dibandingkan teks karena gambar berperan utama untuk membantu anak memahami "
     "alur, tokoh, latar, dan emosi cerita;",
     ["menggunakan maksimal 6 kata dalam satu kalimat;",
      "menggunakan maksimal 3 kalimat dalam 1 halaman yang disusun sebagai baris, bukan paragraf;",
      "menggunakan tipe fon tidak berkait (sanserif) dengan bentuk yang jelas, berukuran minimal 24 pt, dengan jarak "
      "spasi yang memadai untuk keterbacaan;",
      "menggunakan format ketebalan isi/materi maksimal 24 halaman; dan",
      "sudah mengenalkan fitur teks dasar pada buku, seperti judul, nama penulis, nama ilustrator, dan nomor "
      "halaman."],
     {"words_per_sentence_max": 6, "sentences_per_page_max": 3, "paragraphs": False, "pages_min": None,
      "pages_max": 24, "font": "sanserif", "font_size_min_pt": 24, "illustration_share": "gambar sangat dominan"}),
    ("B1", [12, 13, 14, 15, 16], "Pembaca Awal",
     ("Simbol Pembaca Awal B1 yakni bentuk lingkaran berwarna ungu dan kode B1.", "lingkaran", "ungu",
      (60, 100, 0, 0), FRONT),
     "Pembaca mengembangkan kemampuan membaca permulaan (dekode, membaca lancar, memahami makna sederhana, "
     "mengaitkan dengan pengalaman sehari-hari).",
     (6, 8, "Peruntukan usia: 6–8 tahun."),
     "bergenre fiksi, puisi, dan nonfiksi",
     [BAHAN_KERTAS,
      "berdasarkan penyajian: buku bergambar, buku bergambar munculan (pop-up book), buku bergambar buka-tutup;",
      "berdasarkan konten: buku gambar bercerita, buku konsep konkret (sederhana), buku informasi, dan buku "
      "aktivitas; dan",
      "ukuran buku bervariasi dengan menggunakan ukuran standar A5, A4, B5, atau ukuran manasuka yang disesuaikan "
      "dengan penggunaan untuk pembaca jenjang B1."],
     "proporsi gambar terhadap teks masih dominan, tetapi teks sudah berperan penting dalam menjelaskan cerita atau "
     "informasi;",
     [WORDS.format(n=8),
      "menggunakan maksimal 6 kalimat dalam 1 yang disusun sebagai baris, bukan paragraf, termasuk monolog/dialog;",
      FONT_SERIF.format(pt=18),
      "menggunakan format ketebalan isi/materi 16–32 halaman; dan",
      "sudah mengenalkan fitur teks dasar, seperti judul, nama penulis, nama ilustrator, dan nomor halaman"],
     {"words_per_sentence_max": 8, "sentences_per_page_max": 6, "paragraphs": False, "pages_min": 16,
      "pages_max": 32, "font": "sanserif, serif", "font_size_min_pt": 18,
      "illustration_share": "gambar masih dominan"}),
    ("B2", [16, 17, 18, 19, 20, 21], "Pembaca Awal",
     ("Simbol Pembaca Awal B2 ditandai dengan bentuk lingkaran berwarna ungu dan kode B2.", "lingkaran", "ungu",
      (50, 70, 0, 0), FRONT_JENJANG),
     "Pembaca mulai mengembangkan kelancaran membaca yang lebih stabil, sudah mampu memahami paragraf pendek, "
     "mengenali gagasan utama dan pendukung, serta mulai mengenali unsur teks (judul, subjudul, keterangan gambar) "
     "untuk menarik simpulan sederhana dengan dukungan pendidik atau orang dewasa.",
     (7, 9, "Peruntukan usia: 7–9 tahun."),
     "bergenre fiksi, puisi, drama, dan nonfiksi",
     [BAHAN_KERTAS, "berdasarkan penyajian: buku bergambar;",
      "berdasarkan konten: buku gambar bercerita, buku konsep konkret (sederhana), buku informasi, dan buku "
      "aktivitas; dan",
      "ukuran buku bervariasi dengan menggunakan ukuran standar A4, A5, B5, atau ukuran manasuka yang disesuaikan "
      "dengan penggunaan untuk pembaca jenjang B2."],
     "proporsi teks lebih dominan daripada gambar karena teks mulai menjadi sumber utama informasi, sedangkan gambar "
     "berfungsi sebagai penopang (petunjuk konteks, bukti visual);",
     [WORDS.format(n=8), "sudah dapat menggunakan paragraf dengan maksimal 4 kalimat dalam 1 paragraf;",
      "dapat menggunakan urutan poin-poin proses (pemerincian) untuk buku nonfiksi;",
      FONT_SERIF.format(pt=14)[:-1] + "; dan",
      "menggunakan format ketebalan isi/materi 24–48 halaman untuk dapat menampung alur/penjelasan yang lebih "
      "lengkap, tetapi tetap ringan bagi pembaca B2."],
     {"words_per_sentence_max": 8, "sentences_per_paragraph_max": 4, "paragraphs": True, "pages_min": 24,
      "pages_max": 48, "font": "sanserif, serif", "font_size_min_pt": 14,
      "illustration_share": "teks lebih dominan"}),
    ("B3", [21, 22, 23, 24, 25, 26], "Pembaca Awal",
     ("Simbol Pembaca Awal B3 ditandai dengan bentuk lingkaran berwarna ungu dan kode B3.", "lingkaran", "ungu",
      (50, 70, 0, 0), FRONT_JENJANG),
     "Pembaca mulai mampu membaca dengan lancar (lebih akurat dengan intonasi yang makin baik) pada teks yang lebih "
     "panjang.",
     (8, 11, "Peruntukan usia: 8–11 tahun."),
     "bergenre fiksi, puisi, drama, dan nonfiksi",
     [BAHAN_KERTAS, "berdasarkan penyajian: buku bergambar, buku berbab), buku multiteks;",
      "berdasarkan konten: antologi cerpen, antologi puisi, antologi drama, buku konsep abstrak, buku informasi, dan "
      "buku aktivitas;",
      "ukuran buku bervariasi dengan menggunakan ukuran standar A4, A5, B5, atau ukuran manasuka yang disesuaikan "
      "dengan penggunaan untuk pembaca jenjang B3."],
     "menggunakan proporsi teks-gambar menuju teks lebih dominan daripada gambar;",
     [WORDS.format(n=10), "menggunakan maksimal 5 kalimat dalam 1 paragraf;", FONT_SERIF.format(pt=14)[:-1] + "; dan",
      "menggunakan format ketebalan isi/materi 32–64 halaman untuk dapat menampung alur/penjelasan yang lebih "
      "lengkap, tetapi tetap ringan bagi pembaca B3."],
     {"words_per_sentence_max": 10, "sentences_per_paragraph_max": 5, "paragraphs": True, "pages_min": 32,
      "pages_max": 64, "font": "sanserif, serif", "font_size_min_pt": 14,
      "illustration_share": "menuju teks lebih dominan"}),
    ("C", [26, 27, 28, 29, 30, 31], "Pembaca Semenjana",
     ("Simbol Pembaca Semenjana ditandai dengan lingkaran berwarna biru dan kode C.", "lingkaran", "biru",
      (100, 70, 0, 0), FRONT_BACK),
     "Pembaca mulai beralih fokus ke membaca berbagai bidang keilmuan untuk mengembangkan kemampuan berpikir logis, "
     "memperluas pengetahuan umum, dan menjadi pembelajar mandiri.",
     (10, 13, "Peruntukan usia: 10–13 tahun."),
     "multigenre sastra anak: fiksi (kumpulan cerpen, novela/novelet/novel); puisi dan drama anak; nonfiksi sejarah, "
     "nonfiksi informasi, nonfiksi pengembangan diri, dan sebagainya;",
     [BAHAN_KERTAS, "berdasarkan penyajian: buku bergambar, buku multiteks, komik",
      "berdasarkan konten: antologi puisi, antologi drama, antologi cerpen, drama, novel awal, buku konsep abstrak, "
      "buku informasi, buku referensi (kamus, ensiklopedia, atlas, dan sebagainya), dan buku aktivitas; dan",
      "ukuran buku bervariasi dengan menggunakan ukuran standar A5, A4, B5, atau ukuran manasuka yang disesuaikan "
      "dengan penggunaan untuk pembaca jenjang C."],
     None,
     [WORDS.format(n=12), "menggunakan maksimal 7 kalimat dalam 1 paragraf;",
      "mengorganisasikan teks dibantu judul bab, subbab, dan sub-subbab;", FONT_SERIF.format(pt=12)[:-1] + "; dan",
      THICK_48.format(how="ringan", code="C")],
     {"words_per_sentence_max": 12, "sentences_per_paragraph_max": 7, "paragraphs": True, "pages_min": 48,
      "pages_max": None, "font": "sanserif, serif", "font_size_min_pt": 12, "illustration_share": None}),
    ("D", [31, 32, 33, 34, 35], "Pembaca Madya",
     ("Simbol pembaca madya D ditandai dengan segitiga berwarna hijau dan kode D.", "segitiga", "hijau",
      (100, 0, 100, 0), FRONT_BACK),
     "Pembaca mulai menguasai konsep dasar pengetahuan, memperkuat minat dan bakat, serta mengembangkan pemahaman "
     "tentang hidup berorganisasi dan bermasyarakat. Mereka telah menggunakan teks pada jenjang kelas dengan tema "
     "dari berbagai disiplin ilmu untuk meningkatkan pemahaman.",
     (12, 15, "Peruntukan usia: 12–15 tahun."),
     "multigenre: fiksi, puisi, drama, dan nonfiksi;",
     [BAHAN_KERTAS, "berdasarkan penyajian: buku multiteks, novel grafis, dan komik;", KONTEN_DE,
      "ukuran buku bervariasi dengan menggunakan ukuran standar A6 (saku), A5, A4, B5 atau ukuran manasuka yang "
      "disesuaikan dengan penggunaan untuk pembaca jenjang D."],
     None,
     [WORDS.format(n=17), ONE_IDEA, "mengorganisasikan teks dibantu judul bab, subbab, sub-subbab;",
      "menjaga konsistensi grid dan hierarki tipografi (judul-subjudul-teks);", FONT_SERIF.format(pt=12)[:-1] + "; dan",
      THICK_48.format(how="relevan", code="D")],
     {"words_per_sentence_max": 17, "sentences_per_paragraph_max": None, "paragraphs": True, "pages_min": 48,
      "pages_max": None, "font": "sanserif, serif", "font_size_min_pt": 12, "illustration_share": None}),
    ("E", [35, 36, 37, 38], "Pembaca Mahir",
     ("Simbol pembaca mahir ditandai dengan segi empat berwarna kuning dan kode E.", "segi empat", "kuning",
      (0, 5, 100, 0), "Simbol dapat diletakkan secara bebas di kover buku."),
     "Pembaca mulai memperdalam ilmu pengetahuan, menguatkan minat dan bakat, meningkatkan kemampuan menganalisis, "
     "serta memperluas wawasan tentang kehidupan berorganisasi dan bermasyarakat. Pembaca dituntut membaca teks yang "
     "kompleks dari berbagai disiplin ilmu secara kritis dan analitis.",
     (15, None, "Peruntukan usia: 15 tahun ke atas."),
     "multigenre: fiksi, puisi, drama, dan nonfiksi;",
     [BAHAN_KERTAS, "berdasarkan penyajian: buku multiteks, novel grafis, panduan grafis, dan komik;", KONTEN_DE,
      "ukuran buku bervariasi dengan menggunakan ukuran standar A6 (saku), A5, A4, B5 atau ukuran manasuka yang "
      "disesuaikan dengan penggunaan untuk pembaca jenjang E."],
     None,
     [WORDS.format(n=17), ONE_IDEA, "mengorganisasikan teks dibantu judul bab, subbab, sub-subbab;",
      "menjaga konsistensi grid dan hierarki tipografi (judul-subjudul-teks);", FONT_SERIF.format(pt=12)[:-1] + "; dan",
      THICK_48.format(how="ringan", code="E")],
     {"words_per_sentence_max": 17, "sentences_per_paragraph_max": None, "paragraphs": True, "pages_min": 48,
      "pages_max": None, "font": "sanserif, serif", "font_size_min_pt": 12, "illustration_share": None}),
]
CLASS_OF = {"A1": "A", "A2": "A", "B1": "B", "B2": "B", "B3": "B", "C": "C", "D": "D", "E": "E"}
ENGLISH_2022 = {"A": "Emergent Reader", "B": "Early/Beginning Reader", "C": "Intermediate Reader",
                "D": "Advanced Reader", "E": "Skilled Reader"}


def levels_2026():
    out = []
    for i, (code, pages, name, sym, kar, age, genre, bentuk, share, fmt, limits) in enumerate(L26, 1):
        printed, shape, colour, cmyk, place = sym
        p0 = pages[:2]
        # the numbers were read on the page images (the fuzzy OCR check cannot tell one digit from another)
        nums = re.findall(r"[≥]?\d+(?:–\d+)?\s*(?:kata|kalimat|halaman|pt)", " ".join(fmt))
        img(pages[0], f"{code}: {'; '.join(nums)}; {age[2]}", doc="k225")
        out.append({
            "code": code, "class": CLASS_OF[code], "order": i, "pages": pages,
            "name": k(p0, name), "jenjang": k(p0, f"{name} Jenjang {code}"), "label": f"{name} {code}",
            "symbol": {"printed": k(p0, printed), "shape": shape, "colour": colour, "text": code,
                       "cmyk": dict(zip("cmyk", cmyk)), "cmyk_printed": img(pages[0], ("C = {}, M = {}, Y = {}, K = {}" if code in ("B1", "B2")
                                                     else "C = {} M = {} Y = {} K = {}").format(*cmyk), doc="k225"),
                       "placement": k(p0, place)},
            "karakteristik": k(p0, kar),
            "age": {"from": age[0], "to": age[1], "printed": k(p0, age[2])},
            "school_grades": None,
            "components": [
                {"component": "Materi (Konten)", "items": [k(pages, genre)], "partial": True},
                {"component": "Bentuk, Jenis, dan Ukuran Buku", "items": kl(pages, *bentuk)},
                {"component": "Gambar/Ilustrasi", "items": [k(pages, share)] if share else [], "partial": True},
                {"component": "Format Teks dan Desain Isi", "items": kl(pages, *fmt)},
            ],
            "limits": limits,
        })
    return out


NOT_TRANSCRIBED_2026 = (
    "Per level, Lampiran I also prints the literacy indicators (Indikator kesiapan/kemampuan literasi), the further "
    "items of Materi (Konten) and Gambar/Ilustrasi, Kosakata, Struktur Bahasa, Level Kognitif dalam Buku and Jenis "
    "Pemberian Dukungan (Scaffolding) yang Disarankan; Lampiran I.II the decodable-book matrix (phonics patterns per "
    "level); Lampiran II guidance for writers, illustrators, editors and publishers; Lampiran III guidance for parents, "
    "teachers, librarians, schools and communities. These are not transcribed (components marked partial); read them "
    "in the PDF pages given per level.")

DEKODE = {
    "definition": BUKU_DEKODE,
    "levels": ["B1", "B2", "B3"],
    "decodable_words_min_percent": {"B1": 75, "B2": 75, "B3": 75},
    "decodable_words_printed": [k(43, "Minimal 75% kata dapat didekode.")],
    "pages": {"B1": {"min": 8, "max": 16, "printed": k(43, "8–16 halaman")},
              "B2": {"min": 12, "max": 24, "printed": k(43, "12–24 halaman")},
              "B3": {"min": 16, "max": 24, "printed": img(43, "16–24 halaman", doc="k225")}},
    "tata_letak": kl(43, "Teks diletakkan di area yang bersih atau latar belakang yang kontras agar terbaca dengan "
                         "jelas (teks diletakkan di halaman tersebut tanpa menimpa gambar).",
                     "Penempatan teks konsisten di setiap halaman untuk memandu arah baca."),
    "subjenjang": k(43, "Penerbit dapat membuat subjenjang yang lebih terperinci pada tiap jenjang. Penanda atau logo "
                        "subjenjang dicantumkan pada kover depan secara jelas dan konsisten, tanpa menghilangkan atau "
                        "menggantikan simbol jenjang sebagaimana diatur dalam Matriks Buku Berjenjang."),
    "note": "A book can be both leveled (symbol of its level) and decodable (B1-B3). The decodable matrix's phonics "
            "patterns are not transcribed.",
}

USE_2026 = {
    "doc": "k225",
    "age_is_predictive": k(70, "Matriks Buku Berjenjang memberikan rentang usia sebagai acuan prediktif."),
    "age_flexible": k(70, "Namun, rentang usia itu bersifat fleksibel dan tidak kaku sebab kecepatan perkembangan "
                          "literasi setiap murid bersifat unik"),
    "choose_by_assessment": k([70, 71], "Penentuan buku yang paling tepat harus tetap didasarkan pada hasil asesmen "
                                        "awal, bukan semata-mata usia kronologisnya."),
    "assessment_from_grade_3": k([70, 71], "Asesmen awal membaca dapat mulai dilakukan di kelas 3 SD menggunakan perangkat "
                                     "asesmen diagnostik literasi membaca."),
    "five_finger": {
        "name": "Teknik Lima Jari",
        "how": k(70, "Murid dapat diminta mengangkat jarinya setiap kali menemukan kata yang sulit dilafalkan atau "
                     "sulit dieja saat membaca. Apabila terdapat lebih dari lima kata yang tak dapat dibaca, buku "
                     "tersebut terlalu sulit untuknya."),
        "results": [
            {"fingers_min": 0, "fingers_max": 1, "result": "terlalu mudah",
             "printed": k(71, "0–1 jari: Buku terlalu mudah. Murid mungkin sudah menguasai tingkat ini dan dapat "
                              "mencari buku lain yang lebih menantang.")},
            {"fingers_min": 2, "fingers_max": 4, "result": "tepat",
             "printed": k(71, "2–4 jari: Buku berada pada tingkat yang tepat. Murid tertantang untuk membaca dan "
                              "memahami sebagian besar teksnya.")},
            {"fingers_min": 5, "fingers_max": None, "result": "terlalu sulit",
             "printed": img(71, "≥5 jari: Buku terlalu sulit untuk dibaca sendiri saat ini. Sebaiknya, buku itu "
                                "dibacakan bersama orang lain yang lebih mahir atau guru dapat menyarankan buku lain "
                                "yang lebih sesuai.", doc="k225")},
        ],
    },
    "library": {
        "heading": k(81, "Pemanfaatan oleh Pustakawan/ Petugas Perpustakaan Sekolah"),
        "collaboration": kl(81, "Pustakawan berkomunikasi dengan wali kelas untuk mendapatkan informasi tentang "
                                "kemampuan membaca murid di tiap kelas.",
                            "Petugas perpustakaan dan wali kelas menjadwalkan waktu kunjung perpustakaan untuk setiap "
                            "kelas."),
        "management": kl([81, 82],
                         "rutin melakukan pendataan atau inventarisasi koleksi buku di perpustakaan sekolah, sehingga "
                         "koleksi buku dan bacaan yang ada di perpustakaan sekolah dapat digunakan secara optimal;",
                         "membuat katalog atau poster yang memuat informasi tentang buku-buku sesuai pedoman "
                         "perjenjangan.",
                         "mengatur sirkulasi buku untuk menghindari kebosanan murid; dan",
                         "memiliki tempat penyimpanan buku yang memadai dan menarik minat pembaca; kover buku untuk "
                         "pembaca dini, awal, dan semenjana dipajang menghadap ke depan; label jenjang dan buku "
                         "disusun berdasarkan jenjang (jenjang rendah dipajang di bagian bawah rak buku)."),
    },
    "borrowing": k([82, 83], "mengedukasi murid tentang cara memilih buku berjenjang dan memfasilitasi peminjaman buku "
                       "berjenjang di perpustakaan dan pojok baca sekolah-kebijakan peminjaman buku oleh murid "
                       "tentunya disertai ruang keleluasaan bagi murid untuk memilih buku sesuai minatnya pada jenjang "
                       "di atas atau di bawah kemampuannya."),
    "shelf_markers": k(83, "Rak buku dapat diberikan simbol atau penanda jenjang yang jelas untuk membantu pengunjung "
                           "menemukan buku yang dibutuhkan."),
    "app_notes": "For a school library app (ADM-27): record the level printed on the cover (A1…E, or the 2022 A…E); "
                 "let the child or teacher filter by level; offer the five-finger check; never block a loan because "
                 "the level is above or below the child's (the guideline asks for freedom to choose).",
}

ASSESS_2026 = {
    "doc": "k225",
    "pemerintah_pusat": k(65, "Penilaian buku berjenjang dan buku dekode sebagai bagian dari peningkatan mutu buku "
                              "pendidikan."),
    "who_assigns_level": None,
    "note": "Like 030/P/2022, the decision names no body that assigns a level to a given book: the publisher prints "
            "the symbol following the matrix (Lampiran II); Tabel 7 lists assessment of leveled and decodable books "
            "among the central government's roles.",
}

# ------------------------------------------------------------------ status as of 2026-11-30

STATUS = {
    "checked": "2026-11-30",
    "current": "k225",
    "finding": "Kepmendikdasmen 225/2026 (2026-07-15) is the current guideline: a newer act of the Minister on the "
               "same subject, with new levels A1/A2, new ages, new symbol colours and new criteria. It does not "
               "revoke or name Perkabadan BSKAP 030/P/2022, and the ministry's SIBI portal still lists both as valid "
               "(isvalid 1). No other act on book levelling after 2026-07-15 was found. Not exhaustive: "
               "jdih.kemendikdasmen.go.id and peraturan.go.id do not answer from the build environment.",
    "practice": "Books published under 030/P/2022 carry its symbols (A, B1-B3, C, D, E with the 2022 colours); books "
                "published after 2026-07-15 carry the 2026 symbols (A1, A2, B1-B3, C, D, E). A library holds both: "
                "`previous` keeps the 2022 scheme and `mapping` relates the two.",
    "evidence": [
        {"title": "SIBI Kebijakan post 552 (225/2026) and post 405 (030/P/2022)",
         "url": "https://api.buku.kemendikdasmen.go.id/api/post/552",
         "seen": "2026-11-30", "uses": "both listed, isvalid 1, linking the PDFs on static.sc.cloudapp.web.id"},
        {"title": "Keputusan Menteri Pendidikan Dasar dan Menengah Nomor 006/H/P/2025 tentang Buku Nonteks pada "
                  "Pendidikan Dasar yang Memenuhi Syarat Kelayakan untuk Digunakan sebagai Buku Pengayaan dalam "
                  "Mendukung Proses Pembelajaran",
         "date": "2025-06-25", "url": STATIC + "SK_No_006_H_P_2025.pdf",
         "sha256": "c348a95d0d142b6e4c0593b56fc2e59772959da5edbb3e669c58da6497cc7325", "bytes": 1322079,
         "uses": "lists approved books with a 'JENJANG BUKU' column such as 'Pembaca Awal (B2)' (the 2022 scheme in "
                 "use before 225/2026)"},
        {"title": "SIBI catalogue (buku.kemendikdasmen.go.id, bundle /static/js/main.981bafe7.js)", "seen": "2026-11-30",
         "uses": "filters level_A, level_B1 … level_E ('Pembaca Dini A' … 'Pembaca Mahir E', the 2022 scheme); no A1/A2 "
                 "filter yet"},
    ],
    "not_reachable": ["jdih.kemendikdasmen.go.id", "peraturan.go.id", "static.buku.kemdikbud.go.id"],
}

# ------------------------------------------------------------------ 2022 -> 2026

MAPPING = [
    {"code_2022": "A", "codes_2026": ["A1", "A2"], "note": "A is split: A1 0–3 tahun, A2 3–7 tahun (2022: 0–7)"},
    {"code_2022": "B1", "codes_2026": ["B1"]}, {"code_2022": "B2", "codes_2026": ["B2"]},
    {"code_2022": "B3", "codes_2026": ["B3"]}, {"code_2022": "C", "codes_2026": ["C"]},
    {"code_2022": "D", "codes_2026": ["D"]}, {"code_2022": "E", "codes_2026": ["E"]},
]
DIFFERENCES = [
    {"topic": "levels", "2022": "7: A, B1, B2, B3, C, D, E", "2026": "8: A1, A2, B1, B2, B3, C, D, E"},
    {"topic": "ages (tahun)", "2022": "A 0–7, B1 6–8, B2 7–9, B3 8–10, C 10–13, D 13–15, E lebih dari 16",
     "2026": "A1 0–3, A2 3–7, B1 6–8, B2 7–9, B3 8–11, C 10–13, D 12–15, E 15 tahun ke atas (no gap)"},
    {"topic": "symbol colours (CMYK)", "2022": "A 0/100/100/0, B 25/100/0/0, C 100/100/0/0, D 100/0/100/50, "
                                               "E 0/0/100/0",
     "2026": "A1, A2 0/100/100/0, B1 60/100/0/0, B2 and B3 50/70/0/0, C 100/70/0/0, D 100/0/100/0, E 0/5/100/0"},
    {"topic": "symbol shapes and colour names", "2022": "star red, circle purple, circle blue, triangle green, "
                                                        "square yellow", "2026": "unchanged"},
    {"topic": "symbol placement", "2022": "front cover for every level (Lampiran G: flexible among title, picture "
                                          "and publisher logo, at least 1 cm)",
     "2026": "front cover for A1-B3; front or back cover for C and D; anywhere on the cover for E; publishers may "
             "add sub-level marks without replacing the symbol"},
    {"topic": "words per sentence (max)", "2022": "A 5, B1 7, B2 9, B3 12, C 12, D and E none",
     "2026": "A1 6, A2 6, B1 8, B2 8, B3 10, C 12, D 17, E 17"},
    {"topic": "sentences", "2022": "A 3 per page, B1 5 per page, B2 7 per page, B3 3 paragraphs of 3, C 4 paragraphs "
                                   "of 5", "2026": "A1/A2 3 per page as lines, B1 6 as lines, B2 4 per paragraph, B3 5 "
                                                   "per paragraph, C 7 per paragraph, D/E one idea per paragraph"},
    {"topic": "font size (min pt)", "2022": "A 24, B1 20, B2 18, B3 16 (sans serif), C-E free",
     "2026": "A1/A2 24 (sans serif), B1 18, B2 14, B3 14, C/D/E 12 (sans serif or serif)"},
    {"topic": "pages", "2022": "A 8–24, B1 16–32, B2 24–48, B3 32–48, C-E 'disesuaikan dengan materi'",
     "2026": "A1 max 16, A2 max 24, B1 16–32, B2 24–48, B3 32–64, C/D/E ≥48"},
    {"topic": "illustration share", "2022": "A, B1, B2 picture dominant; B3 balanced or smaller",
     "2026": "A1/A2 very dominant; B1 still dominant; B2 text dominant; B3 towards text dominant"},
    {"topic": "vocabulary counts", "2022": "A 5–20 … E more than 900", "2026": "none (qualitative only)"},
    {"topic": "decodable books", "2022": "defined (buku ramah cerna), no matrix",
     "2026": "own matrix for B1-B3 (at least 75% decodable words, 8–16 / 12–24 / 16–24 pages)"},
]

# ------------------------------------------------------------------ errata and conflicts (F-031)

ERRATA = [  # (doc, page, printed, reason, status)
    ("perkabadan", 45, "Pembaca Mahir €",
     "Tabel 3 row label prints the euro sign for '(E)' (an autocorrect of '(E)'); the other rows print '(A)' to "
     "'(D)'. Kept as printed in spelling_by_class[].label, meant value in label_meant.",
     "resolved: Pembaca Mahir (E)"),
    ("perkabadan", 38, "ineraktif",
     "Struktur Bahasa of D (and E, PDF page 41) lists paragraph forms 'deduktif, induktif, ineraktif, campuran, "
     "naratif'; 'ineraktif' is not a word. Probably 'ineratif' (main idea in the middle), possibly 'interaktif'.",
     "unresolved: kept as printed"),
    ("perkabadan", 4, "Setiap jenjang perbukuan",
     "Pasal 5 says 'jenjang perbukuan' for the levels of Pasal 4 (elsewhere 'jenjang pembaca' / 'perjenjangan "
     "buku'). The meaning is clear from the reference to Pasal 4. Read on the page image.",
     "resolved: the levels of Pasal 4"),
    ("perkabadan", 43, "terutama pada jenjang pembaca dini, pembaca awal, dan pembaca madya",
     "F.1 Diksi lists Dini, Awal and Madya and skips Semenjana, which lies between Awal and Madya.",
     "unresolved: kept as printed"),
    ("perkabadan", 39, "adalah untuk usia lebih dari 16 tahun",
     "Age gap in 2022: D is 13–15 tahun, E 'lebih dari 16 tahun', so age 16 falls in no level (closed in 2026: D "
     "12–15, E 15 tahun ke atas). All ages are approximate.",
     "unresolved: kept as printed"),
    ("perkabadan", 19, "Terdapat 5–20 kosakata yang sering digunakan.",
     "Vocabulary ranges leave gaps between 2022 levels (A 5–20, B1 25–40, B2 50–100, B3 100–200, C more than 300, D "
     "more than 600, E more than 900) and change unit ('kosakata' for A and B1, 'kata' from B2).",
     "unresolved: kept as printed"),
    ("perkabadan", 45, "a. Kata dasar dan kata bentukan b. Kata umum dan kata khusus",
     "Tabel 3: Jenis Kata of Madya (D) has no 'c. Kelompok kata (frasa)', which C and E both have.",
     "unresolved: kept as printed"),
    ("perkabadan", 47, "H. Penutup",
     "Lampiran page 43 (PDF page 47) has no printed page number.", "resolved: cosmetic"),
    ("k225", 15, "menggunakan maksimal 6 kalimat dalam 1 yang disusun sebagai baris",
     "B1 Format Teks b: the unit after 'dalam 1' is missing (A1 and A2 print 'dalam 1 halaman').",
     "unresolved: probably '1 halaman' (stored as sentences_per_page_max 6)"),
    ("k225", 23, "buku berbab), buku multiteks",
     "B3 Bentuk b prints a closing parenthesis without an opening one (read on the page image).",
     "resolved: cosmetic"),
    ("k225", 70, "lebih dari lima kata",
     "Teknik Lima Jari: the text says a book is too hard with 'lebih dari lima' unreadable words (6 or more), the "
     "interpretation list says '≥5 jari' (5 or more); with 2–4 'tepat', 5 fingers is 'terlalu sulit' only by the "
     "list.", "unresolved: the list (≥5) is stored as the rule"),
    ("k225", 13, "Peruntukan usia: 6–8 tahun.",
     "Ages overlap at the borders in 2026 (A1 0–3 / A2 3–7, A2 3–7 / B1 6–8, B1 6–8 / B2 7–9, B2 7–9 / B3 8–11, B3 "
     "8–11 / C 10–13, C 10–13 / D 12–15, D 12–15 / E 15+): an age fits up to two levels.",
     "kept: ages are predictive only (use.age_is_predictive)"),
]

CONFLICTS = [
    {"topic": "two acts on the same subject",
     "values": "Perkabadan BSKAP 030/P/2022 (A-E) and Kepmendikdasmen 225/2026 (A1-E): the newer act does not revoke "
               "the older; SIBI lists both as valid.",
     "kept": "225/2026 as the current scheme (levels); 030/P/2022 under previous, for books printed with its "
             "symbols"},
    {"topic": "B symbol colour",
     "values": "2022: one colour for B (C25 M100 Y0 K0); 2026: B1 C60 M100 Y0 K0, B2 and B3 C50 M70 Y0 K0 (all "
               "'ungu')", "kept": "per level as printed"},
    {"topic": "2022 definitions of the levels and terms",
     "values": "Pasal 1 and Lampiran B word several terms differently (A: 'yang memerlukan Perancah ... untuk "
               "mendampingi anak membaca' / 'belum mampu membaca sehingga memerlukan perancah'; B: Lampiran B adds "
               "'paragraf sederhana'; C: 'paragraf' / 'paragraf-paragraf'; E, Perancah, Buku Berjenjang).",
     "kept": "both wordings (previous.terms[].pasal_1 and .lampiran)"},
    {"topic": "2022 kalimat majemuk setara at B1",
     "values": "Matrix B1: 'kalimat majemuk setara'; Tabel 3 (Pembaca Awal): 'Kalimat majemuk setara pada jenjang "
               "B2'.", "kept": "both as printed"},
    {"topic": "2022 label colours",
     "values": "Tabel 4 prints CMYK 'Standar Warna'; the embedded pictures use other colours (B #8c52ff, E #ffde59).",
     "kept": "the printed CMYK; picture colours under previous.label.observed_in_pdf_images"},
    {"topic": "which books carry the symbol (2022)",
     "values": "030/P/2022 Pasal 5: every published book; Permendikbudristek 22/2022: front cover 'logo perjenjangan "
               "buku (untuk buku pendidikan)'.",
     "kept": "both; older, imported and many general books have no symbol"},
]

# ------------------------------------------------------------------ checks


def norm(s):
    return re.sub(r"[^a-z0-9€→≥]", "", s.lower())


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def locate(src, cache, key):
    d = DOCS[key]
    path = os.path.join(src, d["file"]) if d["kept"] else os.path.join(cache, d["file"])
    if not os.path.exists(path):
        if d["kept"]:
            sys.exit(f"missing {path}")
        os.makedirs(cache, exist_ok=True)
        print(f"downloading {d['file']} …", file=sys.stderr)
        subprocess.run(["curl", "-sSfL", "--retry", "3", "-m", "600", "-o", path + ".part", d["url"]], check=True)
        os.replace(path + ".part", path)
    got = sha256(path)
    if got != d["sha256"]:
        sys.exit(f"{path}: SHA-256 {got} differs from the pinned {d['sha256']} (the file changed?)")
    return path


def pages_of(path, raw=True):
    args = ["pdftotext"] + (["-raw"] if raw else []) + [path, "-"]
    out = subprocess.run(args, capture_output=True, text=True, check=True).stdout
    # drop the printed page numbers ("- 14 -") so text runs across pages
    return [re.sub(r"(?m)^\s*-\s*\d+\s*-\s*$", "", p) for p in out.split("\f")]


def found(unit, pages, text, fix=None):
    def n(s):
        if fix:
            for a, b in fix:
                s = s.replace(a, b)
        return norm(s)
    u = norm(unit)
    if not u:
        return False
    body = [n(text[p - 1]) for p in pages]
    if u in "".join(body):
        return True
    words = unit.split()
    for i in range(len(pages) - 1):
        for k_ in range(1, len(words)):
            a, b = norm(" ".join(words[:k_])), norm(" ".join(words[k_:]))
            if a in body[i] and b in body[i + 1]:
                return True
    return False


def fuzzy(unit, pages, text, need=0.9):
    """OCR text: the unit's letters and digits must match, in order, for at least `need` of its length within one
    stretch of the pages' text no longer than 1.3 times the unit (anchored on the longest common block)."""
    u = norm(unit)
    body = "".join(norm(text[p - 1]) for p in pages)
    if u in body:
        return True
    sm = difflib.SequenceMatcher(None, body, u, autojunk=False)
    m = sm.find_longest_match(0, len(body), 0, len(u))
    start = max(0, m.a - m.b - 10)
    win = body[start:start + int(len(u) * 1.3) + 20]
    got = sum(b.size for b in difflib.SequenceMatcher(None, win, u, autojunk=False).get_matching_blocks())
    return got / len(u) >= need


def check(paths, data):
    text = {k_: pages_of(p, raw=(k_ != "k225")) for k_, p in paths.items()}
    bad = []
    for doc, pages, unit, mode in CHECKS:
        if mode == "fuzzy":
            ok = fuzzy(unit, pages, text[doc])
        else:
            ok = found(unit, pages, text[doc], P22_OCR if mode == "ocr" else None)
        if not ok:
            hit = [i + 1 for i, p in enumerate(text[doc]) if norm(unit)[:40] in norm(p)]
            bad.append(f"{doc} p. {pages} (start found on {hit}): {unit}")
    # the fuzzy check must reject text that is not there
    if fuzzy("Buku ini bercerita tentang kapal nelayan yang berlayar ke pulau seberang pada malam hari.",
             [7, 8, 9], text["k225"]):
        bad.append("fuzzy check accepts text that is not in the PDF")
    for p in (4, 49):
        if norm(text["perkabadan"][p - 1]):
            bad.append(f"PDF page {p} now has a text layer: check the units read from its image")
    vals = re.findall(r"([CMYK])\s*=\s*(\d+)", text["perkabadan"][44] + text["perkabadan"][45])
    got = [tuple(int(v) for _, v in vals[i:i + 4]) for i in range(0, len(vals), 4)]
    if got != [CMYK[c] for c in "ABCDE"] or [k_ for k_, _ in vals] != list("CMYK") * 5:
        bad.append(f"Tabel 4 CMYK differs: {got}")
    blob = norm(json.dumps(data, ensure_ascii=False))
    for doc, p, printed, why, st in ERRATA:
        if norm(printed) not in blob:
            bad.append(f"erratum not in the data: {printed}")
        image = (doc, p) in (("perkabadan", 4), ("k225", 23))
        if not image and not (fuzzy(printed, [p], text[doc]) if doc == "k225" else found(printed, [p], text[doc])):
            bad.append(f"erratum not on {doc} PDF page {p}: {printed}")
    if bad:
        for b in bad:
            print("not in the PDF:", b[:220])
        sys.exit(1)


def levels_2022():
    out = []
    for lv in LEVELS:
        e = dict(lv)
        cls = lv["class"]
        e["label"] = f"{lv['name']} {lv['code']}"
        e["symbol"] = dict(lv["symbol"], cmyk=dict(zip("cmyk", CMYK[cls])), observed_fill=OBSERVED[cls][0],
                           observed_letter=OBSERVED[cls][1], placement=PLACEMENT)
        e["school_grades"] = None
        out.append(e)
    return out


def main(src, out_dir, cache):
    paths = {k_: locate(src, cache, k_) for k_ in DOCS}
    lv26 = levels_2026()
    for lv in lv26:
        lv["english_2022"] = ENGLISH_2022[lv["class"]]
    data = {
        "name": "Pedoman Perjenjangan Buku",
        "current": "Kepmendikdasmen 225/2026",
        "levels_order": [lv["code"] for lv in lv26],
        "regulation": REG225,
        "buku_berjenjang": BUKU_BERJENJANG,
        "levels": lv26,
        "limits_note": "Numbers parsed from the printed Format Teks items (the printed text is the source; null "
                       "where none is printed). Ages are predictive: the guideline asks to choose by an initial "
                       "reading assessment, not age (use).",
        "not_transcribed": NOT_TRANSCRIBED_2026,
        "school_grades": None,
        "dekode": DEKODE,
        "use": USE_2026,
        "assessment": ASSESS_2026,
        "mapping_2022": MAPPING,
        "differences_2022_2026": DIFFERENCES,
        "previous": {
            "regulation": REGULATION,
            "terms": terms(),
            "reader_classes": CLASSES,
            "levels_order": [lv["code"] for lv in LEVELS],
            "levels": levels_2022(),
            "limits_note": LIMITS_NOTE,
            "school_grades": SCHOOL_GRADES,
            "language": LANGUAGE,
            "label": LABEL,
            "assessment": ASSESSMENT,
            "parent_act": {"doc": "p22", "passages": PARENT},
        },
        "status": STATUS,
        "documents": {k_: {x: v for x, v in d.items() if x != "kept"} | {"kept_in_sources": d["kept"]}
                      for k_, d in DOCS.items()},
        "errata": [{"doc": d, "page": p, "printed": x, "reason": w, "status": s} for d, p, x, w, s in ERRATA],
        "conflicts": CONFLICTS,
        "read_from_images": [{"doc": d, "page": p, "text": x} for d, p, x in IMAGE],
    }
    check(paths, data)
    os.makedirs(os.path.join(out_dir, "jenjang-buku"), exist_ok=True)
    with open(os.path.join(out_dir, "jenjang-buku", "jenjang-buku.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"jenjang-buku: {len(lv26)} levels (2026), {len(LEVELS)} levels (2022), {len(DIFFERENCES)} differences, "
          f"{len(ERRATA)} errata, {len(CONFLICTS)} conflicts; {len(CHECKS)} units checked against the PDFs, "
          f"{len(IMAGE)} read on images")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
