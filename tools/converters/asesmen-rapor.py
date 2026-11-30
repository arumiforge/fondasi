#!/usr/bin/env python3
"""Build the data set `asesmen-rapor`: the official assessment and report-card rules that an internal grades-and-report
tool needs (catalog feature ADM-11, docs/school-admin.md).

Sources (SOURCE.txt in sources/asesmen-rapor/; two PDFs are reused from sources/mapel/):
  PPA   Panduan Pembelajaran dan Asesmen, Edisi Revisi Tahun 2025 (Edisi Revisi Ke-3, Juli 2025), BSKAP
        Kemendikdasmen: assessment forms, achievement criteria, processing into the final grade, report sections and
        templates per level, promotion and graduation. A guide (not a regulation): where it leaves a choice to the
        school or teacher, the set says so (`school_decides`).
  P21   Permendikbudristek 21/2022, Standar Penilaian Pendidikan (2022-04-26; still in force: no replacement found).
  P10   Permendikdasmen 10/2025, Standar Kompetensi Lulusan (2025-06-10): the 8 dimensi profil lulusan and the
        graduate competency descriptions per level.
  P13   Permendikdasmen 13/2025 (sources/mapel/): kokurikuler competencies (Pasal 17) and the assessment of
        ekstrakurikuler (Lampiran).
  KMA   KMA 1503/2025 (sources/mapel/), Lampiran I and II BAB IV C: madrasah. Scanned: read on page images.
  PK    Panduan Kokurikuler 2025 (BSKAP), BAB III §2–3: assessment and semester report guidance.

Everything below is transcribed as printed. Every Indonesian text unit from P21, P10, P13 and PPA is checked against
the PDF text layer (letters and digits, running heads and page numbers removed so text runs across pages); KMA text
was read on 110-dpi page images (no text layer). The worked examples of the guide are recomputed; printed results that
differ are kept and listed in `errata` (F-031). The script stops on any mismatch, then writes
data/asesmen-rapor/asesmen-rapor.json:

  python3 -I tools/converters/asesmen-rapor.py sources/asesmen-rapor data
"""
import hashlib
import json
import os
import re
import subprocess
import sys

FILES = {
    "PK": ("asesmen-rapor", "1753779343_manage_file.pdf",
           "340d1fc4ffb35572acc4da8b452fb295161021a2147e948f54f76ebf77f7ee46"),
    "PPA": ("asesmen-rapor", "Panduan_Pembelajaran_dan_Asesmen_Edisi_Revisi_2025.pdf",
            "922cfc46ad344a02dbaf836aa5295c4ecc83e9c6fd408710363d450810d2eb59"),
    "P21": ("asesmen-rapor", "Permendikbudristek_No_21_Tahun_2022_Standar_Penilaian_Pendidikan.pdf",
            "cd412d083cf5dbfe7dc0b05c41f536d378d7fcaa9fc2421b92f2124e7b732fc9"),
    "P10": ("asesmen-rapor", "Permendikdasmen_No_10_Tahun_2025_Standar_Kompetensi_Lulusan.pdf",
            "08a07d2facbdb41a134a054b033e7eb6890e81d59c90299cc00c1f04b949c1ad"),
    "P13": ("mapel", "Permendikdasmen_No_13_Tahun_2025_Perubahan_Permendikbudristek_12_2024_Kurikulum.pdf",
            "2fab2e91fc07efd3243b83c6bec383b6997083079fcada9b13359f4aff357325"),
    "KMA": ("mapel", "KMA_No_1503_Tahun_2025_Pedoman_Implementasi_Kurikulum_Madrasah.pdf",
            "3d523b12ed975efefe3c9b90fd9a9765bc58c2d1996ae7318fbc009544d25527"),
}
SOURCES = {
    "PPA": {"title": "Panduan Pembelajaran dan Asesmen Pendidikan Anak Usia Dini, Jenjang Pendidikan Dasar, dan "
                     "Jenjang Pendidikan Menengah, Edisi Revisi Tahun 2025",
            "edition": "Edisi Revisi Ke-3, Juli 2025", "issuer": "Badan Standar, Kurikulum, dan Asesmen Pendidikan "
            "(BSKAP), Kementerian Pendidikan Dasar dan Menengah", "kind": "guide",
            "pages": "PDF page = printed page + 8"},
    "P21": {"title": "Peraturan Menteri Pendidikan, Kebudayaan, Riset, dan Teknologi Nomor 21 Tahun 2022 tentang "
                     "Standar Penilaian Pendidikan pada Pendidikan Anak Usia Dini, Jenjang Pendidikan Dasar, dan "
                     "Jenjang Pendidikan Menengah", "set": "2022-04-26", "promulgated": "2022-04-28",
            "gazette": "BN 2022/460", "kind": "regulation"},
    "P10": {"title": "Peraturan Menteri Pendidikan Dasar dan Menengah Nomor 10 Tahun 2025 tentang Standar Kompetensi "
                     "Lulusan pada Pendidikan Anak Usia Dini, Jenjang Pendidikan Dasar, dan Jenjang Pendidikan "
                     "Menengah", "set": "2025-06-10", "kind": "regulation",
            "revokes": "Permendikbudristek 5/2022",
            "note": "E-signed copy: the promulgation date and gazette number are blank in the PDF (filled by the "
                    "e-signature); JDIH Kota Surabaya lists promulgation 2025-06-13, BN 2025/410."},
    "P13": {"title": "Peraturan Menteri Pendidikan Dasar dan Menengah Nomor 13 Tahun 2025 tentang Perubahan atas "
                     "Permendikbudristek Nomor 12 Tahun 2024 tentang Kurikulum", "set": "2025-07-11",
            "promulgated": "2025-07-15", "gazette": "BN 2025/503", "kind": "regulation",
            "file": "sources/mapel/ (shared with the set mapel)"},
    "KMA": {"title": "Keputusan Menteri Agama Nomor 1503 Tahun 2025 tentang Perubahan atas KMA Nomor 450 Tahun 2024 "
                     "tentang Pedoman Implementasi Kurikulum pada RA, MI, MTs, MA, dan MAK", "set": "2025-09-22",
            "kind": "decree", "file": "sources/mapel/ (shared with the set mapel); scanned, read on page images",
            "published_copy": "https://sulteng.kemenag.go.id/files/show/20251020162801surat-penyampaian-kma-"
                              "kurikulum-2025%2Blampiran_compressed-tzR.pdf",
            "note": "Madrasah assessment wording follows the Ditjen Pendis circulation published by Kanwil Kemenag "
                    "Sulawesi Tengah (printed p. 68). See SOURCE.txt for two differences from the stored scan."},
    "PK": {"title": "Panduan Kokurikuler Pendidikan Anak Usia Dini, Jenjang Pendidikan Dasar, dan Jenjang "
                    "Pendidikan Menengah", "year": 2025, "kind": "guide", "issuer": "BSKAP, Kemendikdasmen",
           "url": "https://kurikulum.kemendikdasmen.go.id/file/1753779343_manage_file.pdf",
           "file": FILES["PK"][1], "sha256": FILES["PK"][2], "pages": "PDF page = printed page + 6"},
}

KOKURIKULER_GUIDANCE = [
    ("formatif", 61, "Asesmen formatif digunakan untuk memantau efektifitas strategi pembelajaran",
     "Gunakan asesmen formatif untuk memantau pemahaman murid dan memberi umpan balik selama kegiatan."),
    ("sumatif", 61, "Asesmen sumatif pada kokurikuler mengacu pada alur perkembangan delapan dimensi profil lulusan",
     "Nilai hasil kegiatan secara sumatif dengan mengacu pada alur perkembangan dimensi profil lulusan."),
    ("lintas_disiplin", 61, "Hasil asesmen dari bentuk ini dapat diintegrasikan pada nilai di intrakurikuler",
     "Hasil asesmen kegiatan lintas disiplin dapat masuk ke nilai intrakurikuler mata pelajaran terkait."),
    ("pelaporan", 62, "Pelaporan berisi deskripsi tentang kegiatan yang dilakukan murid dalam kokurikuler",
     "Isi kolom Kokurikuler dengan deskripsi kegiatan murid dan pencapaian pada dimensi profil lulusan yang dipilih."),
    ("pelaporan_paud", 62, "dapat diintegrasikan dalam deskripsi elemen CP yang paling terkait",
     "Untuk PAUD, masukkan hasil kegiatan yang terintegrasi ke deskripsi elemen CP yang paling terkait. "
     "Jika kegiatannya terpisah, rapor dapat memakai kolom Kokurikuler tersendiri."),
    ("cakupan_semester", 62, "dalam rapor mencakup seluruh kegiatan kokurikuler yang dilakukan dalam tiap semester",
     "Rangkum seluruh kegiatan dalam satu deskripsi per semester, termasuk bila ada lebih dari satu kegiatan."),
    ("deskripsi", 62, "Menggunakan bahasa yang positif dan edukatif",
     "Deskripsikan pencapaian dimensi secara ringkas dengan bahasa yang positif dan edukatif."),
]

# Printing errors (F-031), kept as printed; each `printed` must occur in the data and on its page.
ERRATA = [
    {"doc": "PPA", "page": 66, "printed": "Angka 83% didapat dari jumlah tujuan pembelajaran yang tercapai dibagi "
     "dengan total jumlah tujuan pembelajaran.", "status": "unresolved",
     "reason": "The text explains Edo's result as 83%, but its table prints 75 for Edo (3 of 4 goals = 75%)."},
    {"doc": "PPA", "page": 73, "printed": "74,5", "status": "resolved",
     "reason": "Edo's NA Sumatif is printed 74,5 (table and report line); the mean of 80, 76, 60 and 83 is 74,75."},
    {"doc": "PPA", "page": 71, "printed": "Terdapat 2 opsi dalam menyusun deskripsi capaian kompetensi pada rapor, "
     "ketiga opsi tersebut sebagai berikut.", "status": "resolved",
     "reason": "'2 opsi' then 'ketiga opsi'; two options follow (1 and 2), so 'kedua' is meant."},
    {"doc": "PPA", "page": 71, "printed": "ditantai", "status": "resolved", "reason": "'ditantai' for 'ditandai'."},
    {"doc": "PPA", "page": 77, "printed": "3. Mekanisme Kelulusan", "status": "resolved",
     "reason": "Section numbers jump from '1. Mekanisme Kenaikan Kelas' to '3. Mekanisme Kelulusan' (no 2)."},
]

# ------------------------------------------------------------------ P10: graduate profile (SKL)

DIMENSIONS = [  # Pasal 4 ayat (1) huruf a–h and ayat (2)–(9)
    ("a", "keimanan_ketakwaan", "keimanan dan ketakwaan terhadap Tuhan Yang Maha Esa",
     "Dimensi keimanan dan ketakwaan terhadap Tuhan Yang Maha Esa sebagaimana dimaksud pada ayat (1) huruf a mengacu "
     "pada individu yang memiliki keyakinan dan mengamalkan ajaran agama/kepercayaannya, berakhlak mulia, serta "
     "menjaga hubungan dengan Tuhan Yang Maha Esa, sesama manusia, dan lingkungan."),
    ("b", "kewargaan", "kewargaan",
     "Dimensi kewargaan sebagaimana dimaksud pada ayat (1) huruf b mengacu pada individu yang bangga akan identitas "
     "dan budayanya, menghargai keberagaman, menjaga persatuan bangsa, menaati aturan bernegara dan bermasyarakat, "
     "serta menjaga keberlanjutan kehidupan, lingkungan, dan harmoni antarbangsa."),
    ("c", "penalaran_kritis", "penalaran kritis",
     "Dimensi penalaran kritis sebagaimana dimaksud pada ayat (1) huruf c mengacu pada individu yang memiliki rasa "
     "ingin tahu, mampu berpikir logis dan analitis, serta mampu menganalisis dan menyelesaikan permasalahan, "
     "berargumentasi logis, dan memanfaatkan literasi dan numerasi untuk memecahkan masalah."),
    ("d", "kreativitas", "kreativitas",
     "Dimensi kreativitas sebagaimana dimaksud pada ayat (1) huruf d mengacu pada individu yang mampu berperilaku "
     "produktif, menciptakan inovasi, dan merumuskan solusi bagi permasalahan di sekitarnya."),
    ("e", "kolaborasi", "kolaborasi",
     "Dimensi kolaborasi sebagaimana dimaksud pada ayat (1) huruf e mengacu pada individu yang membiasakan diri "
     "untuk peduli dan berbagi, serta membangun kerja sama dengan berbagai kalangan di lingkungan sekitar."),
    ("f", "kemandirian", "kemandirian",
     "Dimensi kemandirian sebagaimana dimaksud pada ayat (1) huruf f mengacu pada individu yang mampu bertanggung "
     "jawab, berinisiatif, dan beradaptasi dalam pembelajaran dan pengembangan diri."),
    ("g", "kesehatan", "kesehatan",
     "Dimensi kesehatan sebagaimana dimaksud pada ayat (1) huruf g mengacu pada individu yang menjalankan pola hidup "
     "bersih dan sehat berdasarkan pemahaman tentang kebugaran, kesehatan fisik dan mental, dan berkontribusi secara "
     "positif terhadap lingkungannya."),
    ("h", "komunikasi", "komunikasi",
     "Dimensi komunikasi sebagaimana dimaksud pada ayat (1) huruf h mengacu pada individu yang memiliki kemampuan "
     "menyimak, membaca, berbicara, dan menulis dengan baik dan benar, sesuai etika dalam beragam konteks dan moda."),
]
DIMENSIONS_INTRO = ("Standar Kompetensi Lulusan mencakup 8 (delapan) dimensi profil lulusan yang harus dikuasai pada "
                    "akhir setiap jenjang pendidikan, yaitu:")

SKL_LEVELS = [
    {"level": "PAUD", "ref": "Pasal 5 ayat (3) dan (4)",
     "applies_to": "pendidikan anak usia dini",
     "intro": "Aspek perkembangan anak sebagaimana dimaksud pada ayat (3) dirumuskan secara terpadu dalam bentuk "
              "deskripsi capaian perkembangan yang terdiri atas:",
     "aspects": ["nilai agama dan akhlak mulia;", "nilai Pancasila;", "fisik motorik;", "kognitif;", "bahasa; dan",
                 "sosial emosional."],
     "competencies": [
         "mengenal ajaran agama yang dianut dan mempraktikkan ibadah sesuai agama/ kepercayaannya, menunjukkan "
         "perilaku akhlak mulia dalam kehidupan sehari-hari melalui sikap kasih sayang, kejujuran, keadilan, dan "
         "tanggung jawab dalam berinteraksi dengan sesama dengan bimbingan orang dewasa, serta mengenal konsep "
         "hubungan dengan Tuhan Yang Maha Esa, sesama manusia, dan lingkungan sekitarnya;",
         "mengenali identitas diri, mengetahui kebiasaan di keluarga, satuan pendidikan, dan masyarakat, mengetahui "
         "aturan sederhana dalam kehidupan sehari-hari, mengenali pentingnya menjaga lingkungan, mengetahui dirinya "
         "merupakan bagian dari warga Indonesia, serta mengetahui keberadaan negara lain di dunia;",
         "memiliki rasa ingin tahu, mengenali persamaan dan perbedaan berbagai objek dan situasi, mampu menyelesaikan "
         "masalah sederhana, dan menggunakan praliterasi dan pranumerasi yang terkait dengan diri sendiri dan "
         "lingkungan terdekat;",
         "menunjukkan daya imajinasi dan proses berpikir fleksibel melalui tindakan dan/atau karya sederhana yang "
         "dihasilkan sesuai dengan perkembangan kognitif, afektif, serta keterampilan motorik halus dan kasar;",
         "mengenali sikap peduli, berbagi, dan bekerja sama dengan teman sebaya melalui bimbingan dalam kegiatan "
         "bermain dan interaksi di lingkungan satuan pendidikan dan keluarga;",
         "menunjukkan sikap bertanggung jawab dalam kegiatan pembelajaran dan pengembangan diri serta menunjukkan "
         "usaha untuk mencapai tahapan perkembangannya secara terbimbing;",
         "mengenal dan memiliki kebiasaan hidup bersih dan sehat dengan menjaga kebugaran, kesehatan fisik dan mental, "
         "serta mengenal pentingnya kesehatan lingkungan; dan",
         "mengenali kemampuan menyimak, berbicara, pramembaca dan pramenulis dalam konteks pengalaman pribadi dan "
         "hubungan sosial dengan menggunakan berbagai moda komunikasi verbal dan nonverbal."]},
    {"level": "SD", "ref": "Pasal 7",
     "applies_to": "sekolah dasar/madrasah ibtidaiyah/sekolah dasar luar biasa/paket A/bentuk lain yang sederajat",
     "intro": "dirumuskan secara terpadu dalam bentuk deskripsi kompetensi yang terdiri atas:",
     "competencies": [
         "membiasakan diri dalam mengamalkan ajaran agama/kepercayaan yang dianut dan melaksanakan ibadah secara "
         "mandiri sesuai agamanya, berperilaku sesuai akhlak mulia dengan menunjukkan sikap kasih sayang, kejujuran, "
         "keadilan, dan tanggung jawab dalam kehidupan sehari-hari, serta memahami konsep hubungan dengan Tuhan Yang "
         "Maha Esa, sesama manusia, dan lingkungan sekitarnya;",
         "mengenal dan mengekspresikan identitas diri dan budayanya, menghargai keragaman masyarakat dan budaya "
         "nasional serta mengenal budaya global, melakukan interaksi antarbudaya, dan mengklarifikasi prasangka dan "
         "stereotip, menaati aturan, serta berpartisipasi untuk menjaga Negara Kesatuan Republik Indonesia;",
         "memiliki rasa ingin tahu, mampu menganalisis permasalahan dan gagasan sederhana, menyampaikan argumentasi "
         "secara logis, mampu memilah informasi yang relevan, membuat keputusan yang tepat, dan menggunakan literasi "
         "dan numerasi dalam menyelesaikan masalah dalam kehidupan;",
         "menunjukkan kemampuan menyampaikan gagasan dan membuat tindakan dan/atau karya sederhana yang kreatif, serta "
         "menemukan alternatif solusi dalam menyelesaikan permasalahan di lingkungan sekitar;",
         "menunjukkan sikap peduli dan perilaku berbagi, serta bekerja sama antarsesama dengan bimbingan di lingkungan "
         "satuan pendidikan dan keluarga;",
         "menunjukkan sikap bertanggung jawab dan kemampuan mengatur diri dalam pembelajaran dan pengembangan diri, "
         "serta menunjukkan usaha untuk meningkatkan kemampuannya;",
         "berperilaku hidup bersih dan sehat secara mandiri berdasarkan prinsip kebugaran, kesehatan fisik dan mental, "
         "serta menjaga kesehatan lingkungan; dan",
         "memiliki kemampuan menyimak, berbicara, membaca, dan menulis dengan baik dan benar sesuai dengan etika dalam "
         "konteks pengalaman pribadi, interaksi sosial, dan tema pengetahuan, dengan menggunakan berbagai moda "
         "komunikasi verbal dan nonverbal."]},
    {"level": "SMP", "ref": "Pasal 8",
     "applies_to": "sekolah menengah pertama/madrasah tsanawiyah/sekolah menengah pertama luar biasa/paket B/bentuk "
                   "lain yang sederajat",
     "intro": "dirumuskan secara terpadu dalam bentuk deskripsi kompetensi yang terdiri atas:",
     "competencies": [
         "memahami dan mengamalkan ajaran agama/kepercayaan yang dianut dengan kesadaran, menunjukkan perilaku akhlak "
         "mulia dalam kehidupan sosial dengan mengembangkan sikap kasih sayang, kejujuran, keadilan, dan tanggung jawab "
         "secara konsisten dalam kehidupan pribadi dan sosial, menjaga keseimbangan antara pengetahuan dan moralitas "
         "serta membangun hubungan dengan Tuhan Yang Maha Esa, sesama manusia, dan lingkungan sekitarnya;",
         "mengekspresikan dan bangga terhadap identitas diri dan budayanya, menghargai keragaman masyarakat, budaya "
         "nasional dan budaya global, terbiasa melakukan interaksi antarbudaya, menolak stereotip dan diskriminasi, "
         "menaati aturan, serta berpartisipasi aktif untuk menjaga Negara Kesatuan Republik Indonesia;",
         "memiliki rasa ingin tahu, mampu menganalisis permasalahan dan gagasan, serta menyampaikan argumentasi logis "
         "yang terstruktur, mampu memprioritaskan informasi berdasarkan relevansi, membuat keputusan yang tepat dengan "
         "mempertimbangkan berbagai sudut pandang, dan menggunakan literasi dan numerasi untuk menyelesaikan "
         "permasalahan dalam kehidupan;",
         "menunjukkan kemampuan mengembangkan gagasan inovatif, menciptakan tindakan dan/atau karya kreatif yang "
         "kompleks, serta menemukan berbagai alternatif solusi dalam menyelesaikan permasalahan di lingkungan sekitar;",
         "menunjukkan kebiasaan sikap peduli dan perilaku berbagi, serta bekerja sama dalam kelompok yang beragam di "
         "lingkungan satuan pendidikan;",
         "menunjukkan sikap bertanggung jawab, berinisiatif dalam pembelajaran dan pengembangan diri, serta melakukan "
         "refleksi untuk meningkatkan kemampuannya;",
         "membiasakan diri dan mengajak orang lain untuk hidup bersih dan sehat, memahami pentingnya kebugaran serta "
         "kesehatan fisik dan mental, serta berperan aktif dalam menjaga kesehatan lingkungan; dan",
         "mampu menyimak, berbicara, membaca, dan menulis untuk memahami, menganalisis, dan mengkomunikasikan gagasan "
         "secara lisan maupun tulisan dengan baik dan benar sesuai dengan etika dalam konteks pengalaman pribadi, "
         "hubungan sosial, dan ilmu pengetahuan, dengan memanfaatkan berbagai moda komunikasi verbal dan nonverbal "
         "secara efektif."]},
    {"level": "SMA", "ref": "Pasal 10 ayat (3)",
     "applies_to": "sekolah menengah atas/madrasah aliyah/sekolah menengah atas luar biasa/paket C/bentuk lain yang "
                   "sederajat",
     "intro": "dirumuskan secara terpadu dalam bentuk deskripsi kompetensi yang terdiri atas:",
     "competencies": [
         "memahami, menghayati, dan mengamalkan ajaran agama/kepercayaan yang dianut dengan penuh kesadaran serta "
         "menunjukkan perilaku akhlak mulia yang mencerminkan kedewasaan moral dan spiritual, menginternalisasi nilai "
         "kasih sayang, kejujuran, keadilan, dan tanggung jawab dalam kehidupan pribadi, sosial, dan akademik, serta "
         "mampu menjaga keseimbangan antara ilmu pengetahuan dan moralitas serta berperan aktif dalam membangun "
         "hubungan dengan Tuhan Yang Maha Esa, sesama manusia, dan lingkungan sekitarnya;",
         "mengekspresikan dan bangga terhadap identitas diri dan budayanya, menghargai dan menempatkan keragaman "
         "masyarakat dan budaya nasional dan global secara setara dan adil, aktif melakukan interaksi antarbudaya, "
         "menolak stereotip dan diskriminasi, menaati aturan, serta berinisiatif untuk menjaga Negara Kesatuan Republik "
         "Indonesia;",
         "memiliki rasa ingin tahu, mampu menganalisis permasalahan dan gagasan yang kompleks, serta menyampaikan "
         "argumentasi logis yang didukung oleh bukti, terampil dalam memilah informasi yang valid, membuat keputusan "
         "berbasis bukti, dan menggunakan literasi dan numerasi untuk menyelesaikan permasalahan dalam kehidupan;",
         "menunjukkan perilaku produktif dalam menemukan alternatif solusi dengan menghasilkan karya inovatif terhadap "
         "permasalahan di lingkungan sekitar;",
         "menunjukkan kebiasaan sikap peduli dan perilaku berbagi secara aktif, serta bekerja sama dalam kelompok yang "
         "beragam di lingkungan satuan pendidikan dan masyarakat;",
         "menunjukkan sikap bertanggung jawab, berinisiatif, beradaptasi dalam berbagai situasi pembelajaran dan "
         "pengembangan diri, serta memiliki kebiasaan melakukan refleksi untuk meningkatkan kemampuannya;",
         "mengembangkan kesadaran untuk hidup bersih dan sehat secara konsisten, memahami dan menerapkan prinsip "
         "kebugaran serta kesehatan fisik dan mental, serta berinisiatif dalam menjaga dan meningkatkan kesehatan "
         "lingkungan; dan",
         "mampu menyimak, berbicara, membaca, dan menulis untuk memahami, menganalisis, mengevaluasi, dan "
         "mengomunikasikan gagasan secara lisan maupun tulisan dengan baik dan benar sesuai dengan etika dalam konteks "
         "bidang keilmuan, dengan menggunakan berbagai moda komunikasi verbal dan nonverbal secara reflektif."]},
    {"level": "SMK", "ref": "Pasal 11 ayat (3)",
     "applies_to": "sekolah menengah kejuruan/madrasah aliyah kejuruan/bentuk lain yang sederajat",
     "intro": "dirumuskan secara terpadu dalam bentuk deskripsi kompetensi yang terdiri atas:",
     "competencies": [
         "memahami, menghayati, dan mengamalkan ajaran agama/kepercayaan yang dianut dengan penuh kesadaran serta "
         "menunjukkan perilaku akhlak mulia yang mencerminkan kedewasaan moral dan spiritual, menginternalisasi nilai "
         "kasih sayang, kejujuran, keadilan, dan tanggung jawab dalam kehidupan pribadi, sosial, dan dunia kerja, serta "
         "mampu menjaga keseimbangan antara ilmu pengetahuan dan moralitas serta berperan aktif dalam membangun "
         "hubungan dengan Tuhan Yang Maha Esa, sesama manusia, dan lingkungan sekitarnya;",
         "mengekspresikan dan bangga terhadap identitas diri dan budayanya, menghargai dan menempatkan keragaman "
         "masyarakat dan budaya nasional dan global secara setara dan adil, aktif melakukan interaksi antarbudaya, "
         "menolak stereotip dan diskriminasi, menaati aturan, serta berinisiatif untuk menjaga Negara Kesatuan Republik "
         "Indonesia;",
         "memiliki rasa ingin tahu, mampu menganalisis permasalahan dan gagasan kompleks yang relevan dengan bidang "
         "keahliannya, serta menyampaikan argumentasi logis yang didukung oleh bukti, terampil dalam memilah informasi "
         "yang valid, membuat keputusan berbasis bukti, dan menggunakan literasi dan numerasi untuk menyelesaikan "
         "permasalahan dalam kehidupan;",
         "menunjukkan perilaku produktif dalam menemukan alternatif solusi dengan menghasilkan karya inovatif terhadap "
         "permasalahan di lingkungan sekitar dan sesuai dengan bidang keahliannya;",
         "menunjukkan kebiasaan sikap peduli dan perilaku berbagi secara aktif, serta bekerja sama dalam kelompok yang "
         "beragam di lingkungan satuan pendidikan, masyarakat, dan dunia kerja;",
         "menunjukkan sikap bertanggung jawab, berinisiatif, beradaptasi dalam berbagai situasi pembelajaran dan "
         "pengembangan diri, dan memiliki etos kerja, serta kebiasaan melakukan refleksi untuk meningkatkan kemampuan "
         "dalam bidang keahliannya;",
         "mengembangkan kesadaran untuk hidup bersih dan sehat secara konsisten, memahami dan menerapkan prinsip "
         "kebugaran serta kesehatan fisik dan mental, berinisiatif dalam menjaga dan meningkatkan kesehatan "
         "lingkungan, serta menerapkan prinsip keselamatan dan kesehatan kerja di dunia kerja; dan",
         "mampu menyimak, berbicara, membaca, dan menulis untuk memahami, menganalisis, mengevaluasi, dan "
         "mengomunikasikan gagasan secara lisan maupun tulisan dengan baik dan benar sesuai dengan etika dalam konteks "
         "yang relevan dengan bidang keahlian, serta mampu menggunakan berbagai moda komunikasi verbal dan nonverbal "
         "untuk kebutuhan dunia kerja."]},
]
SKL_FOCUS = [
    {"levels": ["SD", "SMP"], "ref": "Pasal 6 ayat (2)", "items": [
        "persiapan Murid menjadi anggota masyarakat yang beriman dan bertakwa kepada Tuhan Yang Maha Esa serta "
        "berakhlak mulia;", "penanaman karakter yang sesuai dengan nilai-nilai Pancasila; dan",
        "penumbuhan kompetensi literasi dan numerasi Murid untuk mengikuti pendidikan lebih lanjut."]},
    {"levels": ["SMA"], "ref": "Pasal 10 ayat (1)", "items": [
        "persiapan Murid menjadi anggota masyarakat yang beriman dan bertakwa kepada Tuhan Yang Maha Esa serta "
        "berakhlak mulia;", "penanaman karakter yang sesuai dengan nilai-nilai Pancasila; dan",
        "pengetahuan untuk meningkatkan kompetensi Murid agar dapat hidup mandiri dan mengikuti pendidikan lebih "
        "lanjut."]},
    {"levels": ["SMK"], "ref": "Pasal 11 ayat (1)", "items": [
        "persiapan Murid menjadi anggota masyarakat yang beriman dan bertakwa kepada Tuhan Yang Maha Esa serta "
        "berakhlak mulia;", "penanaman karakter yang sesuai dengan nilai-nilai Pancasila; dan",
        "keterampilan untuk meningkatkan kompetensi Murid agar dapat hidup mandiri dan mengikuti pendidikan lebih "
        "lanjut sesuai dengan kejuruannya."]},
]
SKL_GRADUATION = [  # Pasal 3
    {"ref": "Pasal 3 ayat (1)", "text": "Standar Kompetensi Lulusan digunakan sebagai pedoman dalam penentuan "
     "kelulusan Murid dari satuan pendidikan."},
    {"ref": "Pasal 3 ayat (2)", "text": "Penggunaan Standar Kompetensi Lulusan sebagaimana dimaksud pada ayat (1) "
     "dikecualikan bagi Murid pada pendidikan anak usia dini."},
    {"ref": "Pasal 3 ayat (3)", "text": "Dalam hal Murid berkebutuhan khusus dengan hambatan intelektual, penggunaan "
     "Standar Kompetensi Lulusan sebagaimana dimaksud pada ayat (1) mempertimbangkan kondisi dan kebutuhan Murid."},
    {"ref": "Pasal 3 ayat (4)", "text": "Kondisi dan kebutuhan Murid sebagaimana dimaksud pada ayat (3) ditentukan "
     "melalui asesmen yang dilakukan oleh ahli sesuai dengan ketentuan peraturan perundang-undangan."},
]

# ------------------------------------------------------------------ P21: Standar Penilaian

P21_RULES = [
    {"topic": "definition", "ref": "Pasal 1 angka 2", "text": "Penilaian adalah proses pengumpulan dan pengolahan "
     "informasi untuk mengetahui kebutuhan belajar dan capaian perkembangan atau hasil belajar peserta didik."},
    {"topic": "principles", "ref": "Pasal 2 ayat (1)", "text": "Penilaian hasil belajar Peserta Didik dilakukan "
     "sesuai dengan tujuan Penilaian secara berkeadilan, objektif, dan edukatif."},
    {"topic": "principles", "ref": "Pasal 2 ayat (2)", "text": "Penilaian hasil belajar secara berkeadilan "
     "sebagaimana dimaksud pada ayat (1) merupakan Penilaian yang tidak bias oleh latar belakang, identitas, atau "
     "kebutuhan khusus Peserta Didik."},
    {"topic": "principles", "ref": "Pasal 2 ayat (3)", "text": "Penilaian hasil belajar secara objektif sebagaimana "
     "dimaksud pada ayat (1) merupakan Penilaian yang didasarkan pada informasi faktual atas pencapaian perkembangan "
     "atau hasil belajar Peserta Didik."},
    {"topic": "principles", "ref": "Pasal 2 ayat (4)", "text": "Penilaian hasil belajar secara edukatif sebagaimana "
     "dimaksud pada ayat (1) merupakan Penilaian yang hasilnya digunakan sebagai umpan balik bagi Pendidik, Peserta "
     "Didik, dan orang tua untuk meningkatkan proses pembelajaran dan hasil belajar."},
    {"topic": "procedure", "ref": "Pasal 3 ayat (1)", "text": "Prosedur Penilaian hasil belajar Peserta Didik "
     "meliputi:", "items": ["perumusan tujuan Penilaian;", "pemilihan dan/atau pengembangan instrumen Penilaian;",
                            "pelaksanaan Penilaian;", "pengolahan hasil Penilaian; dan", "pelaporan hasil Penilaian."]},
    {"topic": "timing", "ref": "Pasal 6", "text": "Pelaksanaan Penilaian sebagaimana dimaksud dalam Pasal 3 ayat (1) "
     "huruf c dapat dilakukan sebelum, pada saat, dan/atau setelah pembelajaran."},
    {"topic": "processing", "ref": "Pasal 7", "text": "Pengolahan hasil Penilaian sebagaimana dimaksud dalam Pasal 3 "
     "ayat (1) huruf d dilakukan dengan menganalisis secara kuantitatif dan/atau kualitatif terhadap data hasil "
     "pelaksanaan Penilaian yang berupa angka dan/atau deskripsi."},
    {"topic": "reporting", "ref": "Pasal 8 ayat (1)", "text": "Pelaporan hasil Penilaian sebagaimana dimaksud dalam "
     "Pasal 3 ayat (1) huruf e dituangkan dalam bentuk laporan kemajuan belajar."},
    {"topic": "reporting", "ref": "Pasal 8 ayat (2)", "text": "Laporan kemajuan belajar sebagaimana dimaksud pada "
     "ayat (1) berupa laporan hasil belajar yang disusun berdasarkan pengolahan hasil Penilaian."},
    {"topic": "reporting", "ref": "Pasal 8 ayat (3)", "text": "Laporan hasil belajar sebagaimana dimaksud pada ayat "
     "(2) paling sedikit memuat informasi mengenai pencapaian hasil belajar Peserta Didik."},
    {"topic": "reporting", "ref": "Pasal 8 ayat (4)", "text": "Selain memuat informasi sebagaimana dimaksud pada ayat "
     "(3), laporan hasil belajar untuk pendidikan anak usia dini juga memuat informasi mengenai pertumbuhan dan "
     "perkembangan anak."},
    {"topic": "reporting", "ref": "Pasal 8 ayat (5)", "text": "Laporan hasil belajar sebagaimana dimaksud pada ayat "
     "(3) dan ayat (4) tertuang dalam rapor atau bentuk laporan hasil Penilaian lainnya."},
    {"topic": "forms", "ref": "Pasal 9 ayat (1)", "text": "Penilaian hasil belajar Peserta Didik dengan prosedur "
     "sebagaimana dimaksud dalam Pasal 3 sampai dengan Pasal 8 berbentuk:",
     "items": ["Penilaian formatif; dan", "Penilaian sumatif."]},
    {"topic": "forms", "ref": "Pasal 9 ayat (2)", "text": "Penilaian formatif sebagaimana dimaksud pada ayat (1) "
     "huruf a dilaksanakan pada pendidikan anak usia dini, jenjang pendidikan dasar, dan jenjang pendidikan "
     "menengah."},
    {"topic": "forms", "ref": "Pasal 9 ayat (3)", "text": "Penilaian sumatif sebagaimana dimaksud pada ayat (1) huruf "
     "b dilaksanakan pada jenjang pendidikan dasar dan jenjang pendidikan menengah."},
    {"topic": "forms", "ref": "Pasal 9 ayat (4)", "text": "Penilaian formatif sebagaimana dimaksud pada ayat (1) "
     "huruf a bertujuan untuk memantau dan memperbaiki proses pembelajaran serta mengevaluasi pencapaian tujuan "
     "pembelajaran."},
    {"topic": "forms", "ref": "Pasal 9 ayat (5)", "text": "Penilaian formatif sebagaimana dimaksud pada ayat (4) "
     "dilakukan dengan mengumpulkan informasi mengenai:", "items": [
         "Peserta Didik yang mengalami hambatan atau kesulitan belajar; dan", "perkembangan belajar Peserta Didik."]},
    {"topic": "forms", "ref": "Pasal 9 ayat (6)", "text": "Informasi sebagaimana dimaksud pada ayat (5) digunakan "
     "sebagai umpan balik bagi:", "items": [
         "Peserta Didik untuk mengembangkan kemampuan dalam memonitor proses dan kemajuan belajar sebagai bagian dari "
         "keterampilan belajar sepanjang hayat; dan",
         "Pendidik untuk merefleksikan dan meningkatkan efektivitas pembelajaran."]},
    {"topic": "forms", "ref": "Pasal 9 ayat (7)", "text": "Penilaian sumatif pada jenjang pendidikan dasar dan "
     "jenjang pendidikan menengah sebagaimana dimaksud pada ayat (3) bertujuan untuk menilai pencapaian hasil belajar "
     "Peserta Didik sebagai dasar penentuan:", "items": ["kenaikan kelas; dan", "kelulusan dari Satuan Pendidikan."]},
    {"topic": "forms", "ref": "Pasal 9 ayat (8)", "text": "Penilaian pencapaian hasil belajar Peserta Didik "
     "sebagaimana dimaksud pada ayat (7) dilakukan dengan membandingkan pencapaian hasil belajar Peserta Didik dengan "
     "kriteria ketercapaian tujuan pembelajaran."},
    {"topic": "promotion", "ref": "Pasal 10 ayat (1)", "text": "Penentuan kenaikan kelas sebagaimana dimaksud dalam "
     "Pasal 9 ayat (7) huruf a dilakukan dengan mempertimbangkan laporan kemajuan belajar yang mencerminkan pencapaian "
     "Peserta Didik pada semua mata pelajaran dan ekstrakurikuler serta prestasi lain selama 1 (satu) tahun ajaran."},
    {"topic": "graduation", "ref": "Pasal 10 ayat (2)", "text": "Penentuan kelulusan dari Satuan Pendidikan "
     "sebagaimana dimaksud dalam Pasal 9 ayat (7) huruf b dilakukan dengan mempertimbangkan laporan kemajuan belajar "
     "yang mencerminkan pencapaian Peserta Didik pada semua mata pelajaran dan ekstrakurikuler serta prestasi lain "
     "pada:", "items": ["kelas V dan kelas VI untuk sekolah dasar atau bentuk lain yang sederajat; dan",
                        "setiap tingkatan kelas untuk sekolah menengah pertama atau bentuk lain yang sederajat dan "
                        "sekolah menengah atas atau bentuk lain yang sederajat."]},
    {"topic": "mechanism", "ref": "Pasal 11", "text": "Satuan Pendidikan menetapkan mekanisme penentuan kenaikan "
     "kelas dan kelulusan dari Satuan Pendidikan berdasarkan pedoman yang ditetapkan oleh kepala unit utama yang "
     "membidangi kurikulum dan asesmen."},
    {"topic": "mechanism", "ref": "Pasal 12", "text": "Pedoman penyusunan prosedur dan bentuk Penilaian hasil belajar "
     "Peserta Didik ditetapkan oleh kepala unit utama yang membidangi kurikulum dan asesmen."},
]

# ------------------------------------------------------------------ P13: kokurikuler and ekstrakurikuler

P13_RULES = [
    {"topic": "kokurikuler_competencies", "ref": "Pasal 17 ayat (1) (Pasal 1 angka 4 of 13/2025)",
     "text": "Kompetensi sebagaimana dimaksud dalam Pasal 16 ayat (1) huruf a dirumuskan untuk memperkuat:",
     "items": ["keimanan dan ketakwaan terhadap Tuhan Yang Maha Esa;", "kewargaan;", "penalaran kritis;",
               "kreativitas;", "kolaborasi;", "kemandirian;", "kesehatan; dan", "komunikasi."]},
    {"topic": "kokurikuler_forms", "ref": "Pasal 16 ayat (2)", "text": "Kokurikuler sebagaimana dimaksud pada ayat "
     "(1) dilaksanakan dalam bentuk pembelajaran kolaboratif lintas disiplin ilmu, gerakan 7 (tujuh) kebiasaan anak "
     "Indonesia hebat, dan/atau cara lainnya."},
    {"topic": "ekstrakurikuler_assessment", "ref": "Lampiran, Ekstrakurikuler, Penilaian atau Asesmen (PDF p. 74)",
     "text": "Kinerja Peserta Didik dalam Ekstrakurikuler perlu mendapat Penilaian atau asesmen dan dideskripsikan "
             "dalam laporan hasil belajar. Kriteria keberhasilannya meliputi proses dan hasil capaian kompetensi "
             "Peserta Didik dalam Ekstrakurikuler yang dipilihnya. Penilaian atau asesmen dilakukan secara "
             "kualitatif."},
]

# ------------------------------------------------------------------ PPA: the guide


def t(page, text, **kw):
    """A printed text unit of the guide with its PDF page."""
    return dict(page=page, text=text, **kw)


PPA_SCOPE = t(10, "Panduan ini difokuskan untuk pembelajaran dan asesmen intrakurikuler, sedangkan panduan "
                  "kokurikuler disampaikan dalam dokumen terpisah.")
PPA_DIMENSIONS = t(13, "Pembelajaran mendalam difokuskan pada pencapaian delapan dimensi profil lulusan, yaitu (1) "
                       "keimanan dan ketakwaan terhadap Tuhan YME, (2) kewargaan, (3) penalaran kritis, (4) "
                       "kreativitas, (5) kolaborasi, (6) kemandirian, (7) kesehatan, dan (8) komunikasi.")

PPA_PRINCIPLES = [
    {"no": 1, "label": "Berkeadilan", **t(20, "Asesmen hasil belajar murid dilakukan sesuai dengan tujuan asesmen "
     "secara berkeadilan. Pendidik melakukan asesmen yang tidak bias oleh latar belakang, identitas, atau kebutuhan "
     "khusus murid.")},
    {"no": 2, "label": "Objektif", **t(21, "Asesmen hasil belajar murid dilakukan sesuai dengan tujuan asesmen secara "
     "objektif. Pendidik melakukan asesmen berdasarkan pada informasi faktual atas pencapaian perkembangan atau hasil "
     "belajar murid. Asesmen dilakukan secara konsisten dan berdasarkan kriteria ketercapaian yang jelas serta "
     "disepakati, bukan berdasarkan persepsi pribadi atau faktor subjektif lainnya. Asesmen fokus pada kompetensi "
     "yang ingin dicapai, dengan prosedur dan instrumen asesmen yang sahih dan reliabel.")},
    {"no": 3, "label": "Edukatif", **t(22, "Asesmen hasil belajar murid dilakukan sesuai dengan tujuan asesmen secara "
     "edukatif. Pendidik melakukan asesmen yang hasilnya digunakan sebagai umpan balik bagi pendidik, murid, dan "
     "orang tua untuk meningkatkan proses pembelajaran dan hasil belajar yang membangun, mendorong perbaikan, dan "
     "memotivasi murid untuk terus belajar. Asesmen tidak hanya menghakimi hasil, tetapi memperkuat proses "
     "belajar.")},
]

PPA_FORMS = [
    {"key": "formatif", "label": "Asesmen Formatif",
     "definition": t(44, "Asesmen formatif, yaitu asesmen yang bertujuan untuk memberikan informasi atau umpan balik "
                         "bagi pendidik dan murid untuk memperbaiki proses belajar."),
     "kinds": [
         {"label": "Asesmen di awal pembelajaran", **t(44, "Asesmen di awal pembelajaran yang dilakukan untuk "
          "mengetahui kesiapan murid untuk mempelajari materi ajar dan mencapai tujuan pembelajaran yang direncanakan. "
          "Asesmen ini termasuk dalam kategori asesmen formatif karena ditujukan untuk kebutuhan pendidik dalam "
          "merancang dan menyesuaikan pembelajaran, tidak untuk keperluan asesmen hasil belajar murid yang dilaporkan "
          "dalam rapor.")},
         {"label": "Asesmen di dalam proses pembelajaran", **t(44, "Asesmen di dalam proses pembelajaran yang "
          "dilakukan selama proses pembelajaran untuk mengetahui perkembangan murid dan sekaligus pemberian umpan "
          "balik yang cepat. Asesmen ini dapat dilakukan sepanjang atau di tengah kegiatan/langkah pembelajaran, dan "
          "dapat juga dilakukan di akhir langkah pembelajaran.")}],
     "rules": [
         t(44, "Tidak berisiko tinggi (high stake). Asesmen formatif dirancang untuk tujuan pembelajaran dan tidak "
               "seharusnya digunakan untuk menentukan nilai rapor, keputusan kenaikan kelas, kelulusan, atau "
               "keputusan-keputusan penting lainnya.", in_rapor=False),
         t(44, "Asesmen di awal tahun pembelajaran bersifat opsional, yang lebih ditekankan adalah pelaksanaan "
               "asesmen awal sebelum melaksanakan pembelajaran."),
         t(45, "Pada PAUD dan SD di Fase A, pelaksanaan asesmen formatif dapat dilakukan dengan observasi atau unjuk "
               "kerja sesuai perkembangan anak, tidak menggunakan tes tulis.")]},
    {"key": "sumatif", "label": "Asesmen Sumatif",
     "definition": t(46, "Asesmen sumatif pada jenjang pendidikan dasar dan menengah bertujuan untuk menilai "
                         "pencapaian hasil belajar murid sebagai dasar penentuan kenaikan kelas dan/atau kelulusan "
                         "dari satuan pendidikan. Penilaian pencapaian hasil belajar murid dilakukan dengan "
                         "membandingkan pencapaian hasil belajar murid dengan kriteria ketercapaian tujuan "
                         "pembelajaran. Berbeda dengan asesmen formatif, asesmen sumatif menjadi bagian dari "
                         "perhitungan penilaian di akhir semester, akhir tahun ajaran, dan/atau akhir jenjang."),
     "rules": [
         t(46, "Sementara itu, pada pendidikan anak usia dini, asesmen sumatif digunakan untuk mengetahui capaian "
               "perkembangan anak dan bukan sebagai hasil evaluasi untuk penentuan kenaikan kelas atau kelulusan."),
         t(46, "Asesmen sumatif dapat dilakukan setelah pembelajaran berakhir, misalnya pada akhir satu lingkup materi "
               "(dapat terdiri atas satu atau lebih tujuan pembelajaran), pada akhir semester. Khusus asesmen pada "
               "akhir semester, asesmen ini bersifat pilihan.", school_decides=True),
         t(54, "Asesmen sumatif juga tidak diartikan sebagai kewajiban yang harus dilakukan di tengah atau di akhir "
               "semester. Asesmen sumatif dilakukan sesuai dengan kebutuhan dan dapat dilakukan untuk satu atau lebih "
               "tujuan pembelajaran.")]},
]
PPA_DIAGNOSTIK = t(45, "Pada pendidikan khusus, pelaksanaan asesmen diagnostik dilakukan untuk menentukan fase pada "
                       "murid sehingga pembelajaran sesuai dengan kebutuhan dan karakteristik murid",
                   note="The guide names 'asesmen diagnostik' only for special education (to set the phase); for "
                        "other schools the start-of-learning assessment is a kind of formatif assessment.")
PPA_FUNCTIONS = t(47, "Asesmen dalam pembelajaran memiliki tiga fungsi utama, yaitu assessment as learning untuk "
                      "refleksi diri murid dan refleksi proses pembelajaran yang membantu murid belajar menjadi "
                      "pemelajar aktif dan mandiri, assessment for learning untuk membantu pendidik memperbaiki proses "
                      "pembelajaran, dan assessment of learning untuk menilai capaian pembelajaran murid pada akhir "
                      "pembelajaran.")
PPA_REMEDIAL = [
    t(54, "Tujuan remedial bukan hanya untuk perbaikan nilai, tetapi untuk meningkatkan capaian belajar murid. Dengan "
          "demikian, remedial tidak dilakukan dengan memberikan soal atau tugas semata, melainkan dengan memberikan "
          "pendampingan kepada murid untuk mempelajari kembali kriteria-kriteria tujuan pembelajaran yang belum "
          "tercapai."),
    t(54, "Pengayaan dapat dilakukan dengan memberikan tantangan yang berbeda dengan tingkat kompleksitas yang lebih "
          "dari murid yang lain. Pengayaan bukan berarti murid diberi soal yang lebih sulit, tetapi untuk mempertajam "
          "dan memperluas pengetahuan murid dengan berbagai referensi."),
]

PPA_CRITERIA = {
    "intro": [
        t(48, "Untuk mengetahui apakah murid telah berhasil mencapai tujuan pembelajaran, pendidik perlu menetapkan "
              "kriteria ketercapaian tujuan pembelajaran. Kriteria ini dikembangkan saat pendidik merencanakan "
              "asesmen, yang dilakukan saat pendidik menyusun perencanaan pembelajaran, baik dalam bentuk rencana "
              "pelaksanaan pembelajaran ataupun modul ajar."),
        t(48, "Kriteria ini merupakan penjelasan tentang kompetensi apa yang perlu ditunjukkan/ didemonstrasikan murid "
              "sebagai bukti (evidence) bahwa ia telah mencapai tujuan pembelajaran."),
        t(64, "Penilaian pencapaian hasil belajar murid dilakukan dengan membandingkan pencapaian hasil belajar murid "
              "dengan kriteria ketercapaian tujuan pembelajaran. Kriteria ini bukan berupa angka, melainkan kalimat "
              "yang menjelaskan penguasaan kompetensi pada tujuan pembelajaran.")],
    "approaches_text": t(48, "Dengan demikian, kriteria yang digunakan untuk menentukan apakah murid telah mencapai "
                             "tujuan pembelajaran dapat dikembangkan pendidik dengan menggunakan beberapa pendekatan, "
                             "di antaranya: 1) menggunakan deskripsi kriteria; 2) menggunakan rubrik; 3) menggunakan "
                             "skala atau interval nilai; dan 4) menggunakan persentase, atau pendekatan lainnya sesuai "
                             "dengan kebutuhan dan kesiapan pendidik dalam mengembangkannya.", school_decides=True),
    "approaches": [
        {"no": 1, "label": "Menggunakan Deskripsi Kriteria", "page": 49},
        {"no": 2, "label": "Menggunakan Rubrik", "page": 49},
        {"no": 3, "label": "Menggunakan interval nilai", "page": 51},
        {"no": 4, "label": "Menggunakan pendekatan persentase", "page": 53},
    ],
    "interval_example": {
        "page": 52, "example": True, "school_decides": True,
        "intro": t(52, "Setelah mendapatkan nilai (baik dari rubrik ataupun nilai dari tes), pendidik dan/atau satuan "
                       "pendidikan dapat menentukan interval nilai untuk menentukan ketercapaian dan tindak lanjut "
                       "sesuai dengan intervalnya. Interval nilai yang digunakan adalah sebagai berikut:"),
        "rows": [
            {"min": 0, "max": 20, "text": "Belum mencapai tujuan pembelajaran. Pendidik menanyakan kepada murid "
             "tantangan apa yang mereka hadapi (perlu remedial dengan mempelajari kembali seluruh kriteria)."},
            {"min": 21, "max": 40, "text": "Belum mencapai tujuan pembelajaran, perlu remedial dengan mempelajari "
             "kembali sebagian besar kriteria."},
            {"min": 41, "max": 60, "text": "Hampir mencapai tujuan pembelajaran, perlu remedial dengan mempelajari "
             "kembali kriteria yang diperlukan."},
            {"min": 61, "max": 80, "text": "Sudah mencapai tujuan pembelajaran"},
            {"min": 81, "max": 100, "text": "Sudah mencapai tujuan pembelajaran, perlu tantangan lebih (pengayaan)."},
        ]},
    "discretion": t(53, "Pendidik adalah sosok yang paling memahami kemajuan belajar murid sehingga pendidik perlu "
                        "memiliki kompetensi dan keleluasaan untuk melakukan asesmen agar sesuai dengan kebutuhan murid "
                        "masing- masing. Keleluasaan tersebut mencakup perancangan asesmen, waktu pelaksanaan, "
                        "penggunaan teknik dan instrumen asesmen, penentuan kriteria ketercapaian tujuan pembelajaran, "
                        "dan pengolahan hasil asesmen.", school_decides=True),
}

PPA_INSTRUMENTS = [  # p. 54
    ("Rubrik", "Pedoman yang dibuat untuk menilai dan mengevaluasi kualitas capaian kinerja murid sehingga pendidik "
     "dapat menyediakan bantuan yang diperlukan untuk meningkatkan kinerja. Rubrik juga dapat digunakan oleh pendidik "
     "untuk memusatkan perhatian pada kompetensi yang harus dikuasai. Capaian kinerja dituangkan dalam bentuk "
     "kriteria atau dimensi yang akan dinilai yang dibuat secara bertingkat dari kurang sampai terbaik."),
    ("Ceklis", "Daftar informasi, data, ciri-ciri, karakteristik, atau elemen yang dituju."),
    ("Catatan Anekdotal", "Catatan singkat hasil observasi yang difokuskan pada performa dan perilaku yang menonjol, "
     "disertai latar belakang kejadian dan hasil analisis atas observasi yang dilakukan."),
    ("Grafik Perkembangan (Kontinum)", "Grafik atau infografik yang menggambarkan tahap perkembangan belajar."),
]
PPA_TECHNIQUES = [  # p. 55
    ("Observasi", "Asesmen yang dilakukan secara berkesinambungan melalui pengamatan perilaku yang diamati secara "
     "berkala. Observasi dapat difokuskan untuk semua murid atau per individu. Observasi dapat dilakukan dalam tugas "
     "atau aktivitas rutin/harian."),
    ("Kinerja", "Asesmen yang ditujukan untuk mendemonstrasikan dan mengaplikasikan pengetahuannya ke dalam berbagai "
     "macam konteks sesuai dengan kriteria yang diinginkan. Asesmen kinerja dapat berupa praktik, menghasilkan "
     "produk, melakukan projek, atau membuat portofolio."),
    ("Projek", "Asesmen yang meliputi kegiatan perancangan, pelaksanaan, dan pelaporan, yang harus diselesaikan dalam "
     "periode/waktu tertentu."),
    ("Tes Tertulis", "Tes dengan soal dan jawaban disajikan secara tertulis untuk mengukur atau memperoleh informasi "
     "tentang kemampuan murid. Tes tertulis dapat berbentuk esai, pilihan ganda, uraian, atau bentuk-bentuk tes "
     "tertulis lainnya."),
    ("Tes Lisan", "Pemberian soal/pertanyaan agar murid dapat menjawab secara lisan dan diberikan ketika pembelajaran "
     "berlangsung."),
    ("Penugasan", "Pemberian tugas kepada murid untuk mengukur pengetahuan dan memfasilitasi murid memperoleh atau "
     "meningkatkan pengetahuan."),
    ("Portofolio", "Kumpulan dokumen hasil penilaian, penghargaan, dan karya murid dalam bidang tertentu yang "
     "mencerminkan perkembangan (reflektif-integratif) dalam kurun waktu tertentu."),
    ("Classroom Assessment Technique (CATs)", "Strategi asesmen formatif yang sederhana, cepat, dan efektif untuk "
     "mengukur pemahaman murid secara langsung selama proses pembelajaran berlangsung."),
    ("Exit ticket", "Asesmen formatif sederhana yang dilakukan di akhir pembelajaran, murid menjawab satu atau "
     "beberapa pertanyaan singkat sebelum meninggalkan kelas."),
]
PPA_TECHNIQUE_RULES = [
    t(56, "Untuk satuan PAUD dan SD Fase A, teknik asesmen tidak disarankan menggunakan tes, baik tertulis maupun "
          "lisan."),
    t(56, "Ragam bentuk asesmen yang dapat dilakukan untuk fase fondasi dan SD Fase A, antara lain: catatan anekdot, "
          "ceklis, hasil karya, portofolio, dokumentasi, dll."),
    t(56, "Pada Pendidikan Kesetaraan, asesmen muatan keterampilan dapat berbentuk observasi, demonstrasi, tes lisan, "
          "tes tulis, portofolio, dan/atau uji kompetensi pada lembaga sertifikasi dan kompetensi."),
]
PPA_SMK = [
    {"label": "Asesmen Praktik Kerja Lapangan (PKL)", "page": 56, "items": [
        "Asesmen/pengukuran terhadap capaian pembelajaran selama melaksanakan pembelajaran di dunia kerja, meliputi "
        "substansi kompetensi ataupun budaya kerja.",
        "Asesmen dilakukan oleh pembimbing PKL/ instruktur dari dunia kerja dan atau bersama dengan guru pembimbing.",
        "Hasil asesmen disampaikan pada rapor dengan mencantumkan keterangan dari dunia kerja tentang kinerja secara "
        "keseluruhan berdasarkan jurnal PKL, sertifikat, atau surat keterangan praktek kerja lapangan dari dunia "
        "kerja.",
        "Secara lebih lengkap, asesmen PKL juga dapat mengacu pada Panduan PKL.",
        "Mendorong murid berkinerja baik saat melakukan pembelajaran di dunia kerja serta memberikan kebanggaan pada "
        "murid."]},
    {"label": "Uji Kompetensi Keahlian", "page": 57, "items": [
        "Asesmen terhadap pencapaian kualifikasi jenjang 2 (dua) atau 3 (tiga) pada KKNI atau skema okupasi yang "
        "dilaksanakan di akhir masa studi oleh Lembaga Sertifikasi Profesi (LSP-P1/LSP-2/LSP-3), Panitia Teknis Uji "
        "Kompetensi (PTUK), atau satuan pendidikan yang terakreditasi bersama dengan dunia kerja.",
        "Dapat memperhitungkan paspor keterampilan (skills passport) yang diperoleh pada tahap pembelajaran "
        "sebelumnya.",
        "Dapat berupa observasi, demonstrasi, tes lisan, tes tulis, dan/atau portofolio sesuai dengan prosedur yang "
        "ditetapkan oleh dunia kerja, LSP, dan/atau PTUK.",
        "Hasil dari uji kompetensi adalah predikat capaian kompetensi sebagaimana ditetapkan oleh penyelenggara, "
        "sertifikat keahlian, kredensial mikro, atau kredensial lainnya untuk menghadapi dunia kerja."]},
    {"label": "Ujian Unit Kompetensi", "page": 57, "items": [
        "Asesmen terhadap pencapaian satu atau beberapa unit kompetensi untuk mencapai kemampuan melaksanakan satu "
        "bidang pekerjaan spesifik.",
        "Ujian Unit Kompetensi dapat mengujikan beberapa unit kompetensi yang membentuk 1 (satu) Skema Sertifikasi "
        "atau Skill Set.",
        "Ujian Unit Kompetensi dapat dilaksanakan setiap tahun atau semester oleh satuan pendidikan terakreditasi.",
        "Dapat berupa unjuk kerja (praktik demonstrasi) dan dilengkapi dengan tes tertulis, tes lisan, dan/atau "
        "portofolio.",
        "Mendorong pendidik melaksanakan pembelajaran tuntas (mastery learning) pada materi kejuruan. Pembelajaran "
        "tuntas dalam hal ini pembelajaran yang menekankan pada pemenuhan unit atau elemen kompetensi sesuai dengan "
        "SKKNI.",
        "Hasil dari ujian unit kompetensi adalah predikat capaian kompetensi sebagaimana ditetapkan oleh "
        "penyelenggara, sertifikat keahlian, kredensial mikro, dan/atau skill passport sebagai bekal menghadapi Uji "
        "Kompetensi Keahlian di akhir masa pembelajaran."]},
]

# ---- processing into the final grade (Bab 5 A)
PPA_PROCESSING = {
    "rules": [
        t(60, "Penting untuk diperhatikan bahwa pendidik tidak menggabungkan hasil asesmen formatif dan sumatif karena "
              "asesmen formatif dan sumatif memiliki fungsi yang berbeda. Asesmen formatif bertujuan untuk memberikan "
              "umpan balik pada proses sehingga asesmen formatif bukan menjadi penentu atau pembagi untuk nilai "
              "akhir."),
        t(60, "Dalam mengolah dan menentukan hasil akhir asesmen sumatif, pendidik perlu membagi asesmennya ke dalam "
              "beberapa kegiatan asesmen sumatif agar murid dapat menyelesaikan asesmen sumatifnya dalam kondisi yang "
              "optimal (tidak terburu-buru atau tidak terlalu padat). Untuk situasi ini, nilai akhir merupakan "
              "gabungan dari beberapa kegiatan asesmen tersebut."),
        t(60, "Pengolahan hasil asesmen dilakukan dengan menganalisis secara kuantitatif dan/atau kualitatif terhadap "
              "hasil asesmen. Hasil asesmen untuk setiap tujuan pembelajaran diperoleh melalui data kualitatif (hasil "
              "amatan atau rubrik) maupun data kuantitatif (berupa angka)."),
        t(61, "Asesmen sumatif dilaksanakan secara periodik setiap selesai satu atau lebih tujuan pembelajaran. Hasil "
              "asesmen perlu diolah menjadi capaian dari tujuan pembelajaran setiap murid. Hasil asesmen dapat berupa "
              "data kualitatif ataupun data kuantitatif. Pendidik diberi keleluasaan untuk mengolah data kuantitatif, "
              "baik secara rerata maupun proporsional.", school_decides=True),
        t(62, "Tujuan pembelajaran yang dicapai murid merupakan bahan yang diolah menjadi nilai akhir mata pelajaran "
              "dalam kurun waktu pelaporan (biasanya satu semester). Untuk mendapatkan nilai akhir mata pelajaran "
              "tersebut, data kuantitatif langsung diolah, sedangkan untuk deskripsi, pendidik dapat memberikan "
              "penjelasan mengenai kompetensi yang sudah dikuasai murid, dan kompetensi yang belum dikuasai, serta "
              "dapat ditambahkan tindak lanjut secara ringkas."),
        t(63, "Asumsi: satuan pendidikan menggunakan rentang nilai untuk ketercapaian tujuan pembelajaran. Rentang ini "
              "bisa sama untuk setiap mata pelajaran atau berbeda, tergantung kesepakatan para pendidik di satuan "
              "pendidikan.", school_decides=True),
        t(63, "Ketercapaian ditentukan untuk setiap tujuan pembelajaran, bukan hasil akhir pengolahan nilai sumatif per "
              "mata pelajaran. Ketidaktuntasan ditandai (*) di tujuan pembelajaran tertentu saja. Hal ini bertujuan "
              "untuk mengomunikasikan kepada orang tua dan murid tentang tujuan pembelajaran mana yang belum "
              "dituntaskan oleh murid."),
        t(63, "Jika bentuk datanya sebagai pembelajaran prasyarat serta menunjukkan progres, maka pendidik cukup "
              "mengambil angka akhir saja (pada TP 4)."),
        t(69, "Pada satuan pendidikan yang menggunakan angka dan deskripsi pada pelaporan hasil belajarnya, hasil "
              "asesmen kualitatif tersebut perlu dikuantifikasi."),
    ],
    "options_text": t(64, "Pengolahan nilai dalam panduan ini menggunakan tiga opsi, yaitu pembobotan, persentase, dan "
                          "rata rata. Opsi pembobotan dan persentase dipilih dengan ketentuan materi pembelajaran "
                          "bersifat progresif, atau berkaitan langsung.", school_decides=True),
    "options": [
        {"key": "pembobotan", "label": "Opsi Pembobotan", **t(65, "Opsi pembobotan digunakan pada materi pembelajaran "
         "yang bersifat progresif. Hal ini dikarenakan ada lingkup materi tertentu yang mempunyai tingkat kesulitan "
         "lebih sehingga perlu diberikan pembobotan yang lebih besar.")},
        {"key": "persentase", "label": "Opsi Persentase", **t(65, "Pengolahan nilai dengan sistem persentase didapat "
         "dari seberapa banyak tujuan yang telah tercapai dari beberapa ujian sumatif.")},
        {"key": "rata_rata", "label": "Opsi Rata-Rata", **t(65, "Opsi rata rata dipilih dengan ketentuan "
         "karakteristik materi pelajaran bersifat lepas pada tujuan pembelajarannya, dengan kata lain tujuan "
         "pembelajaran satu bukan menjadi dasar pengetahuan atau prasyarat untuk tujuan pembelajaran berikutnya.")},
    ],
    "qualitative_scale_example": {
        "page": 64, "example": True, "school_decides": True,
        "levels": [
            {"no": 1, "label": "Perlu bimbingan", "text": "murid masih kesulitan dan sangat bergantung pada "
             "bimbingan dalam mencapai tujuan pembelajaran dan belum siap memasuki pembelajaran lebih lanjut. Perlu "
             "direkomendasikan untuk menguatkan tujuan pembelajaran."},
            {"no": 2, "label": "Cukup", "text": "murid masih kesulitan dalam mencapai sebagian tujuan pembelajaran dan "
             "perlu menguatkan tujuan pembelajaran yang dipelajari sebelum mengikuti pembelajaran selanjutnya dengan "
             "penekanan pada aspek-aspek yang belum dikuasai."},
            {"no": 3, "label": "Baik", "text": "murid sudah menuntaskan sebagian besar indikator tujuan pembelajaran "
             "dan perlu siap mengikuti pembelajaran selanjutnya."},
            {"no": 4, "label": "Sangat baik", "text": "murid mengikuti pembelajaran selanjutnya dan dilibatkan menjadi "
             "tutor sebaya atau tantangan lebih."},
        ]},
    "closing": t(69, "Beberapa contoh proses pengolahan hasil asesmen di atas adalah inspirasi bagi pendidik. Tentunya "
                     "pendidik dapat menggunakan cara lain, namun tetap menjaga validitas dan akurasi penilaian, yang "
                     "menggambarkan perkembangan proses belajar yang telah ditempuh murid.", school_decides=True),
}

# Worked examples of the guide (fictitious pupils as printed), recomputed by check().
WORKED = [
    {"key": "interval_rubrik", "page": 53, "example": True,
     "text": "Karena kriterianya ada 4 dan skalanya ada 5 sehingga jumlah pembagi adalah 20. Jadi, 14:20 x100 = 70.",
     "scores": [4, 4, 4, 2], "scale_max": 5, "printed_result": 70},
    {"key": "per_tp", "page": 63, "example": True, "pupil": "Budi", "class_phase": "VII/D",
     "threshold": {"text": "Para pendidik menyepakati bahwa rentang nilai 0-55 belum masuk kategori ketercapaian dan "
                           "56-100 sudah masuk kategori ketercapaian.", "not_achieved_max": 55},
     "rows": [
         {"subject": "Ilmu Pengetahuan Alam (IPA)", "tp": ["55*", "75", "90", "83"], "printed_result": "75,75"},
         {"subject": "Bahasa Indonesia", "tp": ["67", "85", "53*", "68", "90", "55*", "88"], "printed_result": None},
         {"subject": "Agama", "tp": ["80", "60", "60", "87"], "printed_result": None}],
     "note": "Only the IPA row prints a final result; * marks a goal below the agreed range."},
    {"key": "pembobotan", "page": 65, "example": True, "weights": [20, 20, 20, 40],
     "scopes": ["Melakukan penjumlahan bilangan cacah", "Mengukur Panjang dengan satuan baku",
                "Menyusun dan menguraikan berbagai bangun datar", "Menyajikan data dalam bentuk diagram gambar"],
     "rows": [
         {"pupil": "Edo", "scores": [85, 83, 60, 84], "weighted_printed": [17, 17, 12, 34], "printed_result": 80},
         {"pupil": "Dayu", "scores": [64, 68, 40, 96], "weighted_printed": [13, 14, 8, 38], "printed_result": 73},
         {"pupil": "Siti", "scores": [87, 79, 80, 78], "weighted_printed": [17, 16, 16, 31], "printed_result": 80},
         {"pupil": "Lani", "scores": [90, 90, 90, 94], "weighted_printed": [18, 18, 18, 38], "printed_result": 92}],
     "note": "Each weighted part is rounded to a whole number as printed, then summed."},
    {"key": "persentase", "page": 65, "example": True, "rounding": "Pembulatan Normal", "achieved_from": 75,
     "threshold_text": "menetapkan jika murid memperoleh nilai 75 dari hasil sumatif, maka murid telah mencapai tujuan "
                       "pembelajaran.",
     "rows": [
         {"pupil": "Edo", "scores": [83, 83, 60, 84], "printed_result": 75, "printed_label": "3 dari 4 Tercapai"},
         {"pupil": "Dayu", "scores": [64, 78, 40, 80], "printed_result": 50, "printed_label": "2 dari 4 Tercapai"},
         {"pupil": "Siti", "scores": [87, 79, 80, 78], "printed_result": 100, "printed_label": "4 dari 4 Tercapai"},
         {"pupil": "Lani", "scores": [90, 90, 90, 94], "printed_result": 100, "printed_label": "4 dari 4 Tercapai"}],
     "printed_explanation": "Angka 83% didapat dari jumlah tujuan pembelajaran yang tercapai dibagi dengan total "
                            "jumlah tujuan pembelajaran."},
    {"key": "rata_rata", "page": 66, "example": True,
     "rows": [
         {"pupil": "Edo", "scores": [85, 83, 60, 84], "printed_result": 78},
         {"pupil": "Dayu", "scores": [64, 68, 80, 96], "printed_result": 77},
         {"pupil": "Siti", "scores": [87, 79, 80, 78], "printed_result": 81},
         {"pupil": "Lani", "scores": [90, 90, 90, 94], "printed_result": 91}]},
    {"key": "deskripsi_poin_penting", "page": 73, "example": True,
     "rows": [{"pupil": "Edo", "scores": [80, 76, 60, 83], "printed_result": "74,5"}],
     "note": "NA Sumatif (S) as printed; see errata."},
]

# ---- report (Bab 5 B)
PPA_REPORT_GENERAL = [
    t(70, "Pelaporan hasil asesmen dituangkan dalam bentuk laporan hasil belajar. Laporan hasil belajar paling sedikit "
          "memberikan informasi mengenai pencapaian hasil belajar murid. Satuan pendidikan perlu melaporkan hasil "
          "belajar dalam bentuk rapor."),
    t(70, "Sebagaimana diuraikan pada prinsip asesmen di atas, laporan hasil belajar hendaknya bersifat sederhana dan "
          "informatif. Laporan hasil belajar memberikan informasi capaian kompetensi oleh murid dan strategi tindak "
          "lanjut bagi pendidik, satuan pendidikan, serta orang tua untuk mendukung capaian pembelajaran."),
]
REPORT_MIN_SD_SMK = {
    "page": 73, "applies_to": ["SD/MI", "SMP/MTs", "SMA/MA", "SMK/MAK"],
    "text": "Komponen rapor murid SD/MI, SMP/MTs, SMA/MA, dan SMK/MAK atau sederajat minimal memuat informasi mengenai:",
    "items": ["Identitas murid,", "Nama satuan pendidikan,", "Kelas,", "Semester,", "Mata pelajaran,", "Nilai,",
              "Deskripsi Capaian Kompetensi,", "Deskripsi Capaian Kokurikuler,", "Kegiatan ekstrakurikuler,",
              "Ketidakhadiran,", "Catatan Wali Kelas, dan", "Tanggapan Orang Tua/Wali Murid."]}
REPORT_MIN_PAUD = {
    "page": 73, "applies_to": ["PAUD"],
    "text": "Rapor murid PAUD minimal meliputi komponen:",
    "items": ["Identitas murid,", "Nama satuan pendidikan,", "Kelompok usia,", "Semester/triwulan,",
              "Perkembangan dan pertumbuhan anak,", "Deskripsi perkembangan capaian pembelajaran,",
              "Deskripsi capaian kokurikuler, dan", "Refleksi orang tua."],
    "extra": t(73, "Pada PAUD, laporan hasil belajar dapat juga ditambahkan informasi tentang tumbuh kembang anak, "
                   "seperti informasi tentang tinggi, berat badan anak, gizi, imunisasi, dsb.")}

# The format with numbered notes (p. 70, printed 62: "Contoh format rapor SD").
REPORT_FORMAT_FIELDS = [
    (1, "identitas", "Nama Murid", "Diisi nama murid"),
    (2, "identitas", "NISN", "Diisi Nomor Induk Siswa Nasional"),
    (3, "identitas", "Sekolah", "Diisi nama satuan pendidikan"),
    (4, "identitas", "Alamat", "Diisi alamat satuan pendidikan"),
    (5, "identitas", "Kelas", "Diisi kelas yang diikuti murid"),
    (6, "identitas", "Fase", "Diisi Fase yang diikuti murid"),
    (7, "identitas", "Semester", "Diisi semester"),
    (8, "identitas", "Tahun Ajaran", "Diisi tahun ajaran"),
    (9, "intrakurikuler", "Mata Pelajaran", "Diisi mata pelajaran yang diikuti murid"),
    (10, "intrakurikuler", "Nilai Akhir", "Diisi nilai hasil belajar murid"),
    (11, "intrakurikuler", "Capaian Kompetensi", "Diisi capaian kompetensi murid sesuai dengan tujuan pembelajaran "
     "yang telah dicapai. Capaian kompetensi yang ditulis adalah capaian tujuan pembelajaran yang telah dikuasai murid, "
     "jika masih ada tujuan pembelajaran yang belum tercapai dapat ditulis setelahnya."),
    (12, "kokurikuler", "Kokurikuler", "Diisi capaian kokurikuler. Ditulis dimensi profil lulusan yang sudah "
     "diperkuat dan dimensi profil lulusan yang masih perlu penguatan."),
    (13, "ekstrakurikuler", "Ekstrakurikuler", "Diisi ekstrakurikuler yang diikuti murid"),
    (14, "ekstrakurikuler", "Keterangan", "Diisi capaian ekstrakurikuler"),
    (15, "ketidakhadiran", "Ketidakhadiran", "Diisi ketidakhadiran murid"),
    (16, "catatan_wali_kelas", "Catatan Wali Kelas", "Diisi catatan wali kelas mengenai progres perkembangan murid"),
    (17, "tanggapan_orang_tua", "Tanggapan Orang Tua/ Wali Murid", "Diisi oleh orang tua/ wali murid yang berisi "
     "komentar, kesan, dan pesan untuk sekolah/guru."),
]
REPORT_ABSENCE_ROWS = ["Sakit", "Izin", "Tanpa Keterangan"]  # each ". . . hari"
REPORT_SIGNATURES = ["Orang Tua Murid", "Kepala Sekolah", "Wali Kelas"]  # with "Tempat, Tanggal rapor"
REPORT_FORMAT_NOTES = [  # "Catatan" under the format, p. 71
    "Format rapor di atas dapat disesuaikan berdasarkan struktur kurikulum masing-masing jenjang.",
    "Deskripsi capaian kompetensi murid berisi informasi tentang kompetensi yang sudah dicapai dan kompetensi yang "
    "perlu ditingkatkan. Deskripsi ditulis menggunakan kalimat positif dan memotivasi. Deskripsi ini berdasarkan "
    "capaian murid terhadap tujuan pembelajaran yang ditetapkan per mata pelajaran",
    "Deskripsi kokurikuler berisi informasi yang menggambarkan pencapaian dimensi profil lulusan murid, "
    "menggambarkan hasil belajar secara ringkas, dan menggunakan bahasa yang positif.",
    "Jika terdapat murid yang pindah dari satuan pendidikan yang berbeda kurikulum, maka satuan pendidikan dapat "
    "mengakomodasi murid tersebut dengan menyesuaikan dengan tingkat ketercapaian tujuan pembelajaran dengan "
    "kompetensi/indikator pembelajaran pada satuan pendidikan sebelumnya.",
    "Di bagian catatan wali kelas, dapat diisi dengan pengamatan pendidik tentang capaian anak (utamanya yang terkait "
    "kepemilikan kemampuan fondasi) yang tidak terakomodasi di dalam tujuan pembelajaran yang dibangun per mata "
    "pelajaran. Bagian ini juga dapat diisikan dengan tumbuh kembang anak dan layanan kesehatan yang perlu dipenuhi "
    "dan diperhatikan orang tua/wali murid.",
]
REPORT_DESCRIPTION = {
    "intro": t(71, "Terdapat 2 opsi dalam menyusun deskripsi capaian kompetensi pada rapor, ketiga opsi tersebut "
                   "sebagai berikut."),
    "rule": t(71, "Dalam penyusunan deskripsi capaian kompetensi, pendidik harus mengidentifikasi capaian kompetensi "
                  "tertinggi dan terendah. Untuk melihat capaian kompetensi tertinggi ditandai dengan warna hijau dan "
                  "capaian kompetensi terendah ditantai dengan warna merah."),
    "options": [
        {"no": 1, "label": "Penyusunan Deskripsi Capaian Kompetensi Berdasarkan Alur Tujuan Pembelajaran", "page": 72},
        {"no": 2, "label": "Penyusunan Deskripsi Capaian Kompetensi Mengambil dari Poin-Poin Penting dari Materi yang "
                           "sudah Diberikan", "page": 73},
    ],
    "phrasing_in_examples": {
        "note": "Sentence openings used in the guide's sample reports (examples, not a rule): one sentence for what "
                "is mastered, one for what needs work.",
        "achieved": ["Menunjukkan penguasaan yang sangat baik dalam", "Menunjukkan penguasaan yang baik dalam",
                     "Mencapai kompetensi dengan sangat baik dalam hal", "Ananda sudah mampu"],
        "to_improve": ["Perlu penguatan dalam", "Perlu bimbingan dalam", "Perlu pendampingan dalam",
                       "Perlu peningkatan dalam hal", "Ananda masih perlu bimbingan dalam"]},
}
REPORT_RULES = [
    t(73, "Satuan pendidikan dan pendidik memiliki keleluasaan untuk menentukan deskripsi dalam menjelaskan makna nilai "
          "yang diperoleh murid. Satuan pendidikan memiliki keleluasaan untuk menentukan mekanisme dan format "
          "pelaporan hasil belajar kepada orang tua/wali.", school_decides=True),
    t(73, "Pelaporan hasil belajar disampaikan sekurang-kurangnya pada setiap akhir semester. Di samping itu, satuan "
          "pendidikan menyampaikan rapor murid secara berkala melalui e-rapor/dapodik. Untuk pendidikan khusus dapat "
          "menyesuaikan dengan jenjang yang ada."),
    t(74, "Pada satuan PAUD, deskripsi capaian kokurikuler dapat diintegrasikan dalam deskripsi kemajuan elemen CP "
          "murid di rapor apabila pelaksanaan kegiatan terintegrasi dengan intrakurikuler. Deskripsi capaian "
          "kokurikuler dimasukkan ke dalam elemen CP yang paling terkait dengan dimensi profil lulusan yang dipilih. "
          "Jika satuan PAUD membuat kegiatan kokurikuler yang terpisah dengan intrakurikuler, maka dapat dibuat kolom "
          "kokurikuler tersendiri di rapor.", levels=["PAUD"]),
    t(74, "Pada rapor fase A, komponen catatan direkomendasikan diisi oleh pendidik untuk menyampaikan juga terkait "
          "perkembangan kemampuan fondasi secara singkat, utamanya informasi yang tidak tersampaikan pada kolom "
          "capaian kompetensi mata pelajaran.", levels=["SD Fase A"]),
    t(74, "Ada dua pilihan dalam menyajikan rapor untuk Fase A dengan menggunakan nilai atau tanpa menggunakan nilai. "
          "Apabila satuan pendidikan ingin memilih opsi tanpa menggunakan nilai, maka deskripsi capaian kompetensi akan "
          "menggantikan fungsi angka sehingga deskripsi perlu spesifik dan mampu memberi gambaran tentang capaian hasil "
          "belajar murid secara jelas kepada orang tua.", levels=["SD Fase A"], school_decides=True),
    t(74, "Komunikasi dengan orang tua terkait kemajuan murid sebaiknya terus dilakukan sepanjang tahun ajaran dan jika "
          "mendesak, dapat disampaikan ke orang tua sebelum masa penyampaian rapor."),
    t(74, "Sebagai bahan pertimbangan, satuan pendidikan dapat juga menambahkan bentuk laporan lainnya, seperti "
          "portofolio, diskusi/konferensi, pameran karya, atau skill passport.", school_decides=True),
]
REPORT_OTHER_FORMS = [  # Lampiran 11
    ("Portofolio", 156, "Portofolio bertujuan untuk melihat perkembangan belajar murid melalui dokumentasi hasil karya "
     "murid. Isi portofolio adalah hasil karya yang dipilih oleh murid berdasarkan hasil diskusi dengan pendidik. "
     "Portofolio juga perlu dilengkapi refleksi pendidik dan murid terhadap pencapaian pembelajaran selama ini."),
    ("Diskusi/Konferensi", 157, "Diskusi/konferensi bertujuan untuk berbagi informasi capaian hasil belajar dan "
     "informasi lainnya antara pendidik, murid, dan orang tua. Diskusi/konferensi dapat dilakukan dalam suasana formal "
     "maupun informal."),
    ("Pameran Karya", 157, "Pameran karya berperan sebagai wadah komunikasi terhadap proses belajar dan juga sebagai "
     "asesmen sumatif, di mana murid dapat membagikan refleksi proses belajar, portofolio, lembar kerja, hasil "
     "tulisan, produk kesenian, dll."),
    ("Skill Passport", 158, "Skill passport merupakan catatan kompetensi yang dikuasai selama murid belajar di SMK dan "
     "dunia kerja."),
]

# Report templates of Lampiran 10 (structure only; the sample descriptions are not transcribed).
IDENT = ["Nama Murid", "NISN", "Sekolah", "Alamat", "Kelas", "Fase", "Semester", "Tahun Ajaran"]
STD_SECTIONS = ["Kokurikuler", "Ekstrakurikuler", "Ketidakhadiran", "Catatan Wali Kelas",
                "Tanggapan Orang Tua/Wali Murid"]
TEMPLATES = [
    {"key": "paud", "levels": ["PAUD"], "page": 136,
     "title": "Contoh Deskripsi Capaian Kokurikuler yang terpisah dengan Intrakurikuler",
     "identity": ["Nama Sekolah", "Nama Murid", "NIK", "Tahun Ajaran", "Semester", "Kelas", "Fase", "TInggi Badan",
                  "Berat Badan"],
     "sections": ["Nilai Agama dan Budi Pekerti", "Jati DIri",
                  "Dasar-dasar Literasi, Matematika, Sains, Rekayasa, Teknologi, dan Seni", "Kokurikuler",
                  "Refleksi Orangtua/Wali", "Informasi Mengenai Perkembangan Anak", "Kehadiran"],
     "signatures": ["Tanda Tangan Orangtua", "Guru", "Kepala Sekolah"],
     "note": "Lampiran 10 also prints the variant with kokurikuler integrated into the CP elements (no separate "
             "'Kokurikuler' heading, p. 139). Labels with capitals as printed ('TInggi', 'DIri')."},
    {"key": "sd_fase_a_tanpa_angka", "levels": ["SD Fase A"], "page": 142,
     "title": "Contoh Format Laporan Hasil Belajar (Rapor) Jenjang SD untuk Fase A",
     "subtitle": "(Opsi jika satuan pendidikan ingin langsung menggunakan deskripsi capaian kompetensi saja tanpa "
                 "memasukkan angka)",
     "identity": IDENT, "columns": ["No.", "Mata Pelajaran", "Capaian Kompetensi"], "sections": STD_SECTIONS,
     "signatures": REPORT_SIGNATURES},
    {"key": "sd", "levels": ["SD Fase A", "SD Fase B", "SD Fase C"], "page": 144,
     "title": "Contoh Format Laporan Hasil Belajar (Rapor) Jenjang SD untuk Fase A, B dan C",
     "subtitle": "(Opsi untuk fase A jika satuan pendidikan memilih memunculkan angka dan capaian kompetensi di rapor)",
     "identity": IDENT, "columns": ["No.", "Mata Pelajaran", "Nilai Akhir", "Capaian Kompetensi"],
     "sections": STD_SECTIONS, "signatures": REPORT_SIGNATURES},
    {"key": "smp", "levels": ["SMP"], "page": 146, "title": "Format Laporan Hasil Belajar (Rapor) Jenjang SMP",
     "identity": IDENT, "columns": ["No.", "Mata Pelajaran", "Nilai Akhir", "Capaian Kompetensi"],
     "sections": STD_SECTIONS, "signatures": REPORT_SIGNATURES},
    {"key": "sma_x", "levels": ["SMA kelas X"], "page": 148, "title": "Format Laporan Hasil Belajar (Rapor) Jenjang SMA",
     "identity": IDENT, "columns": ["No.", "Mata Pelajaran", "Nilai Akhir", "Capaian Kompetensi"],
     "sections": STD_SECTIONS, "signatures": REPORT_SIGNATURES},
    {"key": "sma_xi", "levels": ["SMA kelas XI"], "page": 150,
     "title": "Contoh Laporan Hasil Belajar (Rapor) Jenjang SMA",
     "identity": IDENT, "columns": ["No.", "Mata Pelajaran", "Nilai Akhir", "Capaian Kompetensi"],
     "groups": ["A. Kelompok Mata Pelajaran Wajib", "B. Kelompok Mata Pelajaran Pilihan"],
     "sections": STD_SECTIONS, "signatures": REPORT_SIGNATURES,
     "notes": [t(151, "Untuk rapor kelas XI, pada bagian B, satuan pendidikan dapat mengisi nama mapel sesuai dengan "
                      "mapel pilihan murid pada setiap semesternya.")]},
    {"key": "sdlb", "levels": ["SDLB"], "page": 152, "title": "Contoh Format Laporan Hasil Belajar (Rapor) SDLB",
     "identity": IDENT, "columns": ["No.", "Mata Pelajaran", "Nilai Akhir", "Capaian Kompetensi"],
     "parts": ["A. NILAI DAN CAPAIAN KOMPETENSI", "B. KOKURIKULER", "C. EKSTRAKULIKULER", "D. KETIDAKHADIRAN",
               "E. CATATAN WALI KELAS", "F. TANGGAPAN ORANG TUA/WALI MURID"],
     "signatures": REPORT_SIGNATURES,
     "note": "'EKSTRAKULIKULER' as printed in the part heading; the table header prints 'Ekstrakurikuler'. Subjects in "
             "the sample include 'Program Kebutuhan Khusus'."},
    {"key": "paket_a", "levels": ["Paket A"], "page": 154,
     "title": "Contoh Format Laporan Hasil Belajar (Rapor) paket A",
     "identity": IDENT, "columns": ["No.", "Mata Pelajaran/ Muatan Pemberdayaan dan Keterampilan", "Nilai Akhir",
                                    "Capaian Kompetensi"],
     "parts": ["A. Lembar Isi Mata Pelajaran"],
     "groups": ["Kelompok Mata Pelajaran Umum", "Muatan Pemberdayaan dan Keterampilan"],
     "sections": ["Ekstrakurikuler", "Ketidakhadiran", "Catatan Wali Kelas", "Tanggapan Orang Tua/Wali Murid"],
     "signatures": ["Wali Kelas"],
     "note": "No Kokurikuler section in this sample; kesetaraan carries kokurikuler through pemberdayaan and "
             "keterampilan (Permendikdasmen 13/2025 Pasal 16 ayat (3))."},
]

# ---- promotion and graduation (Bab 5 C)
PROMOTION = {
    "heading": t(74, "1. Mekanisme Kenaikan Kelas"),
    "rule": t(74, "Satuan pendidikan memiliki keleluasaan untuk menentukan kriteria dan mekanisme kenaikan kelas. "
                  "Penentuan kenaikan kelas dilakukan dengan mempertimbangkan laporan kemajuan belajar yang "
                  "mencerminkan pencapaian murid pada semua mata pelajaran dan ekstrakurikuler serta prestasi lain "
                  "selama 1 (satu) tahun ajaran. Dalam proses penentuan murid tidak naik kelas, perlu dilakukan "
                  "musyawarah para pendidik, yang mempertimbangkan keseluruhan proses belajar murid serta pendampingan "
                  "oleh pendidik dari awal tahun ajaran.", school_decides=True),
    "aspects": [
        {"no": 1, "label": "Pencapaian Kompetensi Murid", **t(75, "Penentuan kenaikan kelas dapat mempertimbangkan "
         "laporan kemajuan belajar yang mencerminkan pencapaian kompetensi murid (kesatuan pengetahuan, keterampilan, "
         "dan sikap) pada semua mata pelajaran, kokurikuler, ekstrakurikuler, serta prestasi lainnya.")},
        {"no": 2, "label": "Kehadiran", **t(75, "Tingkat kehadiran menjadi indikator kedisiplinan dan partisipasi murid "
         "dalam pembelajaran. Kehadiran yang konsisten menunjukkan komitmen dan tanggung jawab murid terhadap proses "
         "belajar. Jumlah ketidakhadiran yang menjadi pertimbangan tidak naik kelas dikembalikan pada satuan "
         "pendidikan.", school_decides=True)}],
    "rules": [
        t(75, "Selain kedua aspek di atas, satuan pendidikan dapat menambahkan kriteria lain sesuai dengan kekhasan "
              "satuan pendidikan, karakteristik murid, serta konteks sosial dan kultural di lingkungan sekolah.",
          school_decides=True),
        t(75, "Dalam hal tertentu yang memungkinkan terjadi kasus luar biasa, jika terdapat banyak mata pelajaran yang "
              "tidak tercapai oleh murid dan/atau terkait isu sikap dan karakter murid, maka satuan pendidikan dapat "
              "menetapkan mekanisme tidak naik kelas. Namun demikian, keputusan ini sebaiknya dipertimbangkan dengan "
              "tetap memperhatikan dampaknya terhadap kondisi psikologis murid."),
        t(76, "Jika satuan pendidikan memutuskan untuk tidak menaikkan kelas, maka perlu dipikirkan bentuk intervensi "
              "untuk membantu murid agar dapat berkembang."),
        t(76, "Ketercapaian belajar sebagai pertimbangan kenaikan kelas pada murid yang memiliki hambatan intelektual "
              "tidak disamakan kriterianya dengan murid pada umumnya."),
    ],
    "issues_example": [
        {"issue": "Murid mempunyai tujuan pembelajaran yang belum tuntas (ada tujuan-tujuan pembelajaran yang hasilnya "
                  "belum memenuhi pencapaian minimum).",
         "consideration": "Murid dapat dipertimbangkan naik di kelas berikutnya dengan pendampingan tambahan untuk "
                          "menyelesaikan tujuan pembelajaran yang belum tercapai/tuntas."},
        {"issue": "Murid mempunyai masalah absen/ ketidakhadiran yang banyak (banyaknya jumlah ketidakhadiran "
                  "disepakati oleh satuan pendidikan)",
         "consideration": "Dapat dipertimbangkan dengan mengetahui alasan ketidakhadiran. Jika murid tidak hadir karena "
                          "kondisi keluarga (murid yang membantu orang tua bekerja karena alasan ekonomi) atau masalah "
                          "kesehatan murid, maka dapat dipertimbangkan naik kelas dengan catatan khusus."},
        {"issue": "Keterlambatan psikologis, perkembangan, dan/atau kognitif",
         "consideration": "Murid bisa dipertimbangkan untuk naik kelas dengan catatan murid perlu mendapat bimbingan "
                          "dalam memahami pelajaran dan/atau mendapatkan layanan konseling."},
    ],
}
GRADUATION = {
    "heading": t(77, "3. Mekanisme Kelulusan"),
    "aspects": [
        {"no": 1, "label": "Pencapaian Kompetensi Murid", **t(77, "Penentuan kelulusan dapat mempertimbangkan laporan "
         "kemajuan belajar yang mencerminkan pencapaian kompetensi murid (kesatuan pengetahuan, keterampilan, dan "
         "sikap) pada semua mata pelajaran, termasuk kemampuan literasi dan numerasi, ekstrakurikuler, dan prestasi "
         "lainnya pada:"),
         "items": ["kelas V dan kelas VI untuk sekolah dasar atau bentuk lain yang sederajat; dan",
                   "setiap tingkatan kelas untuk sekolah menengah pertama atau bentuk lain yang sederajat dan sekolah "
                   "menengah atas atau bentuk lain yang sederajat."]},
        {"no": 2, "label": "Ujian yang Diselenggarakan oleh Satuan Pendidikan", **t(77, "Ujian yang diselenggarakan oleh "
         "satuan pendidikan merupakan penilaian hasil belajar yang bertujuan untuk menilai pencapaian hasil belajar "
         "murid untuk semua mata pelajaran. Ujian dapat dilaksanakan pada semester ganjil dan/atau semester genap pada "
         "akhir jenjang dengan mempertimbangkan ketuntasan capaian pembelajaran di setiap mata pelajaran."),
         "eligibility": "Murid yang mengikuti ujian yang diselenggarakan oleh satuan pendidikan harus telah berada pada "
                        "tahun terakhir di masing-masing jenjang atau program paket kesetaraan dan memiliki laporan "
                        "lengkap penilaian hasil belajar seluruh program pembelajaran yang telah ditempuh pada jenjang "
                        "pendidikan tersebut.",
         "forms_text": "Bentuk ujian yang diselenggarakan oleh satuan pendidikan dapat berupa:",
         "forms": ["portofolio;", "penugasan;", "tes tertulis; dan/atau",
                   "bentuk kegiatan lain yang ditetapkan Satuan Pendidikan sesuai dengan kompetensi yang diukur "
                   "berdasarkan Standar Nasional Pendidikan."]},
        {"no": 3, "label": "Kehadiran", **t(77, "Tingkat kehadiran menjadi indikator kedisiplinan dan partisipasi murid "
         "dalam pembelajaran. Kehadiran yang konsisten menunjukkan komitmen dan tanggung jawab murid terhadap proses "
         "belajar. Jumlah ketidakhadiran yang menjadi pertimbangan kelulusan dikembalikan pada satuan pendidikan.",
         school_decides=True)}],
    "rules": [
        t(78, "Murid dinyatakan lulus dari satuan/program pendidikan setelah menyelesaikan seluruh program pembelajaran "
              "dan mengikuti ujian yang diselenggarakan oleh satuan pendidikan. Kelulusan murid sebagaimana dimaksud, "
              "ditetapkan oleh satuan/program pendidikan yang bersangkutan.", school_decides=True),
        t(78, "Murid yang dinyatakan lulus dari satuan pendidikan diberikan ijazah."),
        t(78, "Ijazah diberikan pada akhir semester genap pada setiap akhir jenjang oleh satuan pendidikan "
              "terakreditasi. Pengolahan dalam menentukan nilai ijazah diserahkan kepada satuan pendidikan. Ketentuan "
              "mengenai ijazah dilaksanakan sesuai dengan ketentuan peraturan perundang-undangan.",
          school_decides=True),
        t(78, "Tidak ada mekanisme kelulusan pada satuan PAUD."),
    ],
}

# ------------------------------------------------------------------ KMA 1503/2025 (madrasah), read on page images

MADRASAH = {
    "source": "KMA 1503/2025",
    "read_from_image": True,
    "dimensions": {"page": 13, "ref": "Lampiran I, Kerangka Dasar Kurikulum (G. Pendekatan Pembelajaran Mendalam)",
                   "text": "Pembelajaran Mendalam difokuskan pada pencapaian delapan dimensi Profil Lulusan, yaitu (1) "
                           "keimanan dan ketakwaan kepada Tuhan YME, (2) kewargaan, (3) penalaran kritis, (4) "
                           "kreativitas, (5) kolaborasi, (6) kemandirian, (7) kesehatan, dan (8) komunikasi."},
    "assessment": {"page": 67, "published_printed_page": 68,
                   "ref": "Lampiran II, BAB IV Pembelajaran dan Asesmen, C. Asesmen",
                   "definition": "Asesmen merupakan proses pengumpulan dan pengolahan informasi untuk mengetahui "
                                 "kebutuhan belajar, perkembangan, dan pencapaian hasil belajar Peserta Didik.",
                   "principles": [
                       "terpadu, berarti tidak terpisah dengan proses pembelajaran, bukan hanya penilaian di akhir;",
                       "berkeadilan, berarti asesmen tidak menguntungkan atau merugikan Peserta Didik tertentu "
                       "berdasarkan perbedaan gender, agama, suku, budaya, adat istiadat, status sosial ekonomi, "
                       "maupun Peserta Didik berkebutuhan khusus;",
                       "objektif, berarti asesmen didasarkan pada prosedur dan kriteria yang jelas, tidak dipengaruhi "
                       "subjektivitas penilai; dan",
                       "edukatif, berarti hasil asesmen digunakan sebagai umpan balik pembelajaran, referensi untuk "
                       "Guru dan orang tua dalam merancang pembelajaran dan penguatan karakter."],
                   "forms": "Asesmen meliputi asesmen formatif dan asesmen sumatif. Asesmen formatif bertujuan untuk "
                            "mengetahui kesiapan belajar siswa, merefleksi dan memperbaiki proses pembelajaran. "
                            "Asesmen sumatif pada pendidikan anak usia dini digunakan untuk mengetahui capaian "
                            "perkembangan Peserta Didik. Sementara itu, asesmen sumatif pada pendidikan dasar dan menengah "
                            "bertujuan untuk mengetahui pencapaian hasil belajar Peserta Didik dan mengevaluasi "
                            "efektivitas program pembelajaran.",
                   "techniques": "Asesmen dapat dilakukan dengan menggunakan teknik observasi, penilaian kinerja, tes "
                                 "tertulis, tes lisan, dan portofolio serta bentuk lain yang sesuai dengan tujuan "
                                 "penilaian.",
                   "further_rules": "Ketentuan lebih lanjut mengenai pembelajaran dan asesmen pada Madrasah diatur dan "
                                    "ditetapkan oleh Direktur Jenderal."},
    "pending": "Kanwil Kemenag DKI Jakarta confirms the Panduan Pembelajaran dan Asesmen for madrasah. A public "
               "official copy of the guide and separate rapor or Rapor Digital Madrasah specifications remain "
               "pending (R-22).",
}

# ------------------------------------------------------------------ build and check


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


RUNNING = re.compile(r"(?m)^\s*(Panduan Pembelajaran dan Asesmen( Pendidikan Anak Usia Dini.*)?|edisi revisi - Tahun "
                     r"2025|Kerangka Kerja Pembelajaran Mendalam dalam Pembelajaran dan Asesmen|Perencanaan "
                     r"Pembelajaran dan Asesmen|Pelaksanaan Pembelajaran dan Asesmen|Pengolahan dan Pelaporan Hasil "
                     r"Asesmen|Refleksi dan Tindak Lanjut Pembelajaran dan Asesmen|Lampiran-lampiran|Pendahuluan|"
                     r"jdih\.kemdikbud\.go\.id|jdih\.kemendikdasmen\.go\.id|-\s*\d+\s*-|\d{1,3})\s*$")


def pdf_text(path, layout=False):
    cmd = ["pdftotext"] + (["-layout"] if layout else []) + [path, "-"]
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.split("\f")


def corpus(pages, first=1, last=None):
    return norm(RUNNING.sub(" ", "\n".join(pages[first - 1:last])))


def strings(obj, skip=("key", "note", "notes_en", "page", "ref", "levels", "applies_to", "pupil", "example",
                       "school_decides", "in_rapor", "class_phase", "printed_result", "rounding", "status", "reason",
                       "doc", "pending", "source", "read_from_image", "printed_label", "tp", "level", "topic",
                       "scopes")):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k not in skip:
                yield from strings(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from strings(v)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def check(paths, data):
    bad = []
    for key, path in paths.items():
        if sha256(path) != FILES[key][2]:
            bad.append(f"{key}: SHA-256 differs from the pinned source ({path})")
    raw = {k: pdf_text(p) for k, p in paths.items() if k != "KMA"}
    lay = {k: pdf_text(p, layout=True) for k, p in paths.items() if k != "KMA"}
    corp = {k: corpus(raw[k]) + "|" + corpus(lay[k]) for k in raw}

    def need(doc, units):
        for u in strings(units):
            if norm(u) and norm(u) not in corp[doc]:
                bad.append(f"{doc}: {u[:150]}")

    need("P10", [DIMENSIONS_INTRO, [d[2:] for d in DIMENSIONS], SKL_LEVELS, SKL_FOCUS, SKL_GRADUATION])
    need("P21", P21_RULES)
    need("P13", P13_RULES)
    for key, page, evidence, _ in KOKURIKULER_GUIDANCE:
        if all(norm(evidence) not in corpus(pages["PK"], page, page) for pages in (raw, lay)):
            bad.append(f"PK p. {page}: {key}")
    ppa = [PPA_SCOPE, PPA_DIMENSIONS, PPA_PRINCIPLES, PPA_FORMS, PPA_DIAGNOSTIK, PPA_FUNCTIONS, PPA_REMEDIAL,
           PPA_CRITERIA, PPA_INSTRUMENTS, PPA_TECHNIQUES, PPA_TECHNIQUE_RULES, PPA_SMK, PPA_PROCESSING,
           PPA_REPORT_GENERAL, REPORT_MIN_SD_SMK, REPORT_MIN_PAUD, [f[2:] for f in REPORT_FORMAT_FIELDS],
           REPORT_ABSENCE_ROWS, REPORT_SIGNATURES, REPORT_FORMAT_NOTES,
           {k: v for k, v in REPORT_DESCRIPTION.items() if k != "phrasing_in_examples"},
           REPORT_DESCRIPTION["phrasing_in_examples"]["achieved"], REPORT_DESCRIPTION["phrasing_in_examples"]["to_improve"],
           REPORT_RULES, REPORT_OTHER_FORMS, TEMPLATES, PROMOTION, GRADUATION,
           [w.get("text", "") for w in WORKED], [w.get("threshold", {}).get("text", "") for w in WORKED],
           [w.get("threshold_text", "") for w in WORKED], [w.get("printed_explanation", "") for w in WORKED],
           [r["subject"] for w in WORKED for r in w.get("rows", [])
                                                   if "subject" in r]]
    need("PPA", ppa)
    # page of every PPA unit that carries one
    def paged(obj):
        if isinstance(obj, dict):
            if "page" in obj and isinstance(obj.get("text"), str):
                yield obj["page"], obj["text"]
            for v in obj.values():
                yield from paged(v)
        elif isinstance(obj, list):
            for v in obj:
                yield from paged(v)
    for page, text in paged([PPA_FORMS, PPA_CRITERIA, PPA_PROCESSING, REPORT_RULES, PROMOTION, GRADUATION,
                             PPA_REPORT_GENERAL, PPA_TECHNIQUE_RULES, PPA_REMEDIAL, PPA_PRINCIPLES]):
        near = corpus(raw["PPA"], page - 1, page + 1) + "|" + corpus(lay["PPA"], page - 1, page + 1)
        if norm(text)[:60] not in near:
            bad.append(f"PPA: not starting on p. {page}: {text[:80]}")
    # worked examples: recompute
    for w in WORKED:
        if w["key"] == "interval_rubrik":
            v = sum(w["scores"]) / (len(w["scores"]) * w["scale_max"]) * 100
            if round(v) != w["printed_result"]:
                bad.append(f"worked {w['key']}: {v} != {w['printed_result']}")
        if w["key"] == "per_tp":
            r = w["rows"][0]
            vals = [int(x.rstrip("*")) for x in r["tp"]]
            if f"{sum(vals) / len(vals):.2f}".replace(".", ",") != r["printed_result"]:
                bad.append(f"worked per_tp: {sum(vals) / len(vals)}")
            for r in w["rows"]:
                for x in r["tp"]:
                    if x.endswith("*") != (int(x.rstrip("*")) <= w["threshold"]["not_achieved_max"]):
                        bad.append(f"worked per_tp mark: {r['subject']} {x}")
        if w["key"] == "pembobotan":
            for r in w["rows"]:
                parts = [int(s * k / 100 + 0.5) for s, k in zip(r["scores"], w["weights"])]
                if parts != r["weighted_printed"] or sum(parts) != r["printed_result"]:
                    bad.append(f"worked pembobotan {r['pupil']}: {parts}")
        if w["key"] == "persentase":
            for r in w["rows"]:
                n = sum(s >= w["achieved_from"] for s in r["scores"])
                if f"{n} dari {len(r['scores'])} Tercapai" != r["printed_label"] or n * 100 // len(r["scores"]) != \
                        r["printed_result"]:
                    bad.append(f"worked persentase {r['pupil']}: {n}")
        if w["key"] == "rata_rata":
            for r in w["rows"]:
                if int(sum(r["scores"]) / len(r["scores"]) + 0.5) != r["printed_result"]:
                    bad.append(f"worked rata_rata {r['pupil']}")
        if w["key"] == "deskripsi_poin_penting":
            r = w["rows"][0]
            v = sum(r["scores"]) / len(r["scores"])
            if f"{v:g}".replace(".", ",") == r["printed_result"]:
                bad.append("worked deskripsi_poin_penting now matches: drop the erratum")
        for sc in w.get("scopes", []):  # table headers wrap across lines: every word on the page
            page = corpus(lay["PPA"], w["page"], w["page"])
            for word in sc.split():
                if norm(word) not in page:
                    bad.append(f"worked {w['key']}: scope word '{word}' not on p. {w['page']}")
        for r in w.get("rows", []):  # pupils and printed numbers on the page
            page = corpus(lay["PPA"], w["page"], w["page"])
            for x in [r.get("pupil", "")] + [str(s) for s in r.get("scores", [])]:
                if norm(x) not in page:
                    bad.append(f"worked {w['key']}: '{x}' not on p. {w['page']}")
    # errata: printed text in the data and on its page
    blob = norm(json.dumps(data, ensure_ascii=False))
    for e in ERRATA:
        doc_pages = raw[e["doc"]]
        if norm(e["printed"]) not in blob:
            bad.append(f"erratum not in the data: {e['printed']}")
        if norm(e["printed"]) not in corpus(doc_pages, e["page"], e["page"]) + corpus(lay[e["doc"]], e["page"],
                                                                                      e["page"]):
            bad.append(f"erratum not on p. {e['page']}: {e['printed']}")
    if bad:
        for b in bad:
            print("check:", b)
        sys.exit(1)


SCHOOL_DECIDES = [  # (topic, path in the data) — collected for apps; each text is printed and checked above
    ("Penentuan kriteria ketercapaian tujuan pembelajaran (KKTP) dan pendekatannya", "panduan.kriteria"),
    ("Interval nilai dan tindak lanjut (contoh 0–20 … 81–100 di panduan)", "panduan.kriteria.interval_example"),
    ("Rentang nilai ketercapaian per mata pelajaran (kesepakatan pendidik)", "panduan.pengolahan.rules"),
    ("Cara mengolah nilai akhir: pembobotan, persentase, rata-rata, atau cara lain", "panduan.pengolahan.options"),
    ("Asesmen akhir semester (pilihan)", "panduan.jenis_asesmen"),
    ("Skala/predikat kualitatif (contoh Perlu bimbingan … Sangat baik di panduan)",
     "panduan.pengolahan.qualitative_scale_example"),
    ("Deskripsi makna nilai; mekanisme dan format rapor", "panduan.rapor.rules"),
    ("Rapor Fase A dengan atau tanpa angka", "panduan.rapor.rules"),
    ("Bentuk laporan tambahan (portofolio, konferensi, pameran, skill passport)", "panduan.rapor.other_forms"),
    ("Kriteria dan mekanisme kenaikan kelas; batas ketidakhadiran; kriteria tambahan", "panduan.kenaikan_kelas"),
    ("Kelulusan ditetapkan oleh satuan pendidikan; batas ketidakhadiran; bentuk ujian satuan pendidikan",
     "panduan.kelulusan"),
    ("Pengolahan nilai ijazah", "panduan.kelulusan.rules"),
]


def build():
    dims = [{"no": i + 1, "huruf": h, "key": k, "label": label, "description": desc,
             "skl": {lv["level"]: lv["competencies"][i] for lv in SKL_LEVELS}}
            for i, (h, k, label, desc) in enumerate(DIMENSIONS)]
    return {
        "sources": SOURCES,
        "in_force_note": "Permendikbudristek 21/2022 is still the assessment standard on 2026-11-29: no Permendikdasmen "
                         "replacing it was found (the ministry's Ruang GTK lists it as current; Permendikdasmen 1/2026 "
                         "replaces only the process standard). Re-check before each new school year.",
        "profil_lulusan": {
            "source": "P10", "intro": DIMENSIONS_INTRO, "dimensions": dims,
            "skl_pairing_note": "Each level's competency descriptions a–h follow the order of the eight dimensions of "
                                "Pasal 4 ayat (1); the regulation does not state the pairing explicitly. For PAUD "
                                "the descriptions are the 'deskripsi capaian perkembangan' of Pasal 5 ayat (4).",
            "levels": [{k: v for k, v in lv.items() if k != "competencies"} for lv in SKL_LEVELS],
            "focus": SKL_FOCUS, "graduation": SKL_GRADUATION,
            "kokurikuler": {
                "source": "P13", "rules": [r for r in P13_RULES if r["topic"].startswith("kokurikuler")],
                "guide": {"source": "PK", "section": "Bab III §2–3",
                          "rules": [{"key": key, "page": page, "text": text}
                                    for key, page, _, text in KOKURIKULER_GUIDANCE]},
            },
        },
        "standar_penilaian": {"source": "P21", "rules": P21_RULES},
        "ekstrakurikuler": {"source": "P13", "rules": [r for r in P13_RULES if r["topic"].startswith("ekstra")]},
        "panduan": {
            "source": "PPA", "scope": PPA_SCOPE, "dimensions": PPA_DIMENSIONS, "principles": PPA_PRINCIPLES,
            "jenis_asesmen": {"forms": PPA_FORMS, "diagnostik": PPA_DIAGNOSTIK, "functions": PPA_FUNCTIONS,
                              "remedial_pengayaan": PPA_REMEDIAL},
            "kriteria": PPA_CRITERIA,
            "instrumen": [{"label": a, "description": b, "page": 54} for a, b in PPA_INSTRUMENTS],
            "teknik": [{"label": a, "description": b, "page": 55} for a, b in PPA_TECHNIQUES],
            "teknik_rules": PPA_TECHNIQUE_RULES, "smk": PPA_SMK,
            "pengolahan": {**PPA_PROCESSING, "worked_examples": WORKED},
            "rapor": {
                "general": PPA_REPORT_GENERAL,
                "minimum_components": [REPORT_MIN_SD_SMK, REPORT_MIN_PAUD],
                "format": {"page": 70, "title": "Format Laporan Hasil Belajar (Rapor)", "caption":
                           "Contoh format rapor SD",
                           "fields": [{"no": n, "section": s, "label": lb, "fill": fl}
                                      for n, s, lb, fl in REPORT_FORMAT_FIELDS],
                           "absence_rows": [{"label": r, "unit": "hari"} for r in REPORT_ABSENCE_ROWS],
                           "place_date": "Tempat, Tanggal rapor", "signatures": REPORT_SIGNATURES,
                           "notes": REPORT_FORMAT_NOTES},
                "description": REPORT_DESCRIPTION,
                "rules": REPORT_RULES,
                "other_forms": [{"label": a, "page": p, "text": b} for a, p, b in REPORT_OTHER_FORMS],
                "templates": TEMPLATES,
                "templates_note": "Lampiran 10 has no SMK or SMP/SMA LB template; SMK follows the general format with "
                                  "the PKL result in the report (see smk). Sample descriptions are not transcribed.",
            },
            "kenaikan_kelas": PROMOTION, "kelulusan": GRADUATION,
        },
        "madrasah": MADRASAH,
        "school_decides": [{"topic": a, "path": b} for a, b in SCHOOL_DECIDES],
        "summary_for_apps": {
            "final_grade": "Not set by regulation: Permendikbudristek 21/2022 Pasal 7 only says results are processed "
                           "quantitatively and/or qualitatively as numbers and/or descriptions. The guide: formatif "
                           "results never enter the final grade; the final grade comes from sumatif results per "
                           "learning goal, by weighting, percentage or average, or another way the teacher/school "
                           "chooses (school_decides).",
            "scale_predicate": "No national predicate or letter scale. Numbers in the guide's examples are 0-100; "
                               "qualitative levels (Perlu bimbingan/Cukup/Baik/Sangat baik; Baru berkembang/Layak/"
                               "Cakap/Mahir) are examples. Achievement is judged per learning goal against the "
                               "teacher's kriteria ketercapaian tujuan pembelajaran (school_decides).",
            "report_sections_sd_smk": "Identitas (Nama Murid, NISN, Sekolah, Alamat, Kelas, Fase, Semester, Tahun "
                                      "Ajaran); per mata pelajaran Nilai Akhir + Capaian Kompetensi; Kokurikuler "
                                      "(dimensi profil lulusan); Ekstrakurikuler + Keterangan; Ketidakhadiran (Sakit, "
                                      "Izin, Tanpa Keterangan, in days); Catatan Wali Kelas; Tanggapan Orang Tua/Wali "
                                      "Murid; place/date; signatures Orang Tua Murid, Kepala Sekolah, Wali Kelas.",
            "promotion_graduation": "Decided by the school (Permendikbudristek 21/2022 Pasal 11) from a year's "
                                    "report on all subjects, extracurriculars and other achievements (Pasal 10); "
                                    "graduation also needs the school's own exam; attendance limits are the "
                                    "school's.",
        },
        "errata": ERRATA,
    }


def resolve(data, path):
    node = data
    for part in path.split("."):
        node = node[part]
    return node


def main(src, out_dir):
    base = os.path.dirname(os.path.abspath(src.rstrip("/")))
    paths = {k: os.path.join(base, d, f) for k, (d, f, _) in FILES.items()}
    data = build()
    check(paths, data)
    for _, path in SCHOOL_DECIDES:
        resolve(data, path)  # KeyError if a path is wrong
    os.makedirs(os.path.join(out_dir, "asesmen-rapor"), exist_ok=True)
    with open(os.path.join(out_dir, "asesmen-rapor", "asesmen-rapor.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    n_units = sum(1 for _ in strings(data))
    print(f"asesmen-rapor: {len(DIMENSIONS)} dimensions x {len(SKL_LEVELS)} levels, {len(P21_RULES)} P21 rules, "
          f"{len(REPORT_FORMAT_FIELDS)} report fields, {len(TEMPLATES)} templates, {len(WORKED)} worked examples, "
          f"{len(SCHOOL_DECIDES)} school_decides, {len(ERRATA)} errata, {n_units} text units")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
