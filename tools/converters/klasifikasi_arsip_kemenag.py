"""Kementerian Agama classification for `klasifikasi-arsip` (imported by klasifikasi-arsip.py).

Source: KMA 44/2010 (2010-04-23), Pedoman Penataan Kearsipan di Lingkungan Kementerian Agama, Lampiran BAB III B.2.a
"Rincian klasifikasi", in the Ditjen Bimas Islam printing (2011) published by Kanwil Kemenag Sulawesi Tengah
(sulteng.kemenag.go.id). The PDF is a scan (about 100 dpi) whose OCR layer is poor ("QT" for OT, "OB" for 08), so
the entries below were read on the page images (PDF p. 41-73, printed p. 35-67) and typed by hand: code, heading as
printed (word spacing normalised, words split over a line joined), the PDF page; for PP (pendidikan dan pengajaran,
the madrasah branch) also the description and its list items. Each entry is then checked against the OCR layer of
its page: the code must be found (OCR confusions O/0, l/I/1 allowed, or a listed OCR spelling) and at least 70 % of
the heading's words must have a close match (difflib ratio >= 0.7) among the page's OCR words.
"""
import difflib
import re
import subprocess

SOURCE_PAGES = (41, 73)

# (code, heading as printed, PDF page). A primary code opens a group; "fasilitatif"/"substantif" as printed in 1) and 2).
FASILITATIF = [
    ("KU", "KEUANGAN", 41),
    ("KU.00", "RENCANA DAN PENYUSUNAN ANGGARAN", 41),
    ("KU.00.1", "RENCANA ANGGARAN", 41),
    ("KU.00.2", "PENYUSUNAN ANGGARAN", 42),
    ("KU.00.3", "NON BUDGETER", 42),
    ("KU.01", "BELANJA", 42),
    ("KU.01.1", "Surat Permintaan Pembayaran", 42),
    ("KU.01.2", "SPJ", 43),
    ("KU.02", "SPJ", 43),
    ("KU.02.1", "SPJ APBN", 43),
    ("KU.02.2", "SPJ NON BUDGETER", 43),
    ("KU.03", "PENDAPATAN NEGARA", 43),
    ("KU.03.1", "PAJAK", 43),
    ("KU.03.2", "BUKAN PAJAK", 44),
    ("KU.04", "PERBANKAN", 44),
    ("KU.04.1", "VALUTA ASING/TRANSFER", 44),
    ("KU.04.2", "SURAT-SURAT YANG BERKENAAN DENGAN SALDO REKENING KORAN YANG ADA PADA BANK.", 44),
    ("KU.05", "SUMBANGAN/BANTUAN", 44),
    ("KP", "KEPEGAWAIAN", 45),
    ("KP.00", "PENGADAAN", 45),
    ("KP.00.1", "FORMASI", 45),
    ("KP.00.2", "PENERIMAAN", 45),
    ("KP.00.3", "PENGANGKATAN", 45),
    ("KP.01", "TATA USAHA KEPEGAWAIAN", 45),
    ("KP.01.1", "IZIN/DISPENSASI", 45),
    ("KP.01.2", "KETERANGAN", 46),
    ("KP.02", "PENDIDIKAN DAN PELATIHAN", 46),
    ("KP.02.1", "DIKLAT PRAJABATAN", 46),
    ("KP.02.2", "DIKLAT DALAM JABATAN", 46),
    ("KP.02.3", "LATIHAN KURSUS", 48),
    ("KP.03", "KORPRI", 49),
    ("KP.04", "PENILAIAN DAN HUKUMAN", 49),
    ("KP.04.1", "PENILAIAN", 49),
    ("KP.04.2", "HUKUMAN", 49),
    ("KP.05", "SCREENING", 50),
    ("KP.06", "PEMBINAAN MENTAL", 50),
    ("KP.07", "MUTASI", 50),
    ("KP.07.1", "KEPANGKATAN", 50),
    ("KP.07.2", "KENAIKAN GAJI BERKALA", 50),
    ("KP.07.3", "PENYESUAIN MASA KERJA", 50),
    ("KP.07.4", "PENYESUAIAN TUNJANGAN KELUARGA", 51),
    ("KP.07.5", "ALIH TUGAS", 51),
    ("KP.07.6", "JABATAN STRUKTURAL/FUNGSIONAL", 51),
    ("KP.08", "KESEJAHTERAAN", 51),
    ("KP.08.1", "KESEHATAN", 51),
    ("KP.08.2", "CUTI", 51),
    ("KP.08.3", "REKREASI", 52),
    ("KP.08.4", "BANTUAN/SANTUAN SOSIAL", 52),
    ("KP.08.5", "KOPERASI", 52),
    ("KP.08.6", "PERUMAHAN", 52),
    ("KP.08.7", "ANTAR JEMPUT/TRANSPORTASI", 52),
    ("KP.08.8", "PENGHARGAAN", 52),
    ("KP.09", "PEMUTUSAN HUBUNGAN KERJA", 52),
    ("OT", "Organisasi dan Tatalaksana", 53),
    ("OT.00", "ORGANISASI", 53),
    ("OT.01", "TATALAKSANA", 53),
    ("OT.01.1", "PERENCANAAN", 53),
    ("OT.01.2", "LAPORAN", 53),
    ("OT.01.3", "PENYUSUNAN PROSEDUR KERJA", 53),
    ("OT.01.4", "PELAYANAN MASYARAKAT", 54),
    ("HK", "Hukum", 54),
    ("HK.00", "PERATURAN PERUNDANG-UNDANGAN", 54),
    ("HK.00.1", "Undang-Undang termasuk perpu", 54),
    ("HK.00.2", "Peraturan Pemerintah", 54),
    ("HK.00.3", "Keputusan Presiden, Instruksi Presiden", 54),
    ("HK.00.4", "Peraturan Menteri, Instruksi Menteri", 54),
    ("HK.00.5", "Keputusan Menteri, Pimpinan Unit Eselon I", 54),
    ("HK.00.6", "SKB Menteri-Menteri, Pimpinan Unit Eselon I/II", 54),
    ("HK.00.7", "Edaran Menteri/Pimpinan Unit Eselon I/II", 54),
    ("HK.00.8", "Peraturan Kantor Wilayah Kementerian Agama Provinsi dan Kantor Kementerian Agama Kabupaten/Kota", 54),
    ("HK.00.9", "Peraturan PEMDA Tk. I/PEMDA Tk. II", 54),
    ("HK.01", "PIDANA", 55),
    ("HK.01.1", "PENCURIAN", 55),
    ("HK.01.2", "KORUPSI", 55),
    ("HK.02", "PERDATA", 55),
    ("HK.02.1", "PERIKATAN", 55),
    ("HK.03", "HUKUM AGAMA", 55),
    ("HK.03.1", "FATWA", 55),
    ("HK.03.2", "RUKYAT/HISAB", 55),
    ("HK.03.3", "HARI BESAR AGAMA", 56),
    ("HK.04", "BANTUAN HUKUM", 56),
    ("HK.04.1", "KASUS HUKUM PIDANA", 56),
    ("HK.04.2", "KASUS HUKUM PERDATA", 56),
    ("HK.04.3", "Kasus Hukum Tata Usaha Negara (TUN)", 56),
    ("HK.04.4", "PENELAAHAN HUKUM", 57),
    ("HM", "Kehumasan", 57),
    ("HM.00", "PENERANGAN", 57),
    ("HM.01", "HUBUNGAN", 57),
    ("HM.02", "DOKUMENTASI DAN KEPUSTAKAAN", 57),
    ("HM.02.1", "DOKUMENTASI", 57),
    ("HM.02.2", "KEPUSTAKAAN", 58),
    ("HM.03", "KEPROTOKOLAN", 58),
    ("KS", "Kesekretariatan", 58),
    ("KS.00", "KERUMAHTANGGAAN", 58),
    ("KS.01", "PERLENGKAPAN", 58),
    ("KS.01.1", "GEDUNG", 58),
    ("KS.01.2", "ALAT KANTOR", 59),
    ("KS.01.3", "MESIN KANTOR/ALAT-ALAT ELEKTRONIK", 59),
    ("KS.01.4", "PERABOT KANTOR", 60),
    ("KS.01.5", "KENDARAAN", 60),
    ("KS.01.6", "INVENTARIS PERLENGKAPAN", 60),
    ("KS.01.7", "PENAWARAN UMUM", 60),
    ("KS.02", "KETATAUSAHAAN", 60),
    ("TL", "Penelitian", 61),
    ("TL.00", "PENELITIAN PENDIDIKAN", 61),
    ("TL.01", "PENELITIAN KEAGAMAAN", 61),
    ("TL.02", "PENELITIAN LEKTUR AGAMA", 61),
    ("TL.02.1", "Surat-surat yang berhubungan dengan penelitian atas penerbitan, import dan penyebaran kitab-kitab "
                "suci agama", 61),
    ("TL.02.2", "PENELITIAN BUKU-BUKU AGAMA", 61),
    ("TL.03", "PENGEMBANGAN PENELITIAN", 61),
    ("PS", "Pengawasan", 61),
    ("PS.00", "ADMINISTRASI UMUM", 61),
    ("PS.01", "TUGAS UMUM", 62),
    ("PS.02", "PROYEK PEMBANGUNAN", 62),
    ("PS.02.1", "FISIK", 62),
    ("PS.02.2", "NON FISIK", 62),
    ("PS.03", "PENGAWASAN EKSTERNAL", 62),
    ("PS.03.1", "BPK RI", 62),
    ("PS.03.2", "BADAN PENGAWASAN KEUANGAN DAN PEMBANGUNAN (BPKP)", 63),
    ("PS.03.3", "PENGADUAN MASYARAKAT", 63),
    ("PS.03.4", "Pengaduan Masyarakat (non TP 5000)", 63),
]

SUBSTANTIF = [
    ("PW", "PERKAWINAN", 63),
    ("PW.00", "PENYULUHAN", 63),
    ("PW.01", "PERKAWINAN", 63),
    ("PW.02", "CAMPURAN", 64),
    ("HJ", "HAJI", 64),
    ("HJ.00", "CALON HAJI", 64),
    ("HJ.01", "BIMBINGAN", 64),
    ("HJ.02", "PETUGAS HAJI", 64),
    ("HJ.03", "ONGKOS NAIK HAJI", 65),
    ("HJ.04", "JEMAAH HAJI", 65),
    ("HJ.05", "ANGKUTAN", 65),
    ("HJ.06", "PENGASRAMAAN", 65),
    ("HJ.07", "PEMBEKALAN", 65),
    ("HJ.08", "DISPENSASI / REKOMENDASI KHUSUS", 66),
    ("HJ.09", "UMROH", 66),
    ("BA", "PEMBINAAN AGAMA", 66),
    ("BA.00", "PENYULUHAN", 66),
    ("BA.01", "BIMBINGAN", 67),
    ("BA.01.1", "LEMBAGA KEAGAMAAN", 67),
    ("BA.01.2", "ALIRAN KEROHANIAN/KEAGAMAAN", 67),
    ("BA.02", "KERUKUNAN HIDUP BERAGAMA", 67),
    ("BA.03", "IBADAH DAN IBADAH SOSIAL", 68),
    ("BA.03.1", "IBADAH", 68),
    ("BA.03.2", "IBADAH SOSIAL", 68),
    ("BA.04", "PENGEMBANGAN KEAGAMAAN", 68),
    ("BA.05", "ROHANIAWAN", 68),
    ("PP", "PENDIDIKAN DAN PENGAJARAN", 69),
    ("PP.00", "KURIKULUM, TENAGA EDUKATIF DAN SARANA", 69),
    ("PP.00.1", "SEKOLAH UMUM TINGKAT TAMAN KANAK-KANAK DAN SEKOLAH DASAR (TK DAN SD).", 69),
    ("PP.00.2", "SEKOLAH LANJUTAN TINGKAT PERTAMA (SLTP)", 69),
    ("PP.00.3", "SEKOLAH LANJUTAN TINGKAT ATAS (SLTA).", 69),
    ("PP.00.4", "RAUDHATUL ATHFAL DAN MADRASAH IBTIDAIYAH", 70),
    ("PP.00.5", "MADRASAH TSANAWIYAH", 70),
    ("PP.00.6", "MADRASAH ALIYAH", 70),
    ("PP.00.7", "PONDOK PESANTREN", 70),
    ("PP.00.8", "MADRASAH DINIYAH", 70),
    ("PP.00.9", "PERGURUAN TINGGI AGAMA", 71),
    ("PP.00.10", "PERGURUAN TINGGI UMUM", 71),
    ("PP.00.11", "PENGEMBANGAN PENDIDIKAN", 71),
    ("PP.01", "EVALUASI DAN IJAZAH", 71),
    ("PP.01.1", "PENDIDIKAN AGAMA", 71),
    ("PP.01.2", "PENDIDIKAN UMUM", 72),
    ("PP.02", "KEPENILIKAN, KEPENGAWASAN DAN PEMBINAAN", 72),
    ("PP.02.1", "KEPENILIKAN", 72),
    ("PP.02.2", "KEPENGAWASAN", 72),
    ("PP.02.3", "PEMBINAAN", 72),
    ("PP.03", "KELEMBAGAAN", 72),
    ("PP.03.1", "ORGANISASI", 72),
    ("PP.03.2", "PENGEMBANGAN", 73),
    ("PP.04", "BEASISWA", 73),
    ("PP.05", "SUMBANGAN", 73),
    ("PP.06", "PENGABDIAN", 73),
    ("PP.07", "PERIZINAN", 73),
]

# Descriptions of the PP branch as printed: (text, list items).
PP_DESCRIPTIONS = {
    "PP.00.1": ("Surat-surat yang berkenaan dengan masalah-masalah kurikulum, tenaga edukatif, sarana pendidikan dan "
                "pengajaran termasuk subsidi dan bantuan pada TK dan SD serta masalah - masalah yang menyangkut "
                "siswa.", []),
    "PP.00.2": ("Surat-surat yang berkenaan dengan masalah-masalah kurikulum, tenaga edukatif, sarana pendidikan dan "
                "pengajaran termasuk subsidi dan bantuan pada tingkat SLTP serta masalah - masalah yang menyangkut "
                "siswa.", []),
    "PP.00.3": ("Surat-surat yang berkenaan dengan masalah-masalah kurikulum, tenaga edukatif, sarana pendidikan dan "
                "pengajaran termasuk subsidi dari bantuan pada tingkat SLTA serta masalah - masalah yang menyangkut "
                "siswa.", []),
    "PP.00.4": ("Surat-surat yang berkenaan dengan masalah-masalah yang menyangkut siswa, kurikulum, tenaga edukatif, "
                "sarana pendidikan dan pengajaran termasuk subsidi dan bantuan pada perguruan agama tingkat RA dan "
                "Madrasah Ibtidaiyah (prasekolah dan pratama).", []),
    "PP.00.5": ("Surat-surat yang berkenaan dengan masalah-masalah yang menyangkut siswa, kurikulum, tenaga edukatif, "
                "sarana pendidikan dan pengajaran termasuk subsidi dan bantuan pada Madrasah Tsanawiyah (menengah "
                "pertama).", []),
    "PP.00.6": ("Surat-surat yang berkenaan dengan masalah-masalah yang menyangkut siswa, kurikulum, tenaga edukatif, "
                "sarana pendidikan dan pengajaran termasuk subsidi dan bantuan pada Madrasah Aliyah baik Madrasah "
                "maupun PGA.", []),
    "PP.00.7": ("Surat-surat yang berkenaan dengan masalah-masalah yang menyangkut santri, kurikulum, tenaga edukatif, "
                "sarana pendidikan dan pengajaran termasuk subsidi dan bantuan pada pondok pesantren.", []),
    "PP.00.8": ("Surat-surat yang berkenaan dengan masalah-masalah yang menyangkut mahasiswa, kurikulum, tenaga "
                "edukatif, sarana pendidikan dan pengajaran, termasuk subsidi dan bantuan pada madrasah diniyah.", []),
    "PP.00.9": ("Surat-surat yang berkenaan dengan masalah-masalah yang menyangkut mahasiswa, kurikulum, tenaga "
                "edukatif, sarana pendidikan dan pengajaran termasuk subsidi dan bantuan pada perguruan tinggi agama "
                "termasuk program pasca purna sarjana.", []),
    "PP.00.10": ("Surat-surat yang berkenaan dengan masalah-masalah yang menyangkut mahasiswa, kurikulum, tenaga "
                 "edukatif, sarana pendidikan dan pengajaran, termasuk subsidi dan bantuan pada perguruan tinggi umum "
                 "termasuk program pasca purna sarjana.", []),
    "PP.00.11": ("Surat-surat yang berkenaan dengan masalah-masalah pengembangan kurikulum, tenaga edukatif dan "
                 "sarana pendidikan di lingkungan Kementerian Agama. Ruang ini juga untuk menampung masalah PP 00.1 "
                 "s/d PP 00.11 yang termuat secara kolektif dalam satu surat.", []),
    "PP.01.1": ("Surat-surat yang berkenaan dengan masalah-masalah yang menyangkut soal evaluasi/ujian dan ijazah dari "
                "tingkat TK/RA. MI, MTsN, MA, Diniyah, Pondok Pesantren sampai Perguruan Tinggi Agama.", []),
    "PP.01.2": ("Surat-surat yang berkenaan dengan masalah-masalah yang menyangkut soal evaluasi/ujian dan ijazah "
                "tingkat TK, SD, SLTP, SLTA, dan perguruan tinggi umum.", []),
    "PP.02.1": ("Surat.-surat yang berkenaan dengan kegiatan kepenilikan pada TK/RA, SD/Ibtidaiyah dan Diniyah "
                "Awaliyah", []),
    "PP.02.2": ("Surat-surat yang berkenaan dengan kepengawasan pada SLTP/Tsanawiyah, SLTA/Aliyah, pondok pesantren "
                "dan Diniyah Wustho.", []),
    "PP.02.3": ("Surat-surat yang berkenaan dengan kegiatan pembinaan pada perguruan tinggi agama dan perguruan "
                "tinggi umum di bidang keagamaan.", []),
    "PP.03.1": ("Surat-surat yang menyangkut masalah organisasi intra maupun ekstra sekolah/siswa/mahasiswa/guru "
                "maupun orang tua murid. Contoh: OSIS, MENWA, POMD, PGRI, Musyawarah guru mata pelajaran (MGMP) PAK, "
                "Kelompok Kerja Guru (KKG) dan sebagainya.", []),
    "PP.03.2": ("Surat-surat yang menyangkut masalah pengembangan, relokasi, fisial/kelas jauh, perubahan/persamaan/"
                "penyesuaian status swasta-negeri pada perguruan agama.", []),
    "PP.04": ("Surat-surat yang berkenaan dengan pemberian beasiswa baik dari pemerintah, swasta maupun dan luar "
              "negeri, termasuk anak asuh.", []),
    "PP.05": ("Surat-surat yang berkenaan dengan:", ["uang sekolah", "uang ujian dan lain-lain yang sejenis."]),
    "PP.06": ("Surat-surat yang berkenaan dengan pengabdian terhadap masyarakat seperti:",
              ["KKN (Kuliah Kerja Nyata)", "Butsi (Badan Usaha Tenaga Sukarela Indonesia) dan kegiatan - kegiatan "
               "ektra kurikuler lainnya."]),
    "PP.07": ("Surat-surat yang menyangkut masalah perizinan belajar/mengajar bagi lembaga/instansi/orang Indonesia "
              "ke luar negeri.", []),
}

# How the code appears in the OCR layer when it differs beyond O/0 and l/I/1.
OCR_CODE = {"OT": "QT", "KP.08": "OB.", "KP.08.2": "OB.2", "PS.03.4": "1.4", "TL": None, "KS": None, "BA": "pEMBINAAN AGAMA"}

ERRATA = [
    {"code": "PS.03.4", "page": 63, "printed": "1.4", "status": "resolved",
     "reason": "printed '1.4 Pengaduan Masyarakat (non TP 5000)' right after 03.3 PENGADUAN MASYARAKAT under 03 "
               "PENGAWASAN EKSTERNAL; the structure gives 03.4"},
    {"code": "TL.02.1", "page": 61, "printed": "02.1 Surat-surat yang berhubungan dengan …", "status": "kept_as_printed",
     "reason": "no heading is printed for 02.1; the description stands in for it"},
    {"code": "KP.07.3", "page": 50, "printed": "PENYESUAIN", "status": "kept_as_printed",
     "reason": "'PENYESUAIN' for 'PENYESUAIAN' (07.4 prints PENYESUAIAN)"},
    {"code": "PP.02", "page": 72, "printed": "KEPENILIKAN", "status": "unresolved",
     "reason": "'KEPENILIKAN' in PP.02 and PP.02.1 (and in the description of PP.02.1); possibly 'KEPEMILIKAN', "
               "kept as printed"},
    {"code": "PP.00.3", "page": 69, "printed": "subsidi dari bantuan", "status": "kept_as_printed",
     "reason": "description prints 'dari' where the sibling descriptions print 'subsidi dan bantuan'"},
    {"code": "PP.00.8", "page": 70, "printed": "mahasiswa", "status": "kept_as_printed",
     "reason": "the description of MADRASAH DINIYAH speaks of 'mahasiswa'"},
]


def _norm_digits(s):
    return s.translate(str.maketrans({"O": "0", "o": "0", "l": "1", "I": "1", "i": "1"}))


def _words(s):
    return [w for w in re.findall(r"[a-z]+", s.lower()) if len(w) >= 3]


def _hit(w, words, letters):
    return w in words or w in letters or bool(difflib.get_close_matches(w, words, 1, 0.7))


def _page_text(pdf, page):
    return subprocess.run(["pdftotext", "-layout", "-f", str(page), "-l", str(page), pdf, "-"], check=True,
                          capture_output=True, text=True).stdout


def build(pdf):
    pages = {}
    problems = []
    codes = []
    seen = set()
    for group, rows in (("fasilitatif", FASILITATIF), ("substantif", SUBSTANTIF)):
        for code, label, page in rows:
            if code in seen:
                raise SystemExit(f"kemenag: duplicate {code}")
            seen.add(code)
            parts = code.split(".")
            parent = ".".join(parts[:-1]) if len(parts) > 1 else None
            if parent and parent not in seen:
                raise SystemExit(f"kemenag: {code} before its parent")
            if not SOURCE_PAGES[0] <= page <= SOURCE_PAGES[1]:
                raise SystemExit(f"kemenag: {code} page {page}")
            text = pages.setdefault(page, _page_text(pdf, page))
            # code in the OCR layer
            want = OCR_CODE.get(code, parts[0] + "." if len(parts) == 1 else ".".join(parts[1:]))
            if want is not None:
                if _norm_digits(want).replace(" ", "") not in _norm_digits(text).replace(" ", ""):
                    problems.append(f"kemenag: code {code} ({want!r}) not in the OCR of p. {page}")
            # heading words in the OCR layer
            ocr_words = set(_words(text))
            letters = re.sub(r"[^a-z]", "", text.lower())
            lw = _words(label)
            hits = sum(1 for w in lw if _hit(w, ocr_words, letters))
            if lw and hits / len(lw) < 0.7:
                problems.append(f"kemenag: heading of {code} {label!r}: {hits}/{len(lw)} words in the OCR of "
                                f"p. {page}")
            row = {"code": code, "level": len(parts), "parent": parent, "group": group, "label": label,
                   "page": page}
            if code in PP_DESCRIPTIONS:
                desc, items = PP_DESCRIPTIONS[code]
                dw = _words(desc + " " + " ".join(items))
                nxt = pages.setdefault(page + 1, _page_text(pdf, page + 1))  # descriptions may run onto the next page
                both = text + "\n" + nxt
                hits = sum(1 for w in dw if _hit(w, set(_words(both)), re.sub(r"[^a-z]", "", both.lower())))
                if hits / len(dw) < 0.8:
                    problems.append(f"kemenag: description of {code}: {hits}/{len(dw)} words in OCR")
                row["description"] = desc
                if items:
                    row["items"] = items
            codes.append(row)
    if problems:
        raise SystemExit("\n".join(problems))
    # numbering: secondaries from 00, tertiaries from 1, no gaps
    kids = {}
    for r in codes:
        kids.setdefault(r["parent"], []).append(r["code"])
    for parent, ks in kids.items():
        if parent is None:
            continue
        nums = [int(k.split(".")[-1]) for k in ks]
        start = 0 if "." not in parent else 1
        if nums != list(range(start, start + len(nums))):
            raise SystemExit(f"kemenag: children of {parent} numbered {nums}")
    for r in codes:
        r["children"] = len(kids.get(r["code"], []))
    for e in ERRATA:
        if e["code"] not in seen:
            raise SystemExit(f"kemenag: erratum for unknown code {e['code']}")
    order = ("code", "level", "parent", "group", "label", "description", "items", "children", "page")
    return {
        "scheme": "kemenag",
        "title": "Pola klasifikasi surat (klasifikasi arsip) Kementerian Agama",
        "regulation": {
            "type": "Keputusan Menteri Agama", "number": "44 Tahun 2010",
            "title": "Pedoman Penataan Kearsipan di Lingkungan Kementerian Agama",
            "set": "2010-04-23", "in_force": "2010-04-23",
            "replaces": "Keputusan Menteri Agama Nomor 10 Tahun 2005 tentang Petunjuk Pelaksanaan Sistem Kearsipan "
                        "Dinamis di Lingkungan Departemen Agama (Diktum KETIGA)",
            "part": "Lampiran BAB III B.2.a Klasifikasi, 'Rincian klasifikasi': 1) Klasifikasi arsip fasilitatif, "
                    "2) Klasifikasi Arsip Substantif",
            "edition": "Ditjen Bimas Islam printing, 2011 (printed pages 35-67)",
        },
        "code_format": "Two capital letters for the main subject (pokok masalah), then a two-digit sub-subject from 00 "
                       "(sub masalah) and a sub-sub-subject from 1 (sub-sub masalah), joined by dots: PP.00.5. "
                       "How a letter number combines it with other parts is set by the Kemenag tata naskah dinas "
                       "(PMA 12/2026), not by this classification.",
        "transcription": "Read on the page images of a 100-dpi scan; headings as printed with word spacing "
                         "normalised and words split over two lines joined. Descriptions only for PP.",
        "retention": None,
        "codes": [{k: r[k] for k in order if k in r} for r in codes],
        "errata": ERRATA,
    }
