# Typing practice module — Latihan mengetik (ADM-39, F-041)

A module that teaches students to type with ten fingers and tracks their progress, for any Arumi Studios app that
serves schools. It covers lessons, free practice and speed tests, a profile per student, charts, and assignments,
targets and grades for teachers. It has **no games and no chat**. Fondasi holds this specification and, later, the shared
lesson content (follow-up 1). Apps build the module (F-015) and record in their own `D-…` that they use it.

The idea comes from online typing tutors offered to schools (register `Pr P-02` in `school-admin.md`). The
module copies nothing from them: no texts, no lesson order, no names, no design. Its lessons are written for
Indonesian text and for Indonesian schools.

## Scope

| In the first versions | Not now |
| --- | --- |
| PC and laptop with a physical keyboard (computer lab or own laptop) | Typing on touch screens (a different skill); phones only show progress |
| SD/MI kelas 1–6 and SMP/MTs kelas 7–9 | SMA/SMK/MA (phase 3: long texts, numeric keypad for SMK) |
| QWERTY layout | Other layouts (the module detects them and says so) |
| Lessons, practice, speed tests, placement test, profile, charts, assignments, targets, grades | Games, chat, leaderboards, public rankings |

## Two axes: level and age group

What a student practises depends on their **skill**, not their class. Many students in some regions reach SMP without
ever having used a keyboard. They must be able to start from the first level without being treated as small children.
This follows the differentiated learning of Kurikulum Merdeka: teach at the student's level.

| Axis | Decides | Set by |
| --- | --- | --- |
| **Tingkat** (level, 1–8) | Which keys and skills are practised, and the accuracy needed to pass | Placement test, then passing levels; the teacher may move a student |
| **Kelompok usia** (age group) | How the content is presented: look, instructions, vocabulary, session length, speed needed to pass | The student's class (ADM-03); the teacher may change it for one student (special needs) |

A kelas 8 student and a kelas 2 student can both be at **Tingkat 2** and practise the same keys. The kelas 2 student
sees large letters, pictures, short instructions and words such as *kaki* and *sapi*. The kelas 8 student gets a plain
layout and words and sentences that suit a teenager.

### Levels

| Tingkat | Name shown (Indonesian) | New keys and skills |
| --- | --- | --- |
| 1 | Kenal papan ketik | Sitting position, hand position on the home row (the bumps on F and J), Spasi, Enter, Backspace; each home-row key on its own, no timing |
| 2 | Baris tengah | A S D F G H J K L ; — syllables and the few words these letters make |
| 3 | Baris atas | Q W E R T Y U I O P — most common Indonesian words become possible |
| 4 | Baris bawah | Z X C V B N M , . / |
| 5 | Kata dan kalimat | All letters, common words, short sentences, comma and full stop |
| 6 | Huruf kapital dan tanda baca | Shift with the opposite hand, ? ! " ' : ; - ( ) |
| 7 | Angka dan simbol | Number row, @ # % & /, Indonesian formats: Rp15.000, 29/11/2026, 08.30 |
| 8 | Paragraf dan kecepatan | Longer texts, timed tests, steady speed over several minutes |

Within a row, keys are introduced in the order of their frequency in the module's own Indonesian word bank. The order
is counted from the bank and recorded with the content, not assumed. Each level has 3–6 lessons (*pelajaran*): an
introduction to the new keys with the finger shown, a key drill, a word drill, and, from level 5, sentences. A level
ends with a one-minute **cek tingkat** on a text that uses only its keys and the keys of earlier levels.

### Age groups

| Kelompok usia | Classes | Presentation | Session | Default error mode |
| --- | --- | --- | --- | --- |
| SD awal | 1–3 | Text ≥ 32 px, one line at a time, picture instructions with one short sentence, simple words | 3–5 minutes | Stop on error |
| SD atas | 4–6 | Text ≥ 24 px, two or three lines, short instructions | 5–10 minutes | Stop on error up to level 2, then continue on error |
| SMP | 7–9 | Text ≥ 20 px, paragraph view, plain layout | 10–15 minutes | Continue on error |
| SMA/SMK (phase 3) | 10–12 | As SMP, longer texts, numeric keypad for SMK | 15 minutes | Continue on error |

The level never changes because a student changes class: a student who moves up from kelas 6 to kelas 7 keeps their
level and only the presentation changes.

### Pass criteria (starting values)

Accuracy is the same for every age group (accuracy first, speed later). The speed needed to pass depends on the age
group, because small hands are slower. These are starting values to calibrate after the first pilot in real
classes. Changing them is a content change with a changelog line, not a new decision.

| Tingkat | Accuracy | Speed SD awal | Speed SD atas | Speed SMP |
| --- | --- | --- | --- | --- |
| 1 | ≥ 90 % | — | — | — |
| 2 | ≥ 92 % | 4 | 6 | 8 |
| 3 | ≥ 92 % | 5 | 8 | 10 |
| 4 | ≥ 92 % | 6 | 9 | 12 |
| 5 | ≥ 93 % | 7 | 11 | 15 |
| 6 | ≥ 94 % | 7 | 11 | 15 |
| 7 | ≥ 94 % | 6 | 9 | 12 |
| 8 | ≥ 95 % | 9 | 14 | 20 |

Speed in **kata per menit** (KPM). A lesson is passed by one valid attempt that meets its level's criteria. A level is
passed when all its lessons and its *cek tingkat* are passed. A school may change the speed column for its own
students (`pengaturan`). The teacher may lower a target for one student (see "Targets").

## Placement test

- On first use, the student takes a **tes penempatan** of at most 3 minutes, or presses *Saya belum pernah mengetik*,
  which puts them at level 1 without a test.
- The test runs short parts of 20–30 seconds, one per level from 2 to 7, each using only that level's keys and earlier
  ones. It stops at the first part that does not meet the criteria for the student's age group.
- Result: the first level not passed (level 1 if the student cannot keep their hands on the home row in part 1). The
  student may start at once. The teacher sees the result in *Menunggu persetujuan* and approves it or moves the
  student, with a reason (audit log).
- The teacher may open a new placement test for a student or a class, for example at the start of a semester.
- The result never says "setara kelas …" or compares the student with a class. It names the level only.

## Practice types

| Type | What it is |
| --- | --- |
| Pelajaran | The lessons of the current level, in order; earlier levels stay open for repetition |
| Ulang tombol sulit | A drill built from the student's five keys with the highest error rate in the last 14 days |
| Tes kecepatan | 1, 3 or 5 minutes on a text for the student's level and age group; counts for assignments when the teacher says so |
| Latihan bebas | A text chosen by the student from the bank for their level, or a text the teacher adds for the class |

## Measurement

The same rules in every app, so results can be compared:

- **Keystroke**: a key that produces a character. Shift, Backspace and other keys that do not produce one are not
  counted as keystrokes.
- **Error**: a keystroke that does not match the expected character at that position. An error corrected later with
  Backspace still counts as an error.
- **Ketepatan (accuracy)** = correct keystrokes ÷ all keystrokes, shown as a whole percentage.
- **Kecepatan (speed)** = (correct characters in the final text ÷ 5) ÷ active minutes, shown in kata per menit. A
  "word" is 5 characters, spaces included, as in standard typing tests.
- **Error modes**: *berhenti saat salah* (the cursor waits until the right key is pressed; no Backspace needed) and
  *lanjut saat salah* (the wrong character is shown and the cursor moves on; Backspace may go back within the current
  word).
- **Time** starts at the first keystroke and ends at the last character. In lessons and practice, a pause of more
  than 15 s stops the clock and shows *Dijeda*. The pause does not count. In a speed test the clock runs for the whole 1, 3 or
  5 minutes.
- **Valid attempt**: at least 20 keystrokes and 15 s, focus kept on the practice area, no pasted or dropped text.
- **Errors per key** are kept per physical key (`KeyboardEvent.code`), so the heatmap matches the real keyboard.

The browser measures and sends a summary per attempt. The server checks it:

- the numbers must be consistent (correct ≤ typed, speed agrees with duration);
- attempts above 150 KPM, with impossible durations or with machine-regular key intervals are marked `ditandai`. They
  are kept, but they do not count until the teacher looks at them. Nobody is punished automatically.

For speed tests that count towards a grade, the browser also sends a compact keystroke log (characters and times), so
the server can recompute the result. Keystroke timing can identify a person (behavioural biometrics). The module never
uses it for identification, never exports it, and deletes the log once the server has recomputed the result and the
teacher has locked the grade, at the latest after 30 days.

## Profile and progress per student

The module uses the student records and classes of the app (ADM-01, ADM-03). It adds no second profile. Per student,
it keeps:

- the current level and age group, since when and how they were set (test, passed, teacher);
- the history of placement tests and level changes;
- attempts (summary per attempt, see "Data");
- errors per key, aggregated per day;
- personal targets set by the teacher;
- badges for passing levels and for regular practice (plain badges, no points, no ranking).

## Charts

Built with the `dataviz` rules: one chart system, readable in light and dark, a table next to or behind every chart,
readable at 360 px. Charts load only on progress and dashboard pages, never on the practice page.

| For | Chart | Shows |
| --- | --- | --- |
| Student | Speed over time and accuracy over time | Two small line charts on the same dates (not one chart with two axes), with the target as a line |
| Student | Keyboard heatmap | The keyboard drawn as it is, each key shaded by its error rate in the last 14 days; tap or hover shows the numbers |
| Student | Level path | Levels 1–8 as steps, passed, current and next |
| Teacher, per class | Levels in the class | How many students are at each level (bars) |
| Teacher, per class | Assignment status | Per assignment: target reached, not yet, not started |
| Teacher, per class | Class trend | Median speed and accuracy per week |
| Teacher, per class | *Perlu perhatian* (a list, not a chart) | Students with no practice in 14 days, falling accuracy, or no level passed in 30 days |
| Headteacher, school | Levels per class | Grid of classes × levels (heatmap), e.g. "70 % of kelas 7 are at level 1–2" |
| Headteacher, school | Practice time | Minutes practised per class per week, against lab hours |
| Parent (ADM-33) | Their child only | Level path and the two trend charts |

Students never see other students' results. There is no public list or ranking.

## Teachers: assignments, targets, grades

### Assignments (*tugas*)

A teacher gives an assignment to a class, to several classes, or to chosen students. Each has a start date and a
deadline, and one of these types:

| Type | Done when | Grade |
| --- | --- | --- |
| Selesaikan pelajaran | The chosen lessons are passed | 100 × lessons passed ÷ lessons asked |
| Capai target | A speed test of the chosen length meets the target | Formula below |
| Latihan rutin | The student practised the chosen minutes per week | 100 × min(1, minutes practised ÷ minutes asked) |

### Targets

- A target is an accuracy and a speed. The teacher chooses *sesuai tingkat masing-masing* (the default: each
  student's target is the pass criteria of their own level and age group) or one fixed target for everyone.
- The teacher may set a lower target for one student (special needs, an injury, a student who has just started).
  The student's page shows only their own target.

### Grade formula for *Capai target*

The best valid attempt before the deadline counts:

- accuracy part = clamp((accuracy − 80) ÷ (target accuracy − 80), 0, 1); 80 % or below gives 0;
- speed part = min(1, speed ÷ target speed);
- **nilai = round(100 × (0.6 × accuracy part + 0.4 × speed part))**.

For example, with a target of 92 % and 10 KPM, a student at 86 % and 8 KPM gets round(100 × (0.6 × 0.5 + 0.4 × 0.8))
= 62. *Tuntas* when the grade is at least the KKTP the school sets (default 75).

Grades with *sesuai tingkat masing-masing* are fair to students who start late: they measure the progress at the
student's own level. The report states the level honestly next to the grade (description below).

### Grades into the report

- Grades are computed automatically. The teacher reviews them, may change one with a reason (audit log), then locks
  the assignment.
- Export per class in the form the app's grades feature (ADM-11) imports, as CSV or Excel.
- A description sentence per student for the report, for example: *"Ananda berlatih di Tingkat 5 (Kata dan
  kalimat), naik 2 tingkat pada semester ini, dengan ketepatan 94 % dan kecepatan 12 kata per menit."* The teacher can
  edit it.

## Signing in on lab computers

Lab computers are shared, and kelas 1–3 students cannot type a password yet. So the module adds a **sesi lab**:

1. The teacher starts a lab session for a class on their own device. The app shows a 6-digit code and a QR code (on
   the projector or the board).
2. At the lab computer the student enters the code, picks their name from the class list, and then enters their
   4-digit PIN. SD awal students pick three pictures out of nine instead.
3. The session gives access to the typing module only, for that class, until the lab hour ends (at most 2 hours),
   and ends when the student presses *Keluar* or the teacher closes it. Nothing is remembered on the computer.
4. Five wrong PINs lock the student until the teacher resets the PIN. Rate limits per session and per computer.

The PIN is weaker than the password rules of `web-baseline.md` §1. This is accepted only because it works inside a lab
session started by a signed-in teacher, for one class, for a short time, and only for this module (F-041). Outside the
lab (a laptop at home), students sign in the normal way of the app.

## Pages and URLs

Indonesian URLs (`conventions.md`). Staff pages are under `/admin`.

| Who | URL | Page |
| --- | --- | --- |
| Student | `/latihan-mengetik` | Home: current level, *Lanjutkan*, open assignments, short progress |
| Student | `/latihan-mengetik/tes-penempatan` | Placement test |
| Student | `/latihan-mengetik/tingkat/{n}` | Lessons of a level |
| Student | `/latihan-mengetik/pelajaran/{id}` | The practice screen |
| Student | `/latihan-mengetik/tes-kecepatan` | Speed test |
| Student | `/latihan-mengetik/tugas`, `/latihan-mengetik/tugas/{id}` | Assignments |
| Student | `/latihan-mengetik/progres` | Charts and history |
| Student | `/masuk-lab` | Lab session code |
| Teacher | `/admin/latihan-mengetik` | Classes the teacher teaches, *Menunggu persetujuan*, *Perlu perhatian* |
| Teacher | `/admin/latihan-mengetik/kelas/{id}` | Class dashboard |
| Teacher | `/admin/latihan-mengetik/siswa/{id}` | One student (internal ID, never NISN or name) |
| Teacher | `/admin/latihan-mengetik/tugas`, `…/tugas/tambah`, `…/tugas/{id}/nilai` | Assignments and grades |
| Teacher | `/admin/latihan-mengetik/sesi-lab/tambah` | Start a lab session |
| Headteacher | `/admin/latihan-mengetik/sekolah` | School dashboard |
| Operator | `/admin/latihan-mengetik/pengaturan` | Speed column, KKTP default, lab hours |
| All | `/panduan/latihan-mengetik`, `/admin/panduan/latihan-mengetik` | Guides (`guides.md`) |

### Permissions

| Role | Sees | Does |
| --- | --- | --- |
| Siswa | Own results only | Practice, tests, assignments |
| Guru (teaching the module) | Classes they are assigned to | Assignments, targets, approve or move levels, lab sessions, grades |
| Wali kelas | Own class, read only | — |
| Kepala sekolah, wakasek kurikulum | School and classes | Read; settings with the operator |
| Orang tua (ADM-33) | Own child's level and trends | — |
| Operator | — | Settings, PIN resets on request of a teacher |

Every page checks permission and ownership on the server (`web-baseline.md` §1).

## Data

Sensitivity **P** (children's learning results, `school-admin.md` legend). Stack-agnostic shape; names are
suggestions.

| Table | Fields |
| --- | --- |
| `mengetik_tingkat_siswa` | student, level, age group override, set at, how (`tes`, `lulus`, `guru`), by whom, reason |
| `mengetik_penempatan` | student, date, parts with results, recommended level, approved by, approved at |
| `mengetik_percobaan` | id (UUID from the browser, for idempotent upload), student, type, lesson or assignment, content version, started at, active ms, keystrokes, correct, errors, corrected errors, KPM, accuracy, errors per key (small map), error mode, layout detected, offline (yes/no), status (`sah`, `ditandai`, `ditolak`) |
| `mengetik_log_tes` | attempt, compact keystroke log; deleted after recompute and lock, at most 30 days |
| `mengetik_tombol_harian` | student, date, key code, keystrokes, errors |
| `mengetik_tugas` | class or students, teacher, type, lessons or test length or minutes, target mode, fixed target, start, deadline, KKTP, locked at |
| `mengetik_target_siswa` | assignment or general, student, accuracy, speed, reason, by whom |
| `mengetik_nilai` | assignment, student, computed grade, final grade, change reason, by whom |
| `mengetik_sesi_lab` | class, teacher, code (hashed), starts, ends, closed at |

Size: about one million attempts per 1,000 students per school year. Attempts older than one school year are rolled
up into a monthly summary per student and level. Grades, level history and the monthly summaries stay for as long
as the app's retention for learning records says (`school-data.md`, "Lifetime"). Logs never carry the practice texts typed or the
keystroke logs.

## Practice screen: technical rules

- One focused input area. Characters come from `beforeinput`/`keydown`. `insertFromPaste` and `insertFromDrop` are
  rejected; `autocomplete`, `autocorrect`, `autocapitalize` and `spellcheck` are off. When focus leaves, practice
  pauses with *Dijeda*.
- If `event.key` and `event.code` disagree with QWERTY for several letters, show: *"Papan ketik ini sepertinya bukan
  susunan QWERTY. Minta bantuan guru untuk mengubahnya."*
- Fast on low-end lab PCs (`web-baseline.md` §6): the practice page loads no chart library and no large
  framework, and its script stays under 50 KB compressed. Typing must never lag: render only the visible lines and
  update only the characters that change.
- Offline: lesson content for the session is cached. Attempts wait in IndexedDB and upload when the network returns,
  with their UUID so an upload twice counts once. A lab session must start online. After that, practice goes on offline until the
  session ends. A small status shows *Tersimpan di komputer ini, akan dikirim saat internet tersambung*.
- Sound is off by default (a lab with 30 computers). Errors are shown by colour **and** underline, never by colour alone.
  Reduced motion is respected. Text size and a high-contrast option are in the student's settings; the teacher can
  turn off the timer for a student.
- A screen-reader mode (announcing the next character) is phase 3. Nothing in phases 1–2 may block it.

## Content: lessons and word bank

- Written in Indonesian by Arumi Studios for this module, checked by at least one teacher per age group. No texts
  copied from other typing tutors.
- A word bank per age group. Each entry is tagged with the letters it uses, so a lesson at any level can draw only
  words its keys can type. For levels 1–2, which allow few Indonesian words, syllables such as *asa*, *dada*, *lada*
  are allowed.
- Sentences and paragraphs: own writing, or texts whose licence allows reuse, recorded in `THIRD_PARTY_NOTICES.md`.
  No names of real people, no religious, political or frightening topics. Topics close to school life and to
  other subjects.
- If a word-frequency list from an outside corpus is used to choose words, its licence is checked first and the
  user is asked (CLAUDE.md licences).
- Content has a version (date). Every attempt records the content version it used.

## Copy

Plain, kind Indonesian (`bahasa-indonesia-plain`). Students are addressed with *kamu*. Examples:

| Moment | Text |
| --- | --- |
| Placement result | *Kamu mulai dari Tingkat 3: Baris atas. Gurumu bisa mengubahnya.* |
| Not yet at target | *Ketepatanmu 86 %, targetnya 92 %. Pelan-pelan saja. Ketepatan dulu, kecepatan menyusul.* |
| Lesson passed | *Pelajaran selesai. Tombol E dan I sudah lancar.* |
| Pause | *Dijeda. Tekan tombol apa saja untuk lanjut.* |
| Offline | *Tersimpan di komputer ini, akan dikirim saat internet tersambung.* |

Never: "setara kelas …", "kamu tertinggal", red screens, rankings, comparisons with classmates.

## Visual assets

Requested from Codex as briefs in the app's `ai/` folder (`visual-assets.md`):

- hands on the keyboard, each finger with its own colour **and** a number, used in lessons and on the keyboard picture;
- sitting position at the computer;
- the keyboard drawing for lessons and the heatmap (also usable as SVG, keys addressable by `KeyboardEvent.code`);
- the eight level badges and the regular-practice badge;
- empty states for SD awal and for SMP in two styles, matching the age groups.

## Phases

| Phase | Contains |
| --- | --- |
| 1 | Practice screen and measurement, levels 1–5, presentation SD atas and SMP, placement test, lab session, student profile and charts, class dashboard, assignments and targets |
| 2 | Presentation SD awal (pictures for PINs, picture instructions), levels 6–8, grades with KKTP and export to ADM-11, report descriptions, school dashboard, parent view (ADM-33), guides |
| 3 | SMA/SMK/MA (long texts, numeric keypad), screen-reader mode, other layouts |

The module depends on ADM-01 (students), ADM-03 (classes) and, from phase 2, ADM-11 (grades) and ADM-33 (parents'
portal). An app without these yet needs at least a class list and student import before phase 1.

## Minimum tests

- Measurement: accuracy and speed for clean text, errors corrected with Backspace, both error modes, pauses over
  15 s, speed tests ending mid-word, paste rejected.
- Pass criteria per level and age group; placement test stopping point; level kept when a student changes class.
- Grade formula with the example above and the edges (accuracy ≤ 80 %, above target, no valid attempt).
- Server checks: inconsistent summaries rejected, implausible ones `ditandai`, the same UUID uploaded twice counts
  once, recompute from the keystroke log, log deleted after lock.
- Permissions: a student cannot read another student's attempt; a teacher cannot read a class they do not teach; lab
  session limited to its class and time.
- Offline: attempts made offline upload after the network returns.

## Follow-ups in Fondasi

1. **`latihan-mengetik` content set**: levels, lessons, word banks per age group and texts as a Fondasi data set
   (manifest, `SHA256SUMS`, version date), built from source files written by Arumi Studios in
   `sources/latihan-mengetik/`. Then every app uses the same level and lesson IDs, and results stay comparable.
2. **Pilot and calibration**: after the first classes use phase 1, adjust the pass criteria from real results
   (anonymous summaries only) and record the change in the changelog.
