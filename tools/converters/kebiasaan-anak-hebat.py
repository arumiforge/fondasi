#!/usr/bin/env python3
"""Build the data set `kebiasaan-anak-hebat` (ADM-17): Gerakan Tujuh Kebiasaan Anak Indonesia Hebat (7 KAIH).

Sources (sources/kebiasaan-anak-hebat/SOURCE.txt):
  - SEB Mendikdasmen 1/2025, Mendagri 800.2.1/225/SJ, Menag 1/2025 (2025-01-16), Penguatan Pendidikan Karakter
    melalui Pembiasaan di Satuan Pendidikan: launches the seven habits, the approach, Pagi Ceria, monitoring and
    reporting by regional governments. Scanned PDF with an OCR layer; kept in sources/.
  - The six Buku Panduan Penerapan Gerakan 7 KAIH (Kemendikdasmen, Sekretaris Jenderal, Maret 2025): PAUD, SD, SMP,
    SMA/SMK, SLB and Orang Tua/Wali. Clean text layer; 11-19 MB each, so only their URL and SHA-256 are kept: the
    converter downloads them into CACHE_DIR when missing and refuses a file whose SHA-256 differs.
  - The official templates folder (bit.ly/template7kaih, linked from every guide): the Catatan Harian PDFs and the
    Rekapitulasi Catatan Harian Kelas (RCHK) workbook. RCHK facts were read from its .xlsx with openpyxl and are
    transcribed below; the archive is pinned by SHA-256 only (it is not needed to build).

Everything is transcribed below as printed, with the document and PDF page of every unit. Every unit from a text
layer is checked against that page (letters and digits, or the exact text for definitions); units printed only as
images (the forms in the Lampiran, the sleep table outside the SMP guide, one word of the flowchart) are marked and
listed in the data. The SEB is checked against its OCR layer, because the scan's
OCR has errors ("lndonesia", "22s"): those are corrected by an explicit list (SEB_OCR, each checked on the page image) before
the same strict check. Printing errors are kept and listed in
`errata`; conflicts between documents are kept side by side in `conflicts`.

  python3 -I tools/converters/kebiasaan-anak-hebat.py sources/kebiasaan-anak-hebat data CACHE_DIR
"""
import hashlib
import json
import os
import re
import subprocess
import sys

# ------------------------------------------------------------------ documents

GUIDE_URL = "https://cerdasberkarakter.kemendikdasmen.go.id/wp-content/uploads/2025/07/"
DOCS = {
    "seb": {
        "title": "Surat Edaran Bersama Menteri Pendidikan Dasar dan Menengah, Menteri Dalam Negeri, dan Menteri "
                 "Agama tentang Penguatan Pendidikan Karakter melalui Pembiasaan di Satuan Pendidikan",
        "numbers": [{"issuer": "Menteri Pendidikan Dasar dan Menengah", "number": "1 Tahun 2025"},
                    {"issuer": "Menteri Dalam Negeri", "number": "800.2.1/225/SJ"},
                    {"issuer": "Menteri Agama", "number": "1 Tahun 2025"}],
        "date": "2025-01-16", "date_printed": "Ditetapkan di Jakarta pada tanggal 16 Januari 2025",
        "file": "SEB_1_Tahun_2025_Penguatan_Pendidikan_Karakter_melalui_Pembiasaan_di_Satuan_Pendidikan.pdf",
        "url": "https://cerdasberkarakter.kemendikdasmen.go.id/wp-content/uploads/2026/08/SEB-No.-1-Tahun-2025-PPKPSP.pdf",
        "mirrors": ["https://www.kemendikdasmen.go.id/download/file/1393"],
        "sha256": "bfa4626a6723ccf43d6296f288204a931a2978de314b54b35b053ac9c925974a", "bytes": 324539, "pages": 5,
        "kept": True, "text": "scan with OCR layer (read on the page images)",
    },
    "paud": {
        "title": "Panduan Penerapan Gerakan Tujuh Kebiasaan Anak Indonesia Hebat untuk Guru dan Satuan Pendidikan "
                 "Jenjang Pendidikan Anak Usia Dini",
        "date": None, "date_printed": "Maret 2025 (Kata Pengantar, Sekretaris Jenderal)",
        "file": "BUKU-PANDUAN-JENJANG-PAUD-7KAIH.pdf", "url": GUIDE_URL + "BUKU-PANDUAN-JENJANG-PAUD-7KAIH.pdf",
        "sha256": "5e5c64cfd0adb5227019c0d3475c4f9c835091328815b4d6425f305db545118d", "bytes": 11477331, "pages": 86,
        "kept": False, "text": "text layer",
    },
    "sd": {
        "title": "Panduan Penerapan Gerakan Tujuh Kebiasaan Anak Indonesia Hebat untuk Guru dan Satuan Pendidikan "
                 "pada Pendidikan Sekolah Dasar",
        "date": None, "date_printed": "Maret 2025 (Kata Pengantar, Sekretaris Jenderal)",
        "file": "BUKU-PANDUAN-PENERAPAN-GERAKAN-7KAIH-JENJANG-SD.pdf",
        "url": GUIDE_URL + "BUKU-PANDUAN-PENERAPAN-GERAKAN-7KAIH-JENJANG-SD.pdf",
        "sha256": "35e5841eddf81c2eec9392f38b85652bacb774ee85ddc474d27f015fdda80eab", "bytes": 12872171, "pages": 89,
        "kept": False, "text": "text layer",
    },
    "smp": {
        "title": "Panduan Penerapan Gerakan Tujuh Kebiasaan Anak Indonesia Hebat untuk Guru dan Satuan Pendidikan "
                 "pada Sekolah Menengah Pertama",
        "date": None, "date_printed": "Maret 2025 (Kata Pengantar, Sekretaris Jenderal)",
        "file": "BUKU-PANDUAN-PENERAPAN-GERAKAN-7KAIH-JENJANG-SMP.pdf",
        "url": GUIDE_URL + "BUKU-PANDUAN-PENERAPAN-GERAKAN-7KAIH-JENJANG-SMP.pdf",
        "sha256": "db4f53dc2bc38d816fecf90cb6a951f82ad9bd7663c8656cc900356f31aa2340", "bytes": 11062625, "pages": 87,
        "kept": False, "text": "text layer",
    },
    "sma": {
        "title": "Panduan Penerapan Gerakan Tujuh Kebiasaan Anak Indonesia Hebat untuk Guru dan Satuan Pendidikan "
                 "pada Sekolah Menengah Atas/Kejuruan",
        "date": None, "date_printed": "Maret 2025 (Kata Pengantar, Sekretaris Jenderal)",
        "file": "BUKU-PANDUAN-PENERAPAN-GERAKAN-7KAIH-JENJANG-SMA.pdf",
        "url": GUIDE_URL + "BUKU-PANDUAN-PENERAPAN-GERAKAN-7KAIH-JENJANG-SMA.pdf",
        "sha256": "3487cc6168410ead88df6302932406abd94a251c15a0bd33385044f0554daf74", "bytes": 12408217, "pages": 88,
        "kept": False, "text": "text layer",
    },
    "slb": {
        "title": "Panduan Penerapan Gerakan Tujuh Kebiasaan Anak Indonesia Hebat untuk Guru, Orang tua, dan Satuan "
                 "Pendidikan pada Sekolah Luar Biasa",
        "date": None, "date_printed": "Maret 2025 (Kata Pengantar, Sekretaris Jenderal)",
        "file": "BUKU-PANDUAN-PENERAPAN-GERAKAN-7KAIH-SLB.pdf",
        "url": "https://drive.usercontent.google.com/download?id=1BFGZ4MGKP_AhWYHt5FGpSOld_L_pRUOS&export=download&confirm=t",
        "url_published": "https://s.id/panduan7kaih_SLB (linked from the official page; Google Drive file "
                         "1BFGZ4MGKP_AhWYHt5FGpSOld_L_pRUOS)",
        "sha256": "2f1f6544c16054ddd3d65bd3d6dc7d2f3d13640961f4707314c0a945baf1e0fe", "bytes": 19097091, "pages": 112,
        "kept": False, "text": "text layer",
    },
    "ortu": {
        "title": "Panduan Penerapan Gerakan Tujuh Kebiasaan Anak Indonesia Hebat untuk Orang Tua/Wali",
        "date": None, "date_printed": "Maret 2025 (Kata Pengantar, Sekretaris Jenderal)",
        "file": "BUKU-PANDUAN-PENERAPAN-GERAKAN-7KAIH-UNTUK-ORANG-TUA.pdf",
        "url": GUIDE_URL + "BUKU-PANDUAN-PENERAPAN-GERAKAN-7KAIH-UNTUK-ORANG-TUA.pdf",
        "sha256": "d9c519ce56d2c1a484c2c36d877fd353287654b69f1a7eff199ffdd4d7acc20f", "bytes": 12456423, "pages": 84,
        "kept": False, "text": "text layer",
    },
}
# Official templates folder (https://bit.ly/template7kaih -> Google Drive folder 1TCxL5egwEXvzl8tzN9YRJlmA1Tu5QK-M).
TEMPLATES = [
    {"name": "1. PAUD - Template 7 KAIH.pdf", "drive_id": "1LuKsjBpQJXzVxUqwUS0kouCheOl0LnYB",
     "sha256": "fec3e2e2bd8500de55152c2a307c98d4a0194451020f08e3a2a11d0017222457", "bytes": 8064882,
     "content": "Catatan Harian (form A) and Lembar Refleksi Orang Tua, 2 A4 landscape pages"},
    {"name": "2. SD (kelas 1-4) - Template 7 KAIH.pdf", "drive_id": "16ueuk6ckpYTAUC3ZERqoqeKVeAqLaeBW",
     "sha256": "fec3e2e2bd8500de55152c2a307c98d4a0194451020f08e3a2a11d0017222457", "bytes": 8064882,
     "content": "same file as the PAUD template"},
    {"name": "3. SD (kelas 5-6) - Template 7 KAIH .pdf", "drive_id": "1uGsjb8yoB9l9GEnFtXBc_yIML4MUDS1F",
     "sha256": "3d4e655db1748513fd371eeae9aecc8f85f186105506c0b209c59db5675af6e9", "bytes": 7695848,
     "content": "Catatan Harian (form B) and Lembar Refleksi Orang Tua, 2 A4 landscape pages"},
    {"name": "4. SMP - Template 7 KAIH.pdf", "drive_id": "1nGt9IijYfuYRuZNIRCPaOVcBjZeforam",
     "sha256": "3d4e655db1748513fd371eeae9aecc8f85f186105506c0b209c59db5675af6e9", "bytes": 7695848,
     "content": "same file as the SD (kelas 5-6) template"},
    {"name": "5. SMA & SMK - Template 7 KAIH.pdf", "drive_id": "1kaVdlNCRdpq19MouCsz1YE7f-neY-cb5",
     "sha256": "3d4e655db1748513fd371eeae9aecc8f85f186105506c0b209c59db5675af6e9", "bytes": 7695848,
     "content": "same file as the SD (kelas 5-6) template"},
    {"name": "Rekapitulasi Catatan Harian Kelas (RCHK) Rombel.rar", "drive_id": "1kQbLpUEco-hZCLHZJBR8q2hN36Qd7HHH",
     "sha256": "07b4411d119e0b51f40c33b28423d4da7fa0e6b0a4e5989005a2b16a99181fb7", "bytes": 8292243,
     "content": "RCHK workbook in three forms (with macros .xlsm, without macros .xlsx, print version .xlsx), "
                "flowchart, and 'Panduan Rekapitulasi Catatan Harian Kelas (RCHK).pdf' (Pusat Penguatan Karakter); "
                "workbook 'Versi 0.9', file dates 2025-02-21 (created) to 2025-11-13 (modified)"},
]
TEMPLATES_FOLDER = {"url": "https://bit.ly/template7kaih",
                    "resolves_to": "https://drive.google.com/drive/folders/1TCxL5egwEXvzl8tzN9YRJlmA1Tu5QK-M",
                    "listed": "2026-11-29"}
# The ministry's published copies are drafts. A signed final text is still needed for R-21.
NOT_RETRIEVED = [{
    "title": "Surat Edaran Sekretaris Jenderal Nomor 14 Tahun 2025 tentang Optimalisasi Pelaksanaan Gerakan Tujuh "
             "Kebiasaan Anak Indonesia Hebat di Satuan Pendidikan",
    "url": "https://jdih.kemendikdasmen.go.id/sjdih/siperpu/dokumen/salinan/SE_SESJEN_No_14_Tahun_2025_tentang_"
           "Optimalisasi_Pelaksanaan_Gerakan_Tujuh_Kebiasaan_Anak_Indonesia_Hebat_di_Satuan_Pendidikan.pdf",
    "url_published": "https://s.id/se_optimalisasi7kaih",
    "announced": "2025-09-12 (ministry press release on cerdasberkarakter.kemendikdasmen.go.id)",
    "status": "signed final copy pending; official downloads are marked DRAFT and excluded from the rules",
}]

LEVEL_DOCS = ["paud", "sd", "smp", "sma", "slb", "ortu"]
CHECKS = []   # (doc, pages, text, mode): mode "norm" letters/digits, "exact" text, "ocr" for the SEB scan (OCR errors corrected first)
IMAGE = []    # (doc, page, text): read on the page image (no text layer)


def t(doc, pages, text, mode="norm"):
    CHECKS.append((doc, pages if isinstance(pages, (list, tuple)) else [pages], text, mode))
    return text


def img(doc, page, text):
    IMAGE.append((doc, page, text))
    return text


def ref(doc, *pages):
    return {"doc": doc, "pages": list(pages)}


# ------------------------------------------------------------------ SEB 1/2025

S = "seb"
SEB = {
    "doc": "seb",
    "title": t(S, 1, "Penguatan Pendidikan Karakter melalui Pembiasaan di Satuan Pendidikan", "ocr"),
    "signed": "2025-01-16",
    "addressed_to": [t(S, 1, "Gubernur", "ocr"), t(S, 1, "Bupati/Wali Kota", "ocr"),
                     # the OCR layer splits this line around item 4
                     t(S, 1, "Kepala Kantor Wilayah", "ocr") + " " + t(S, 1, "Kementerian Agama Provinsi", "ocr"),
                     t(S, 1, "Kepala Kantor Kementerian Agama Kabupaten/Kota", "ocr")],
    "delapan_karakter_utama": t(S, 1, "religius, bermoral, sehat, cerdas dan kreatif, kerja keras, disiplin dan "
                                      "tertib, mandiri, serta bermanfaat", "ocr"),
    "catur_pusat_pendidikan": t(S, 3, "satuan pendidikan, keluarga, masyarakat, dan media", "ocr"),
    "who_encourages": t(S, 3, "pendidik, tenaga kependidikan, dan orang tua/wali mendorong pembiasaan kepada "
                              "peserta didik", "ocr"),
    "habits_printed": [t(S, 3, x, "ocr") for x in ("bangun pagi", "beribadah", "berolahraga",
                                                      "makan sehat dan bergizi", "gemar belajar", "bermasyarakat",
                                                      "tidur cepat")],
    "approach": t(S, 3, "pelaksanaan Gerakan Tujuh Kebiasaan Anak Indonesia Hebat harus dilakukan dengan pendekatan "
                        "pembiasaan yang penuh kesadaran, bermakna, dan menggembirakan", "ocr"),
    "pagi_ceria": {
        "rule": t(S, 3, "satuan pendidikan melaksanakan kegiatan pertemuan Pagi Ceria sebelum memulai pembelajaran",
                  "ocr"),
        "activities": [
            t(S, 3, "melaksanakan senam pagi Anak Indonesia Hebat minimal dua kali dalam seminggu", "ocr"),
            t(S, 3, "menyanyikan lagu Indonesia Raya", "ocr"),
            t(S, 3, "berdoa bersama sesuai keyakinan masing-masing", "ocr"),
        ],
    },
    "regional_monitoring": t(S, 4, "melakukan pemantauan dan evaluasi pelaksanaan pembelajaran pendidikan karakter "
                                   "melalui Gerakan Tujuh Kebiasaan Anak Indonesia Hebat dan penerapan tata kelola "
                                   "pendidikan yang bersih dan baik yang dilaksanakan di satuan pendidikan paling "
                                   "sedikit 1 (satu) kali dalam setahun", "ocr"),
    "regional_monitoring_by": t(S, 4, "Gubernur dan Bupati/Wali Kota melalui Perangkat Daerah bidang Pendidikan serta "
                                      "Kementerian Agama melalui Kantor Wilayah Kementerian Agama Provinsi dan Kantor "
                                      "Kementerian Agama Kabupaten/Kota", "ocr"),
    "reporting": [
        {"from": "Bupati/Wali Kota", "to": "Gubernur", "copy": ["Kepala Kantor Kementerian Agama Kabupaten/Kota"]},
        {"from": "Gubernur", "to": "Menteri Dalam Negeri", "via": "Direktur Jenderal Bina Pembangunan Daerah",
         "copy": ["Kantor Wilayah Kementerian Agama Provinsi"]},
        {"from": "Gubernur", "to": "Menteri Pendidikan Dasar dan Menengah", "via": "Pusat Penguatan Karakter",
         "copy": ["Kantor Wilayah Kementerian Agama Provinsi"]},
        {"from": "Kepala Kantor Kementerian Agama Kabupaten/Kota", "to": "Kepala Kantor Wilayah Kementerian Agama",
         "copy": ["Bupati/Wali Kota"]},
        {"from": "Kepala Kantor Wilayah Kementerian Agama", "to": "Menteri Agama",
         "via": "Direktur Jenderal yang membidangi pendidikan atau Sekretaris Jenderal sesuai dengan kewenangannya",
         "copy": ["Gubernur", "Menteri Dalam Negeri", "Menteri Pendidikan Dasar dan Menengah"]},
    ],
    "reporting_printed": t(S, 4, "Melaporkan pelaksanaan kegiatan Surat Edaran Bersama secara berjenjang", "ocr"),
    "basis_regulations": [t(S, 2, "Peraturan Presiden Nomor 87 Tahun 2017 tentang Penguatan Pendidikan Karakter",
                            "ocr"),
                          t(S, 2, "Peraturan Menteri Pendidikan dan Kebudayaan Nomor 20 Tahun 2018 tentang Penguatan "
                                  "Pendidikan Karakter pada Satuan Pendidikan Formal", "ocr"),
                          t(S, 2, "Peraturan Menteri Agama Nomor 2 Tahun 2020 tentang Penyelenggaraan Penguatan "
                                  "Pendidikan Karakter", "ocr")],
}
for r in SEB["reporting"]:
    for v in [r["from"], r["to"], r.get("via", "")] + r.get("copy", []):
        t(S, [4, 5], v, "ocr")

# ------------------------------------------------------------------ the seven habits

LAUNCH = {"date": "2024-12-27",
          "printed": t("sd", [14, 15], "Kementerian Pendidikan Dasar dan Menengah meluncurkan Gerakan Tujuh Kebiasaan "
                                       "Anak Indonesia Hebat pada 27 Desember 2024"),
          "source": ref("sd", 15)}

# Definition pages per document (PDF page), in habit order.
DEF_PAGES = {"paud": [20, 28, 36, 43, 50, 58, 65], "sd": [20, 27, 34, 42, 50, 58, 65],
             "smp": [20, 27, 34, 41, 49, 58, 66], "sma": [20, 28, 36, 43, 51, 60, 67],
             "slb": [22, 33, 44, 55, 68, 78, 89], "ortu": [20, 26, 33, 40, 47, 53, 60]}
SUMMARY_PAGE = {"paud": 15, "sd": 15, "smp": 15, "sma": 15, "slb": 17, "ortu": 15}

BERMASY_A = ("Bermasyarakat adalah kebiasaan individu yang saling berinteraksi, bekerja sama, dan berperan sosial "
             "serta terlibat dalam kegiatan sosial, budaya, atau lingkungan untuk menciptakan kehidupan yang harmonis "
             "dan saling mendukung.")
BERMASY_B = ("Bermasyarakat adalah hidup berdampingan dalam suatu kelompok atau komunitas, di mana individu saling "
             "berinteraksi, bekerja sama, dan berperan sosial untuk menciptakan kehidupan yang harmonis dan saling "
             "mendukung.")
HABITS = [
    ("bangun_pagi", "Bangun Pagi", "Menanamkan kedisiplinan dan kesiapan menghadapi hari.", [
        ("Bangun pagi adalah aktivitas seseorang untuk bangun dari tidur pada waktu pagi hari, biasanya antara pukul "
         "04.00 hingga 06.00.", LEVEL_DOCS)]),
    ("beribadah", "Beribadah", "Membentuk pribadi yang memiliki nilai spiritual kuat.", [
        ("Beribadah adalah bentuk pengabdian, penghormatan, dan ketaatan seseorang kepada Tuhan sesuai dengan ajaran "
         "agama atau kepercayaan yang dianutnya.", ["paud", "sd", "smp", "sma", "slb"]),
        ("Beribadah adalah bentuk pengabdian, penghormatan, dan ketaatan seseorang kepada Tuhan sesuai dengan ajaran "
         "agama atau keyakinan yang dianutnya.", ["ortu"])]),
    ("berolahraga", "Berolahraga", "Mendorong kebugaran fisik dan kesehatan mental.", [
        ("Berolahraga adalah aktivitas fisik yang dilakukan untuk meningkatkan kebugaran tubuh, menjaga kesehatan, "
         "dan meningkatkan kualitas hidup.", LEVEL_DOCS)]),
    ("makan_sehat_dan_bergizi", "Makan Sehat dan Bergizi", "Menunjang pertumbuhan dan kecerdasan.", [
        ("Makan sehat dan bergizi adalah pola makan teratur dengan mengkonsumsi makanan yang mengandung nutrisi "
         "lengkap dan seimbang untuk memenuhi kebutuhan tubuh, sehingga mendukung kesehatan fisik dan mental.",
         ["paud", "sd", "smp", "sma", "slb"]),
        ("Makan sehat dan bergizi adalah pola makan teratur dengan mengonsumsi makanan yang mengandung nutrisi "
         "lengkap dan seimbang untuk memenuhi kebutuhan tubuh, sehingga mendukung kesehatan fisik dan mental.",
         ["ortu"])]),
    ("gemar_belajar", "Gemar Belajar", "Menumbuhkan rasa ingin tahu dan kreativitas.", [
        ("Gemar belajar adalah kebiasaan atau sikap seseorang untuk terus menambah pengetahuan, keterampilan, atau "
         "wawasan baru dengan rasa senang, antusias, dan berkeinginan kuat.", LEVEL_DOCS)]),
    ("bermasyarakat", "Bermasyarakat", "Mengajarkan kepedulian dan tanggung jawab sosial.", [
        (BERMASY_A, ["paud", "smp", "ortu"]), (BERMASY_B, ["sd", "sma", "slb"])]),
    ("tidur_cepat", "Tidur Cepat", "Memastikan kualitas istirahat yang baik.", [
        ("Tidur cepat merupakan kebiasaan tidur tepat waktu secara teratur dan tidak larut malam, yang disesuaikan "
         "dengan kebutuhan ideal waktu tidur anak, agar dapat bangun pagi.", ["paud", "smp"]),
        ("Tidur cepat merupakan kebiasaan tidur tepat waktu secara teratur dan tidak larut malam, yang disesuaikan "
         "dengan kebutuhan ideal waktu tidur anak agar dapat bangun pagi.", ["sd", "sma", "slb", "ortu"])]),
]
# Labels in the teacher's monthly form (Lampiran) and in the RCHK workbook where they differ from the habit names.
RECAP_LABEL = {"beribadah": "Taat Beribadah", "bermasyarakat": "Aktif Bermasyarakat"}
RCHK_LABEL = {"beribadah": "Taat Beribadah", "bermasyarakat": "Aktif Bermasyarakat",
              "makan_sehat_dan_bergizi": "Makan Sehat dan Bergizi"}


PARENT_TIPS = {
    "bangun_pagi": (22, "Membuat Rutinitas Pagi yang Menyenangkan",
                    "Buat rutinitas pagi yang menyenangkan dan libatkan anak dalam persiapannya."),
    "beribadah": (29, "Membiasakan diri untuk beribadah setiap hari",
                  "Beri teladan dengan beribadah secara konsisten setiap hari."),
    "berolahraga": (36, "Menjadwalkan waktu khusus untuk rutin berolahraga",
                    "Sediakan waktu khusus untuk olahraga rutin. Sepakati waktunya bersama anak usia SMP atau SMA/SMK."),
    "makan_sehat_dan_bergizi": (43, "melibatkan dalam proses memasak",
                              "Ajak anak usia SMP atau SMA/SMK memilih menu sehat, berbelanja, dan ikut memasak."),
    "gemar_belajar": (50, "Membacakan cerita secara rutin",
                     "Bacakan cerita secara rutin dan pilih permainan edukatif yang menyenangkan."),
    "bermasyarakat": (57, "Mengajarkan budaya mengantre",
                      "Ajari anak mengantre untuk melatih disiplin dan menghargai orang lain."),
    "tidur_cepat": (63, "sebaiknya 1 jam sebelum tidur",
                    "Biasakan anak berhenti menggunakan gawai sebelum tidur, idealnya satu jam sebelumnya."),
}


def habits():
    out = []
    for i, (key, label, summary, defs) in enumerate(HABITS):
        for d in LEVEL_DOCS:
            t(d, SUMMARY_PAGE[d], f"{label}: {summary}")
        h = {"no": i + 1, "key": key, "label": label, "label_seb": SEB["habits_printed"][i],
             "label_recap": RECAP_LABEL.get(key, label), "summary": summary,
             "summary_source": "Mengapa Kebiasaan? (all six guides, e.g. SD p. 15)",
             "definition": []}
        page, evidence, tip = PARENT_TIPS[key]
        t("ortu", page, evidence)
        h["parent_tip"] = {"text": tip, "source": ref("ortu", page)}
        seen = set()
        for text, docs in defs:
            for d in docs:
                t(d, DEF_PAGES[d][i], text, "exact")
                seen.add(d)
            h["definition"].append({"text": text, "docs": docs,
                                    "pages": {d: DEF_PAGES[d][i] for d in docs}})
        assert seen == set(LEVEL_DOCS), key
        out.append(h)
    out[0]["recommended_time"] = {"from": "04:00", "to": "06:00",
                                  "printed": "biasanya antara pukul 04.00 hingga 06.00",
                                  "source": "definition in all six guides"}
    out[0]["journal_time_field"] = {"printed": img("sd", 82, "Silakan isi waktu anak bangun pagi. Contoh: 05:30"),
                                    "printed_student": img("sd", 84, "Silakan isi waktu kamu bangun pagi. Contoh: 05:30"),
                                    "example": "05:30"}
    out[6]["recommended_time"] = {"printed": "disesuaikan dengan kebutuhan ideal waktu tidur anak",
                                  "see": "sleep_need_by_age"}
    out[6]["journal_time_field"] = {"printed": img("sd", 83, "Silakan isi waktu anak tidur. Contoh: 20:30"),
                                    "printed_student": img("sd", 85, "Silakan isi waktu kamu tidur. Contoh: 20:30"),
                                    "example": "20:30"}
    return out


# ------------------------------------------------------------------ reference values printed in "Hal Penting"

SLEEP = {
    "title": "Kebutuhan Tidur Sesuai Usia",
    "cited_as": t("sd", 72, "“Kebutuhan Tidur Sesuai Usia” dari Kementerian Kesehatan"),
    "source": {"doc": "smp", "page": 74, "note": "text layer in the SMP guide only; the same table is an image in "
               "PAUD p. 73, SD p. 73, SMA p. 75, SLB p. 99 and Orang Tua/Wali (read on the images, identical)"},
    "groups": [
        # age_from/age_to/unit as printed; hours as the printed headline
        {"age": "0-1 Bulan", "age_from": 0, "age_to": 1, "unit": "bulan", "hours": "18 Jam", "hours_min": 18,
         "hours_max": 18, "text": "Bayi yang usianya baru mencapai 2 bulan, umumnya membutuhkan tidur 14-18 jam "
                                  "setiap hari."},
        {"age": "1-18 Bulan", "age_from": 1, "age_to": 18, "unit": "bulan", "hours": "12-14 Jam", "hours_min": 12,
         "hours_max": 14, "text": "Pada usia ini, bayi membutuhkan waktu tidur 12-14 jam setiap hari termasuk tidur "
                                  "siang."},
        {"age": "2-6 Tahun", "age_from": 2, "age_to": 6, "unit": "tahun", "hours": "11-13 Jam", "hours_min": 11,
         "hours_max": 13, "text": "11-13 jam, termasuk tidur siang."},
        {"age": "6-12 Tahun", "age_from": 6, "age_to": 12, "unit": "tahun", "hours": "10 Jam", "hours_min": 10,
         "hours_max": 10, "text": "Anak usia ini membutuhkan waktu tidur 10 jam."},
        {"age": "12-18 Tahun", "age_from": 12, "age_to": 18, "unit": "tahun", "hours": "8-9 Jam", "hours_min": 8,
         "hours_max": 9, "text": "Menjelang remaja, kebutuhan tidur yang sehat adalah 8-9 jam."},
        {"age": "18 Tahun ke Atas", "age_from": 18, "age_to": None, "unit": "tahun", "hours": "7-8 Jam",
         "hours_min": 7, "hours_max": 8, "text": "Orang Dewasa membutuhkan waktu tidur 7 - 8 jam setiap hari."},
        {"age": "Lansia", "age_from": 60, "age_to": None, "unit": "tahun", "hours": "6-7 Jam", "hours_min": 6,
         "hours_max": 7, "text": "Kebutuhan tidur terus menurun, cukup 7 jam per hari. Demikian juga jika telah "
                                 "mencapai lansia yaitu 60 tahun ke atas, kebutuhan tidur cukup 6 jam per hari."},
    ],
    "note": "Age ranges are printed with shared bounds (6, 12, 18); the table gives no rule for the bound itself.",
}
for g in SLEEP["groups"]:
    n = [int(x) for x in re.findall(r"\d+", g["hours"])]
    assert (n[0], n[-1]) == (g["hours_min"], g["hours_max"]), g
    if g["age"] != "Lansia":
        a = [int(x) for x in re.findall(r"\d+", g["age"])]
        assert (a[0], a[1] if len(a) > 1 else None) == (g["age_from"], g["age_to"]), g
    t("smp", 74, g["hours"])
    t("smp", 74, g["text"])
    (img("sd", 73, g["age"]) if g["age"] == "18 Tahun ke Atas" else t("smp", 74, g["age"]))

SCREEN = {
    "printed": t("sd", 71, "Waktu penggunaan layar (screen time) diantaranya TV, laptop, tablet, dan ponsel untuk anak "
                           "di bawah 2 tahun adalah 0 (nol) jam atau tidak diperbolehkan sama sekali, untuk anak usia "
                           "2-5 tahun adalah 1 jam per hari, di atas usia anak 6 tahun ke atas tidak melebihi 2-3 jam "
                           "per hari dengan konten edukatif dan bimbingan orang tua (WHO, IDAI, Kemenkes)."),
    "limits": [{"age": "di bawah 2 tahun", "age_to": 2, "hours_per_day_max": 0},
               {"age": "2-5 tahun", "age_from": 2, "age_to": 5, "hours_per_day_max": 1},
               {"age": "6 tahun ke atas", "age_from": 6, "hours_per_day_max": 3, "hours_printed": "2-3 jam"}],
    "principle_3s": [
        {"label": "Screen Time", "printed": t("sd", 70, "Mengajarkan anak untuk mengatur jadwal penggunaan gadget "
                                                        "dengan batasan waktu tertentu.")},
        {"label": "Screen Break", "printed": t("sd", 70, "Melakukan jeda ketika anak beraktivitas dengan gadget untuk "
                                                         "bermain, berinteraksi, atau bersosialisasi.")},
        {"label": "Screen Zone", "printed": t("sd", 70, "menetapkan wilayah bebas gadget di 3 (tiga) ruangan di rumah, "
                                                        "yakni: ruang tidur, ruang makan, dan kamar mandi.")},
    ],
    "source": ref("sd", 70, 71),
}
ISI_PIRINGKU = {
    "printed": [t("sd", 71, "Dalam satu piring setiap kali makan, setengah piring diisi dengan sayur dan buah, "
                            "sedangkan setengah lainnya diisi dengan makanan pokok dan lauk pauk."),
                t("sd", 71, "Selain itu, Isi Piringku juga memuat ajakan untuk mengonsumsi 8 gelas air setiap hari, "
                            "melakukan aktivitas fisik 30 menit setiap hari, dan mencuci tangan dengan air dan sabun "
                            "sebelum dan setelah makan.")],
    "cited_as": t("sd", 71, "https://ayosehat.kemkes.go.id/isi-piringku-pedoman-makan-kekinian-orang-indonesia"),
    "source": ref("sd", 71),
}

# ------------------------------------------------------------------ monitoring (section I of the guides)

STEPS = {
    # Mekanisme Evaluasi, SD p. 76 (PAUD s.d. SD Kelas IV) and p. 77 (SD Kelas V dan VI, SMP, SMA, dan SMK).
    # phase = the colour key of the flowchart (Awal Bulan, Setiap Hari, Akhir Bulan) as printed.
    "PAUD s.d. SD Kelas IV": [
        (1, "Awal Bulan", [("Guru", "Mencetak catatan harian dan membagikan ke murid atau orang tua/wali."),
                           ("Orangtua/Wali", "Menerima catatan harian dari guru.")]),
        (2, "Setiap Hari", [("Murid", "Menerapkan tujuh kebiasaan."),
                            ("Guru", "Mengobservasi penerapan kebiasaan di sekolah."),
                            ("Orangtua/Wali", "Mengobservasi penerapan kebiasaan di rumah.")]),
        (3, "Setiap Hari", [("Guru, Orangtua/Wali", "Memberi validasi catatan harian jika pembiasaan di sekolah "
                                                    "(guru) atau di rumah (orangtua/wali).")]),
        (4, "Akhir Bulan", [("Guru", "Berkonsultasi dengan orang tua/wali terkait penerapan yang belum maksimal."),
                            ("Orangtua/Wali", "Berkonsultasi dengan guru terkait penerapan yang belum maksimal.")]),
        (5, "Akhir Bulan", [("Murid", "Merefleksikan pembiasaan bersama orang tua/wali lalu menarik kesimpulan dan "
                                      "tindak lanjut."),
                            ("Orangtua/Wali", "Merefleksikan pembiasaan bersama anak lalu menarik kesimpulan dan "
                                              "tindak lanjut.")]),
        (6, "Akhir Bulan", [("Guru", "Merekapitulasi hasil pembiasaan sesuai template yang disediakan."),
                            ("Orangtua/Wali", "Mengumpulkan catatan harian ke guru.")]),
        (7, "Awal Bulan", [("Murid", "Membagikan praktik baik penerapan ke kelas."),
                           ("Guru", "Mengangkat praktik baik penerapan.")]),
    ],
    "SD Kelas V dan VI, SMP, SMA, dan SMK": [
        (1, "Awal Bulan", [("Murid", "Menerima catatan harian dari guru."),
                           ("Guru", "Mencetak catatan harian dan membagikan ke murid atau orang tua/wali.")]),
        (2, "Setiap Hari", [("Murid", "Menerapkan tujuh kebiasaan."),
                            ("Guru", "Mengobservasi penerapan kebiasaan di sekolah."),
                            ("Orangtua/Wali", "Mengobservasi penerapan kebiasaan di rumah.")]),
        (3, "Setiap Hari", [("Murid", "Memberi tanda (v) pada kebiasaan yang dilakukan pada tanggal pengisian."),
                            ("Guru, Orangtua/Wali", "Memberi validasi catatan harian jika pembiasaan di sekolah "
                                                    "(guru)/ di rumah (orangtua/ wali).")]),
        (4, "Akhir Bulan", [("Guru", "Berkonsultasi dengan orang tua/wali terkait penerapan yang belum maksimal."),
                            ("Orangtua/Wali", "Berkonsultasi dengan guru terkait penerapan yang belum maksimal.")]),
        (5, "Akhir Bulan", [("Murid", "Merefleksikan pembiasaan bersama orang tua/wali lalu menarik kesimpulan dan "
                                      "tindak lanjut."),
                            ("Orangtua/Wali", "Merefleksikan pembiasaan bersama anak lalu menarik kesimpulan dan "
                                              "tindak lanjut.")]),
        (6, "Akhir Bulan", [("Murid", "Mengumpulkan catatan harian ke guru."),
                            ("Guru", "Merekapitulasi hasil pembiasaan sesuai template yang disediakan.")]),
        (7, "Awal Bulan", [("Murid", "Membagikan praktik baik penerapan ke kelas."),
                           ("Guru", "Mengangkat praktik baik penerapan.")]),
    ],
}
STEP_PAGE = {"PAUD s.d. SD Kelas IV": 76, "SD Kelas V dan VI, SMP, SMA, dan SMK": 77}
STEP_NOTE = "Opsional jika diperlukan di akhir bulan, wajib di akhir semester"  # step 4


def mechanism():
    out = []
    for name, steps in STEPS.items():
        p = STEP_PAGE[name]
        t("sd", p, name)
        rows = []
        for no, phase, acts in steps:
            t("sd", p, phase)
            a = []
            for actor, text in acts:
                for x in actor.split(", "):
                    t("sd", p, x)
                if text.startswith("Merefleksikan "):  # this word is outlined in the PDF: read on the image
                    img("sd", p, "Merefleksikan")
                    t("sd", p, text[len("Merefleksikan "):])
                else:
                    t("sd", p, text)
                a.append({"actor": actor, "action": text})
            row = {"step": no, "phase": phase, "actions": a}
            if no == 4:
                row["note"] = t("sd", p, STEP_NOTE)
            rows.append(row)
        out.append({"levels": name, "source": ref("sd", p), "steps": rows})
    return out


def sd(p, text):
    return t("sd", p, text)


MONITORING = {
    "principles": [sd(78, "Pertama sebagai evaluator yang mengamati dan memastikan anak telah menerapkan tujuh "
                          "kebiasaan anak Indonesia hebat"),
                   sd(78, "Kedua sebagai pembimbing yang memberikan umpan balik dan menyusun kesepakatan bersama "
                          "dengan anak untuk mendorong penerapan kebiasaan.")],
    "principle_parents": t("ortu", [74, 75], "Prinsip evaluasi yang dilakukan orang tua/ wali adalah tidak memberikan "
                                             "hukuman pada anak atau murid, tetapi lebih pada diskusi tentang "
                                             "kesepakatan dan upaya apa yang harus dilakukan untuk meningkatkan "
                                             "penerapan tujuh kebiasaan anak Indonesia hebat agar terinternalisasi "
                                             "pada diri anak atau murid."),
    "journal": {
        "name": "Catatan Harian",
        "purpose": sd(78, "lembar catatan harian, yang berfungsi sebagai jurnal harian atau diari yang mencatat "
                          "penerapan setiap kebiasaan."),
        "frequency": sd(78, "catatan harian ini diisi setiap hari termasuk hari Sabtu dan Minggu."),
        "sheets": sd(78, "Setiap anak memiliki satu lembar catatan harian untuk setiap bulan, sehingga dalam satu "
                         "tahun ajaran setiap anak memiliki 12 lembar catatan harian."),
        "sheets_per_month": 1, "sheets_per_year": 12,
        "printing": sd(78, "Sekolah wajib mencetak dan menggandakan catatan harian untuk setiap murid pada akhir "
                           "bulan dan dibagikan ke murid pada awal bulan berikutnya."),
        "carried": sd([78, 79], "Catatan harian dibawa selalu oleh anak (diletakkan di tas) baik saat anak berada di "
                                "sekolah maupun di rumah."),
        "who_fills": [
            {"levels": ["PAUD"], "filled_by": "orang tua/wali",
             "printed": t("paud", 77, "Pada jenjang ini, orang tua/wali yang berperan untuk mengisi catatan harian."),
             "source": ref("paud", 77)},
            {"levels": ["SD kelas 1-4"], "filled_by": "orang tua/wali",
             "printed": sd(78, "Pada kelas 1 s.d 4 SD, orang tua/wali yang berperan untuk mengisi catatan harian."),
             "source": ref("sd", 78)},
            {"levels": ["SD kelas 5-6"], "filled_by": "murid", "validated_by": "orang tua/wali",
             "printed": sd(78, "Sementara untuk murid SD kelas 5 dan 6 dapat mengisi sendiri catatan harian yang "
                               "selanjutnya divalidasi oleh orang tua."),
             "source": ref("sd", 78)},
            {"levels": ["SMP", "SMA", "SMK"], "filled_by": "murid",
             "printed": t("smp", 78, "catatan harian ini diisi oleh murid setiap hari termasuk hari sabtu dan minggu."),
             "source": ref("smp", 78), "same_in": ref("sma", 79)},
            {"levels": ["SLB"], "filled_by": "murid dan/atau orang tua/wali",
             "printed": t("slb", 103, "Formulir ini dapat diisi oleh murid dan atau orang tua/wali murid."),
             "source": ref("slb", 103)},
        ],
        "teacher_at_school": sd(78, "Peran orang tua/wali ini dilakukan oleh guru ketika anak berada di sekolah."),
        "child_takes_part": sd(78, "Anak dapat diikutsertakan dalam pengisian catatan harian sehingga anak dapat "
                                   "melihat validasi langsung dari orang tua ketika anak telah menerapkan setiap "
                                   "kebiasaan."),
        "parents_guide": [
            t("ortu", 73, "Bagi orang tua/ wali jenjang PAUD sampai dengan SD kelas 4, orang tua/ wali yang berperan "
                          "untuk mengisi catatan harian."),
            t("ortu", 73, "Bagi orang tua/ wali jenjang SD kelas 5 dan 6, SMP, SMA, dan SMK, orang tua/wali berperan "
                          "memberi validasi terhadap isian catatan harian oleh murid."),
            t("ortu", 73, "Murid akan memberi tanda ceklis (v) pada semua pembiasaan yang dilakukan pada tanggal "
                          "catatan harian diisi, lalu orang tua/wali dapat menyetujui atau menolak validasi "
                          "berdasarkan observasi yang dilakukan oleh orang tua/wali."),
        ],
        "validation": sd(79, "Orang tua/wali dan guru dapat memberikan validasi penerapan anak dengan cara memberi "
                             "paraf atau penanda lain yang dianggap dapat menarik perhatian anak."),
        "validation_stacking": t("ortu", 74, "Paraf orang tua dapat ditumpuk dengan paraf guru jika kebiasaan tersebut "
                                             "dilakukan di sekolah dan di rumah."),
        "gamification": sd(79, "Contoh gamifikasi adalah dengan menggunakan stiker, cap, atau gambar yang menarik "
                               "untuk disematkan dalam catatan harian."),
        "observation": sd(79, "Selama satu bulan, orang tua/wali dan guru mengobservasi penerapan setiap kebiasaan "
                              "dan harus secara aktif mendorong penerapan hingga anak sudah dapat secara mandiri "
                              "menerapkan kebiasaan."),
    },
    "month_end": {
        "consultation": sd(79, "Setiap akhir bulan, orang tua/wali dapat berkonsultasi dengan guru jika anak belum "
                               "dapat menerapkan kebiasaan secara maksimal."),
        "consultation_rule": STEP_NOTE,
        "reflection": sd(79, "Orang tua/wali juga mendapat tugas tambahan untuk merefleksikan pembiasaan selama satu "
                             "bulan terakhir"),
        "appreciation": sd(79, "Jika anak sudah konsisten menerapkan tujuh kebiasaan anak Indonesia hebat, orang "
                               "tua/wali wajib mengapresiasi dalam refleksi dan menuliskannya di catatan harian."),
        "good_practice": sd(79, "Di sekolah, guru disarankan untuk memilih beberapa anak untuk membagikan pengalaman "
                                "positif penerapan kebiasaan di depan kelas sebagai bentuk apresiasi"),
    },
    "recap": {
        "by": "guru",
        "printed": sd(79, "Guru merekapitulasi catatan harian anak di dalam format yang sudah disediakan (lihat di "
                          "lampiran). Rekapitulasi memuat kesimpulan penerapan selama satu bulan untuk setiap "
                          "kebiasaan."),
        "categories": [{"key": "sudah_terbiasa", "label": "sudah terbiasa"},
                       {"key": "belum_terbiasa", "label": "belum terbiasa"}],
        "categories_printed": sd(79, "Kesimpulan berupa dua kategori pembiasaan, yaitu sudah terbiasa dan belum "
                                     "terbiasa."),
        "rule": {"min_fraction_of_days_in_month": "2/3",
                 "printed": sd([79, 80], "Anak dapat dikategorikan sudah terbiasa (untuk setiap kebiasaan) ketika anak "
                                         "sudah menerapkan kebiasaan minimal 2/3 dari total hari dalam satu bulan."),
                 "example": sd(80, "Contohnya, anak dianggap sudah terbiasa bangun pagi jika anak sudah bangun pagi di "
                                   "21 hari di bulan April.")},
        "retention": sd(80, "Catatan harian yang sudah direkapitulasi guru dapat disimpan di sekolah selama setidaknya "
                            "selama tahun ajaran berjalan."),
        "reporting": [sd(80, "Rekapitulasi bulanan dapat diserahkan ke dinas pendidikan ketika diminta untuk "
                             "rekapitulasi daerah sesuai amanah dari SEB tentang Penguatan Pendidikan Karakter melalui "
                             "pembiasaan di Satuan Pendidikan."),
                      sd(80, "Kemendikdasmen dapat sewaktu-waktu mengumpulkan catatan harian murid dari sekolah yang "
                             "dipilih secara acak.")],
        "source": ref("sd", 79, 80),
    },
    "templates_are_examples": [sd(80, "Catatan harian di lampiran adalah contoh."),
                               sd(80, "Sekolah dapat mengkreasikan catatan harian sesuai dengan kebutuhan jika "
                                      "diperlukan, misalnya dibuat ulang oleh murid dengan kreasi sendiri."),
                               sd(80, "Catatan harian dapat dicetak berwarna atau hitam putih."),
                               sd(80, "Sekolah dipersilakan mengembangkan catatan harian ke formulir daring.")],
    "source": ref("sd", 78, 79, 80),
    "same_in": "PAUD p. 77-79, SMP p. 78-80, SMA p. 79-81, SLB p. 103-105 (with the level's own 'who fills' "
               "sentence); Orang Tua/Wali p. 73-75 ('Apakah Anakku Sudah Terbiasa?', without the recap rule)",
}

# ------------------------------------------------------------------ forms (Lampiran; printed as images)

FORM_HABITS = [h[1] for h in HABITS]
FORMS = {
    "journal": [
        {"key": "A", "levels": ["PAUD", "SD kelas 1-4"], "filled_by": "orang tua/wali",
         "title": t("sd", 82, "Contoh Formulir Penerapan Tujuh Kebiasaan bagi Murid Kelas 1 - 4 SD - Catatan "
                                "Harian - Halaman Pertama"),
         "header": ["Bulan", "Nama", "Kelas"],
         "instruction": [img("sd", 82, "Berilah tanda paraf jika anak melakukan pembiasaan atau tanda silang (x) jika "
                                       "anak belum melakukan pembiasaan!")],
         "marks": {"done": "paraf", "not_done": "x"},
         "source": [ref("paud", 81, 82), ref("sd", 82, 83), ref("ortu", 77, 78)],
         "template": "1. PAUD - Template 7 KAIH.pdf, 2. SD (kelas 1-4) - Template 7 KAIH.pdf"},
        {"key": "B", "levels": ["SD kelas 5-6", "SMP", "SMA", "SMK"], "filled_by": "murid",
         "validated_by": "orang tua/wali dan/atau guru",
         "title": t("sd", 84, "Contoh Formulir Penerapan Tujuh Kebiasaan bagi Murid Kelas 5 - 6 SD - Catatan "
                                "Harian - Halaman Pertama"),
         "header": ["Bulan", "Nama", "Kelas"],
         "instruction": [img("sd", 84, "Berilah tanda centang (v) jika kamu melakukan pembiasaan atau tanda silang (x) "
                                       "jika kamu belum melakukan pembiasaan!"),
                         img("sd", 84, "Orang tua dan/atau guru dapat memberikan validasi untuk tanggal dengan paraf.")],
         "marks": {"done": "v", "not_done": "x", "validation": "paraf"},
         "source": [ref("sd", 84, 85), ref("smp", 82, 83), ref("sma", 83, 84), ref("ortu", 79, 80)],
         "template": "3. SD (kelas 5-6), 4. SMP, 5. SMA & SMK - Template 7 KAIH.pdf (one file)"},
        {"key": "SLB", "levels": ["SLB"], "filled_by": "murid dan/atau orang tua/wali",
         "validated_by": "orang tua dan/atau guru",
         "title": t("slb", 107, "Contoh Formulir Penerapan Tujuh Kebiasaan bagi Murid SLB - Catatan Harian - "
                                  "Halaman Pertama"),
         "header": ["Bulan", "Nama", "Kelas"],
         "instruction": [img("slb", 107, "Berilah tanda centang (v) jika kamu melakukan pembiasaan atau tanda silang "
                                         "(x) jika kamu belum melakukan pembiasaan!"),
                         img("slb", 107, "Orang tua dan/atau guru dapat memberikan validasi untuk tinggal dengan "
                                         "paraf."),
                         img("slb", 107, "Anak dengan kondisi tertentu pada saat mengisi formulir didampingi orang "
                                         "tua.")],
         "marks": {"done": "v", "not_done": "x", "validation": "paraf"},
         "source": [ref("slb", 107, 108)]},
    ],
    "journal_common": {
        "note": img("sd", 82, "Paraf guru dan orang tua bisa ditumpuk di dalam kotak."),
        "per_habit": {"days": "1-31 (one box per date)", "total": img("sd", 82, "Jumlah paraf")},
        "habits": FORM_HABITS,
        "time_fields": {"bangun_pagi": "05:30 (example)", "tidur_cepat": "20:30 (example)"},
        "footer": img("sd", 83, "Format bisa dimodifikasi sesuai dengan kebutuhan (Kebiasaan bisa dijabarkan kembali "
                                "sesuai kebutuhan)."),
        "download": "https://bit.ly/template7kaih",
    },
    "reflection": {
        "title": t("sd", 86, "Contoh Lembar Refleksi Orangtua/Wali - Catatan Harian - Halaman Kedua"),
        "header": ["Bulan", "Nama", "Kelas"],
        "per_habit": [img("sd", 86, "Kesimpulan/Refleksi"), img("sd", 86, "Tindak Lanjut")],
        "habits": FORM_HABITS, "filled_by": "orang tua/wali", "frequency": "akhir bulan",
        "source": [ref("sd", 86, 87), ref("paud", 83, 84), ref("smp", 84, 85), ref("sma", 85, 86),
                   ref("slb", 109, 110), ref("ortu", 81, 82)],
    },
    "teacher_monthly": {
        "title": t("sd", 88, "Contoh Formulir Penerapan Tujuh Kebiasaan bagi Guru (Bulanan)"),
        "heading": img("sd", 88, "Pemantauan Tujuh Kebiasaan Anak Indonesia Hebat (7 KAIH)"),
        "header": [img("sd", 88, x) for x in ("Nama Satuan Pendidikan", "NPSN", "Provinsi", "Kota/Kabupaten, Provinsi",
                                              "Kelas", "Bulan")],
        "columns": ["No", "Nama", "P/L"] + [img("sd", 88, RECAP_LABEL.get(h[0], h[1])) for h in HABITS] + ["Catatan"],
        "column_group": "PEMBIASAAN",
        "cell_rule": img("sd", 88, "Isian berupa angka dari jumlah ceklis melakukan kegiatan"),
        "rows_printed": 35,
        "above_pl": img("sd", 88, "OL / OP"),
        "signatures": [img("sd", 88, "Mengetahui, Kepala Sekolah"), img("sd", 88, "Guru wali kelas / Observer")],
        "notes": [img("sd", 88, "Pengisian tabel dengan memberikan kisaran 1 s.d. 31 sesuai jumlah hari dalam bulan"),
                  img("sd", 88, "Dokumen ini dapat di duplikasi setiap bulan")],
        "filled_by": "guru wali kelas / observer", "frequency": "bulanan",
        "source": [ref("sd", 88), ref("paud", 85), ref("smp", 86), ref("sma", 87), ref("slb", 111), ref("ortu", 83)],
    },
}

# ------------------------------------------------------------------ RCHK workbook (official template folder)

RCHK = {
    "name": "Rekapitulasi Catatan Harian Kelas (RCHK)",
    "version_printed": "Versi 0.9",
    "file": "Rekapitulasi Catatan Harian Kelas (RCHK) Rombel.rar (TANPA MAKRO_RCHK_NPSN_ROMBEL_TAHUNAJARANMULAI.xlsx, "
            "RCHK_NPSN_ROMBEL_TAHUNAJARANMULAI.xlsm, VERSI CETAK.xlsx)",
    "filled_by": "Formulir RCHK di isi oleh wali kelas pada awal bulan.",
    "file_name_rule": "RCHK_[NPSN]_[ROMBEL]_[TAHUN_AJARAN]",
    "file_name_example": "RCHK_12345678_10A_2025",
    "school_profile": ["Nama Sekolah", "NPSN", "Jenjang", "Provinsi", "Kota/Kabupaten", "Nama Kepala Sekolah", "NIP",
                       "Tahun Ajaran"],
    "class_profile": ["Kelas / Rombel", "Jumlah Siswa", "Nama Guru Wali Kelas", "NIP"],
    "student_fields": ["No", "Nama", "Jenis Kelamin (L/P)"],
    "jenjang_tingkat": {"PAUD": ["A", "B"], "SD": ["I", "II", "III", "IV", "V", "VI"], "SMP": ["VII", "VIII", "IX"],
                        "SMA": ["X", "XI", "XII"], "SMK": ["X", "XI", "XII", "XIII"],
                        "SLB": ["A", "B", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]},
    "months": [{"sheet": m, "semester": "I" if i < 6 else "II"} for i, m in enumerate(
        ["Juli", "Agustus", "September", "Oktober", "November", "Desember", "Januari", "Februari", "Maret", "April",
         "Mei", "Juni"])],
    "month_columns": ["No", "Nama Siswa", "Jenis Kelamin", "Status Siswa"] +
                     [RCHK_LABEL.get(h[0], h[1]) for h in HABITS] + ["Catatan"],
    "status_siswa": ["Aktif", "Pindah", "Berhenti", "Meninggal", "Tidak"],
    "cell_rule": "Isian berupa angka dari jumlah validasi melakukan kegiatan",
    "cell_validation": {"type": "whole number", "min": 0, "max": 31},
    "categories": [
        {"label": "Sudah terbiasa", "days_min": 21, "rule_printed": "> 20"},
        {"label": "Cukup terbiasa", "days_min": 11, "days_max": 20, "rule_printed": ">= 11"},
        {"label": "Belum terbiasa", "days_max": 10, "rule_printed": "otherwise"},
    ],
    "category_blank": "Belum mengisi",
    "category_inactive": "Siswa Tidak Aktif",
    "final_category": "Kategori Akhir per student: 'Belum mengisi' when any habit is blank; otherwise the category "
                      "with the most habits, ties going to Sudah before Belum and to Cukup before Belum (formula: "
                      "S>=C ? (S>=B ? Sudah : Belum) : (C>=B ? Cukup : Belum))",
    "recap_sheets": {"RkpBulan": "per month", "RkpSemester": "per semester", "RkpTahun": "per year",
                     "breakdown": "number of students per category by Jenis Kelamin (Perempuan, Laki-laki) and per "
                                  "habit"},
    "add_student": "Pada bulan sebelumnya, siswa baru pada kolom Pilih Status pilih pilihan tidak dan kosongkan jumlah "
                   "hari pada implementasi 7KAIH",
    "remove_student": "TIDAK PERLU MENGURANGI JUMLAH SISWA.",
    "read_from": "sheets panduan, profilSekolah, profilKelas, identitasSiswa, Juli…Juni, RkpBulan, info (option lists) "
                 "of the .xlsx without macros; formulas read with openpyxl; not checked by this converter",
}

# ------------------------------------------------------------------ errata and conflicts

ERRATA = [  # (doc, page, printed, reason, status) — kept as printed (F-031)
    ("slb", 107, "validasi untuk tinggal dengan paraf", "'tinggal' for 'tanggal' (form B prints 'untuk tanggal')",
     "resolved"),
    ("smp", 79, "Penguatan Pendidikan Karakter melalui di Satuan Pendidikan", "'pembiasaan' missing after 'melalui' "
     "(SD p. 80 prints 'melalui pembiasaan di Satuan Pendidikan')", "resolved"),
    ("sd", 80, "selama setidaknya selama tahun ajaran berjalan", "'selama' printed twice", "resolved"),
    ("smp", 74, "18 Jam", "headline of 0-1 Bulan prints 18 Jam while its text says 14-18 jam for a baby of 2 months "
     "(the same in every guide)", "unresolved"),
    ("sd", 80, "21 hari di bulan April", "2/3 of the 30 days of April is 20, so the rule 'minimal 2/3' already holds "
     "at 20 days; the example says 21 (the same in every guide)", "unresolved"),
]
CONFLICTS = [
    {"topic": "habit labels",
     "values": [{"source": "SEB 1/2025 and the guides", "beribadah": "Beribadah", "bermasyarakat": "Bermasyarakat"},
                {"source": "teacher's monthly form (Lampiran) and RCHK", "beribadah": "Taat Beribadah",
                 "bermasyarakat": "Aktif Bermasyarakat"}],
     "kept": "label (guides) and label_recap (forms)"},
    {"topic": "recap categories",
     "values": [{"source": "guides, section I", "categories": ["sudah terbiasa", "belum terbiasa"],
                 "rule": "sudah terbiasa at minimal 2/3 of the days of the month"},
                {"source": "RCHK workbook (Versi 0.9)", "categories": ["Sudah terbiasa", "Cukup terbiasa",
                                                                     "Belum terbiasa"],
                 "rule": "more than 20 days / 11-20 days / fewer than 11 days, the same in every month"}],
     "kept": "both (monitoring.recap and rchk)"},
    {"topic": "sleep hours 12-18 years",
     "values": [{"source": "sleep table (all guides)", "hours": "8-9 Jam"},
                {"source": "SMA guide p. 70, Peran Guru for Tidur Cepat",
                 "printed": t("sma", 70, "Mendorong murid untuk mencoba tantangan “Tidur 7-9 Jam” selama seminggu")}],
     "kept": "the table; the SMA activity is noted only"},
    {"topic": "definition wording",
     "values": "Beribadah ('kepercayaan' / 'keyakinan'), Makan Sehat dan Bergizi ('mengkonsumsi' / 'mengonsumsi'), "
               "Bermasyarakat (two different sentences), Tidur Cepat (comma) differ between guides",
     "kept": "every variant with the documents that print it (habits[].definition)"},
]
for d, p, printed, why, st in ERRATA:
    if d == "slb" and p == 107:
        img(d, p, printed)
    else:
        t(d, p, printed)

ROLES = {
    "guru": ["Teladan", "Pembimbing", "Motivator", "Evaluator"],
    "guru_note": "the four headings of '5. Peran Guru' for every habit in the PAUD, SD, SMP and SMA/SMK guides (the "
                 "SLB guide adds 'Pendamping'); the actions under them are not stored",
    "orang_tua": "the parents' guide has '5. Hal yang Harus Dilakukan Orang Tua/Wali' for every habit; not stored",
    "satuan_pendidikan": "'6. Peran Satuan Pendidikan' (e.g. Menetapkan Kebijakan, Edukasi dan Sosialisasi, Sarana "
                         "dan Prasarana); not stored",
    "monitoring": "evaluator and pembimbing (monitoring.principles)",
}
for d in ("paud", "sd", "smp", "sma"):
    for w in ROLES["guru"]:
        t(d, list(range(18, 72)), w)

# ------------------------------------------------------------------ checks


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def soft(s):
    s = re.sub(r"-\s*\n\s*", "", s)  # words hyphenated at line ends
    return re.sub(r"\s+", " ", s).strip()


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
        sys.exit(f"{path}: SHA-256 {got} differs from the pinned {d['sha256']} (the ministry changed the file?)")
    return path


def pages_of(path):
    out = subprocess.run(["pdftotext", path, "-"], capture_output=True, text=True, check=True).stdout
    return out.split("\f")


# OCR errors of the SEB scan, each checked on the page image; applied to the OCR text before the strict check.
SEB_OCR = [("lndonesia", "Indonesia"), ("BupatiMali", "Bupati/Wali"), ("Bupati/y'Vali", "Bupati/Wali"),
           ("Bupati^/Vali", "Bupati/Wali"), ("bergizt", "bergizi"), ("lvlenteri", "Menteri"), ("l\\4enteri", "Menteri"),
           ("l\\,4enteri", "Menteri"), ("lvlenengah", "Menengah"), ("l\\4enengah", "Menengah"),
           ("800.2.1/22s/SJ", "800.2.1/225/SJ")]


def seb_text(raw):
    for a, b in SEB_OCR:
        raw = raw.replace(a, b)
    return raw


def check(paths, data):
    text = {k: pages_of(p) for k, p in paths.items()}
    bad = []
    for doc, pages, unit, mode in CHECKS:
        # page numbers (arabic or roman) at the foot of a page are dropped so text runs across pages
        raw = "\n".join(re.sub(r"\s*\n\s*([0-9]+|[ivxlc]+)\s*$", "\n", text[doc][p - 1].rstrip()) for p in pages)
        if mode == "exact":
            ok = soft(unit) in soft(raw)
        elif mode == "ocr":
            ok = norm(unit) in norm(seb_text(raw))
        else:
            ok = norm(unit) in norm(raw)
        if not ok:
            bad.append(f"{doc} p. {pages}: {unit}")
    for d, p, printed, why, st in ERRATA:
        if norm(printed) not in norm(json.dumps(data, ensure_ascii=False)):
            bad.append(f"erratum not in the data: {printed}")
    # SEB: number and date (read on the page images) against the corrected OCR layer
    for p, u in ((1, "800.2.1/225/SJ"), (1, "1 TAHUN 2025"), (5, "Ditetapkan di Jakarta")):
        if norm(u) not in norm(seb_text(text["seb"][p - 1])):
            bad.append(f"SEB p. {p}: {u}")
    if bad:
        for b in bad:
            print("not in the PDF:", b[:160])
        sys.exit(1)


def main(src, out_dir, cache):
    paths = {k: locate(src, cache, k) for k in DOCS}
    data = {
        "name": "Gerakan Tujuh Kebiasaan Anak Indonesia Hebat",
        "abbreviation": "7 KAIH",
        "launched": LAUNCH,
        "legal_basis": SEB,
        "related_not_retrieved": NOT_RETRIEVED,
        "habits": habits(),
        "sleep_need_by_age": SLEEP,
        "screen_time": SCREEN,
        "isi_piringku": ISI_PIRINGKU,
        "monitoring": MONITORING,
        "mechanism": mechanism(),
        "forms": FORMS,
        "rchk": RCHK,
        "roles": ROLES,
        "documents": {k: {x: v for x, v in d.items() if x not in ("kept",)} | {"kept_in_sources": d["kept"]}
                      for k, d in DOCS.items()},
        "templates": {"folder": TEMPLATES_FOLDER, "files": TEMPLATES},
        "errata": [{"doc": d, "page": p, "printed": x, "reason": w, "status": s} for d, p, x, w, s in ERRATA],
        "conflicts": CONFLICTS,
        "read_from_images": [{"doc": d, "page": p, "text": x} for d, p, x in IMAGE],
    }
    check(paths, data)
    os.makedirs(os.path.join(out_dir, "kebiasaan-anak-hebat"), exist_ok=True)
    with open(os.path.join(out_dir, "kebiasaan-anak-hebat", "kebiasaan-anak-hebat.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"kebiasaan-anak-hebat: {len(data['habits'])} habits, "
          f"{sum(len(h['definition']) for h in data['habits'])} definition variants, "
          f"{len(SLEEP['groups'])} sleep groups, {sum(len(m['steps']) for m in data['mechanism'])} mechanism steps, "
          f"{len(FORMS['journal'])} journal forms, {len(ERRATA)} errata, {len(CONFLICTS)} conflicts; "
          f"{len(CHECKS)} units checked against the PDFs, {len(IMAGE)} read on page images")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
