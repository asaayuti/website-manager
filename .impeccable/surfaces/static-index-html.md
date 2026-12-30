---
version: 1
slug: "static-index-html"
primary_target: "static/index.html"
related_targets: []
---

# Surface brief — Website Manager (`/`)

- **Scope:** Halaman launcher tunggal Website Manager (grid ikon situs + pencarian + tambah/sunting/sembunyikan situs + status hidup/mati). Tanpa halaman lain, tanpa chat, tanpa login.
- **Mode:** Operate
- **Audience:** Sayuti, pemilik mesin Linux dengan banyak website/dashboard lokal; satu pengguna, lokal only (`127.0.0.1:4790`).
- **Job:** Dalam sekali pandang tahu situs mana yang hidup, lalu satu klik membuka situs yang benar; bisa menambah situs manual dan menyembunyikan hasil deteksi.
- **Proof / real content:** Service nyata di mesin (ProyekKu :3001, Clip Studio :3200, Meja Cockpit :3040, OpenCode Setup :4780, AGY Quota Monitor :8781, Token Harbor :8788, Nocturne :8080, Juice Shop :3311) + entri manual.
- **Constraints:** Python 3 stdlib + vanilla HTML/CSS/JS; aset lokal (font di-bundle); status mati jujur; tanpa data keluar mesin; bahasa Indonesia; AA contrast; keyboard penuh; reduced motion dihormati.

## Grounded directions (ordered)

1. Kartu katalog perpustakaan (manila cards, stamp status, rod hole).
2. Rak kunci hotel (pigeonhole rack, brass number tags).
3. **Album prangko** — kisi prangko bertepi perforasi di halaman album hijau botol; port sebagai nominal; prangko mati dicap "DITUTUP". ← assigned idx 3
4. Magnet kulkas (enamel magnets on a fridge door; fallen magnet when offline).
5. Kotak huruf percetakan (letterpress compartment tray).
6. Tiket boarding pass + papan keberangkatan (reranking rows).
7. Rak kaset musik (cassette spines with handwritten labels).

## Challenger verdicts (vs assigned)

1. `ikeda-datamatics` — **declined**: B/W strobe + data bars sacrifices scannability and state colour for a launcher; kept discipline: committed high-contrast ground, zero decorative gradients.
2. `rw-lexicon-shoulder-and-plate` — **declined**: engraving/lexicon layout is a reading artifact; kept discipline: strong typographic scale contrast and coloured plates quarantined in a cream frame.
3. `pop-culture-shelf-streaming-title-card-wall` — **competitive**: focus-expansion and row dimming hold attention, but hover-expanded metadata costs one-click clarity on a launcher; kept discipline: focus state reveals actions on the active tile.
4. `japanese-high-density-web` — **declined**: tiny-type mosaic is louder than 8–15 sites need; kept discipline: hairline module rules and tight tabular port numerals.
5. `vernacular-ephemera-boarding-pass-and-gate-board` — **competitive**: live change state (gate change) maps to service going down, but the travel metaphor is weaker for a personal site collection; kept discipline: persistent visible state change that holds until noticed (the postmark).
6. `wayfinding-cartography-signage-terminal-yellow-wayfinding` — **declined**: saturated ground + monumental numbers are useful, but airport pictogram grammar becomes costume on an icon grid; kept discipline: committed coloured page ground and monumental port numerals.

## Direction contract

- **THESIS:** Situs milik Sayuti bukan daftar tautan abu-abu; mereka koleksi prangko di satu album — tiap situs satu prangko dengan monogram, warna tinta, dan nominal port, dan yang mati dicap "DITUTUP".
- **OWN-WORLD:** Halaman album hijau botol `#0E3A35`, prangko kertas krem `#F6EFDD` bertepi perforasi, delapan warna tinta (mustard, coral, sage, sky, rose, lilac, indigo, cream) dengan tinta gelap/terang yang lolos AA; Bricolage Grotesque (display + UI) dan Fragment Mono (port, tanggal, status); satu aksen sinyal `#F26B3A`; cap pos oxblood `#9B2B1F`.
- **STORY:** Pemilik langsung melihat semua situsnya sebagai kisi prangko bernomor port, tahu mana yang hidup (terang) dan mana yang dicap mati, mencari dengan mengetik, klik prangko hidup untuk membuka situs, serta menambah, menyunting, menyembunyikan, atau menghapus lewat menu prangko.
- **FIRST VIEWPORT:** Di atas halaman album: wordmark "Website Manager" besar di kiri, tanggal hari ini dan ringkasan "12 situs · 9 hidup · 3 mati" di kanan; baris alat berisi kolom cari "Cari situs…", tab filter (Semua/Lokal/Manual/Mati), tombol "Pindai ulang" dan tombol sinyal "Tambah situs"; di bawahnya kisi prangko 6 kolom (desktop) / 2 kolom (390px), dengan satu prangko mati bercap DITUTUP di antara prangko hidup.
- **FORM:** Operate, code-led, grounded candidate 3 (album prangko), seed:8c28b668aa272b9a.
- **FINISH:** "unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance".

## Signature move

Prangko yang mati menerima cap pos melingkar "DITUTUP" (oxblood, multiply) yang mendarat dengan satu animasi scale 1.5→1 + blur 2px→0, lalu tetap tinggal sampai prangko hidup lagi. Tidak ada animasi dekoratif lain selain hover-lift prangko dan gerak ini (reduced-motion: tanpa animasi).
