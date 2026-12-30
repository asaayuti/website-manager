# DESIGN.md — Website Manager (Bento)

Sistem visual yang dipakai di `static/app.css` dan `static/tiles.css`. Arah: **Bento Grid gelap**
pada mode **Operate**. Desain album prangko v1 sudah diganti dan diarsipkan di
`archive/ui-album-prangko/` (termasuk `DESIGN.md` lama dan screenshot-nya).

## Prinsip

- Satu layar: header (hero, jam, aksi cepat), kisi ubin situs, bar kolofon.
- **Semua ubin situs + ubin Tambah situs berukuran sama** (slot 3 kolom × 1 baris); tidak ada
  kartu sorotan biru atau ubin tinggi. Hero/jam/aksi adalah header, bukan ubin situs.
- Bidang gelap netral `#08090B`; kartu `#14171B`; satu aksen sinyal oranye `#FF6B3D`; warna masuk
  lewat chip monogram tiap situs (palet 8 warna Website Manager). Situs yang punya favicon menampilkan
  ikon aslinya di chip gelap netral (fallback monogram berwarna bila ikon tidak ada/gagal).
- Status jujur lewat teks + bentuk: `Hidup` (dot hijau), `Mati` (dot coral + ubin diredupkan),
  `Tautan luar` (dot cincin), `Memeriksa…`.
- Gerak hemat: hover-lift ubin dan satu animasi `tile-die` saat situs berubah hidup → mati.

## Token warna

| Token | Nilai | Pakai |
|---|---|---|
| `--bg` | `#08090B` | Latar halaman (plus glow radial biru/oranye sangat tipis). |
| `--surface` | `#14171B` | Kartu, ubin situs, dialog, kolofon. |
| `--surface-hero` | `#171B20` | Kartu hero. |
| `--surface-2` | `#1B1F25` | Input, tombol ghost, filter, menu, toast. |
| `--surface-3` | `#22272E` | Hover tombol/menu. |
| `--line` / `--line-2` | `rgba(255,255,255,.08)` / `.16` | Garis 1px, border hover, fokus. |
| `--text` | `#F4F1EA` | Teks utama (17.7:1 di bg, 15.9:1 di surface). |
| `--muted` | `#9AA3AD` | Teks sekunder (7.0:1 di surface). |
| `--dim` | `#7C8792` | Label kecil (4.91:1 di surface; 5.44:1 di surface-2). |
| `--accent` / `--accent-hover` | `#FF6B3D` / `#FF8159` | Tombol utama, panah hover, ring fokus. |
| `--accent-ink` | `#1A0F08` | Teks di atas aksen (6.65:1). |
| `--live` | `#59D68F` | Dot hidup & kolofon. |
| `--dead` | `#FF8A70` | Status mati / tombol hapus menu. |
| `--danger` / `--danger-ink` | `#B93722` / `#FFF4EF` | Tombol hapus di dialog konfirmasi. |

Palet chip (`[data-color]`, semua pasangan bg/ink lolos AA ≥ 4.5:1 di `tests/test_naming.py`):

| Kunci | Latar | Tinta |
|---|---|---|
| `mustard` | `#E9B64A` | `#1F1A0E` |
| `coral` | `#F09072` | `#24120D` |
| `sage` | `#A8C6A1` | `#122016` |
| `sky` | `#93C9DB` | `#0F2026` |
| `rose` | `#EDAFBB` | `#24141A` |
| `lilac` | `#C4B2E2` | `#1A1527` |
| `cream` | `#F1E4C6` | `#1B231F` |
| `indigo` | `#2B457E` | `#F6EFDD` |

## Tipografi

- **Bricolage Grotesque** (variable 200–800, di-bundle di `static/fonts/`): hero `h1`
  `clamp(2.45rem, 3.8vw, 3.4rem)` / 800 / `-0.035em`; nama situs 19px / 650 / 2 baris maks;
  nama merek 16px; tombol 13.5px 650.
- **Fragment Mono** (400): label jenis `Lokal · :3001`, status, pill ringkasan, angka filter,
  meta aksi, kolofon, URL di dialog. Semua teks fungsional minimal 11px (detektor impeccable).
- Placeholder input `--dim` di `--surface-2` (5.44:1).

## Tata letak

- `.page` maks 1320px, padding `24px 20px 28px`.
- `.bento`: 12 kolom, `grid-auto-rows: 150px`, `grid-auto-flow: dense`, gap 14px. `#grid`
  (`.tile-slots`) memakai `display: contents` supaya slot situs menjadi item grid.
- Slot desktop: hero 8×2 (`t-hero`), jam & aksi 4×1 (`t-clock`, `t-actions`), ubin situs,
  ubin tambah, dan ubin baru semuanya 3×1 (310×150 di 1440px), keadaan kosong 12×1.
- Hero: brand mark oranye 34px + "Website Manager", pill ringkasan, headline 2 baris
  "Semua situs lo, satu klik.", subline, lalu `hero-controls`: search 50px (ikon, input, `kbd /`)
  + 4 filter pill (`Semua`, `Lokal`, `Manual`, `Mati`) dengan hitungan; filter aktif = pill putih.
- Jam: label `Waktu lokal` / `WIB`, jam besar `clamp(2.2rem, 3vw, 2.75rem)` 750, tanggal.
- Aksi cepat: tombol `Pindai ulang` (ghost) + `Tambah situs` (oranye), baris meta mono.
- Ubin situs (`.slot-site`): `<a>` (atau `<button>` saat mati) `.tile.t-site` — padding 18px,
  radius 22px, border 1px `--line`, background `--surface`; baris atas jenis + status; tengah
  chip 46px (radius 14px; favicon situs di atas `#0F1215` dengan padding 5px + `object-fit:
  contain`, atau monogram 2 huruf berwarna) + nama; bawah panah 30px di kanan.
  Tombol menu `⋯` 28px menempel kiri-bawah (di luar anchor, di dalam slot).
- Ubin tambah (`.slot-add .t-add`): dashed 1.5px, ring plus 40px, teks "Tambah situs" +
  "Manual, di luar deteksi"; ukuran sama dengan ubin situs, tampil di akhir kelompok `Hidup`.
- **Kelompok status** (`.site-group`): tampilan utama selalu menampilkan `.group-head` `Hidup`
  (dot `--live`) lalu `Mati` (dot `--dead`), masing-masing berisi judul 15px/650 dan pill jumlah
  mono 11px. `Mati` kosong menampilkan catatan `Tidak ada situs mati.`; kelompok `Tautan luar`
  (dot cincin) hanya muncul bila ada situs `alive = null`. Saat filter/pencarian aktif, hanya
  kelompok yang punya hasil yang dirender; nol hasil → panel `.t-empty`.
- Kolofon: bar tipis di bawah grid (radius 16px), kiri "Hanya di jaringan rumah · dipindai HH.mm"
  dengan dot hijau, kanan tautan "Situs tersembunyi N".
- Responsif: ≤1180px baris 144px; ≤960px grid 6 kolom (hero 6×2, jam/aksi 3×1, ubin 3×1,
  kosong 6×1); ≤720px kbd disembunyikan & filter lebih rapat; ≤620px 1 kolom penuh, ubin
  min-height 132px padding 16px radius 18px, filter bisa digeser horizontal, hero auto-tinggi.

## Komponen & keadaan

- **Ubin hidup** — `<a target="_blank" rel="noopener noreferrer">` dengan `href = effectiveUrl(site)`
  (`url` loopback dari PC, `lanUrl` saat dibuka dari HP di Wi-Fi rumah). Hover: naik 2px, border
  `--line-2`, background `#171B20`, panah jadi oranye. Chip memakai `site.iconUrl || site.faviconUrl`
  (`<img>` di chip gelap `.has-icon`); ikon gagal dimuat (atau tidak ada, mis. AGY) → fallback
  monogram berwarna.
- **Ubin mati** — `<button class="tile is-dead">`: background `#0F1215`, chip grayscale 0.4,
  nama `--muted`, status `● Mati` coral; klik memunculkan toast alasan, bukan navigasi.
- **Tautan luar / memeriksa** — status `○ Tautan luar` / `○ Memeriksa…`, nominal = host.
- **Menu aksi** — popover gelap `surface-2` radius 12px, item 38px: Buka situs/Coba buka, Salin
  alamat, Sunting/Hapus (manual) atau Sembunyikan dari album (otomatis). Panah/Home/End/Esc
  didukung; fokus awal item pertama.
- **Dialog** — native `<dialog>`, kartu `surface` radius 22px border `--line-2`, backdrop
  `rgba(3,5,8,.72)` + blur 3px. Form Tambah/Sunting: Nama, Alamat, Warna chip (8 swatch),
  Huruf ikon + URL ikon (2 kolom, 1 kolom di HP). Dialog tersembunyi & konfirmasi hapus memakai
  gaya yang sama; hapus = tombol `--danger`.
- **Keadaan kosong** — `.t-empty` dashed span 12 (6 di tablet, penuh di HP): album kosong,
  pencarian tanpa hasil, filter tanpa isi, atau error server; selalu ada satu tombol tindakan.
- **Toast** — `surface-2` radius 12px, bawah tengah, `role="status"`, hilang 3,2 dtk.

## Gerak

- Hover ubin/tombol: 150–180ms `cubic-bezier(.2,.8,.2,1)`.
- `tile-die` 420ms saat ubin baru saja berubah hidup → mati (kelas `.just-died`), sekali saja.
- Dialog masuk `dialog-in` 180ms; toast fade/slide 180ms.
- `prefers-reduced-motion: reduce` mematikan semua animasi & transisi.

## Aksesibilitas

- Kontras AA: lihat token di atas; semua pasangan chip ≥ 7.6:1; detektor impeccable
  `detect --json` → 0 temuan untuk `index.html`, `app.css`, `tiles.css`, dan modul JS.
- Fokus: `:focus-visible` outline 2px `--accent` offset 3px; search `:focus-within` border/ring
  oranye; menu item fokus inset ring; skip-link ke `#bento`.
- Keyboard: `/` fokus search, `Esc` bersihkan/blur atau tutup menu; menu panah/Home/End/Esc;
  dialog native (Esc menutup, fokus terjebak).
- Status tidak hanya warna (selalu ada teks `Hidup`/`Mati`/`Tautan luar`), `aria-live` pada pill
  ringkasan & toast, tombol ikon punya `aria-label`.

## Bukti visual

Tangkapan di `.impeccable/review/` diambil lewat MCP browse dari `http://127.0.0.1:4790`
dan `http://192.168.1.4:4790` pada 29 Des 2026, memakai data asli 7 situs (Token Harbor
tersembunyi); "Jurnal Lama" adalah entri manual sementara untuk menguji keadaan mati:

- `desktop.png` — 1440×900, tampilan utama dengan kelompok `Hidup` dan `Mati`.
- `desktop-dead.png` — 1440×900 dengan ubin mati buatan (Manual · :59999).
- Bukti before/after pengelompokan: `/home/sayuti/Pictures/browse-screenshot/2026-12-29-website_manager-grup-hidup-mati-sebelum-sesudah.png`.
- Bukti before/after favicon ubin: `/home/sayuti/Pictures/browse-screenshot/2026-12-29-website_manager-favicon-ubin-sebelum-sesudah.png`
  (5 situs beralih ke favicon asli; AGY tanpa favicon tetap monogram).
- `dialog.png` — dialog Tambah situs.
- `menu.png` — menu aksi ubin.
- `confirm.png` — dialog konfirmasi hapus.
- `empty.png` — pencarian tanpa hasil.
- `tablet.png` — 768×1024.
- `mobile.png` — 390×844 penuh (satu kolom, ubin 362×132/133).
- `mobile-dialog.png` — dialog Tambah situs di 390px.

## Riwayat desain

- **v2 (aktif):** Bento Grid — diterapkan dari mockup `mockups/bento/` (revisi ubin seragam).
- **v1 (arsip):** Album Prangko — `archive/ui-album-prangko/` (`DESIGN.md`, CSS, JS, screenshot).
