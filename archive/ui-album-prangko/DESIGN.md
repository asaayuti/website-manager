# DESIGN.md — Markas

Sistem visual yang dipakai di `static/app.css` dan `static/stamps.css`. Arah: **album prangko**
(dunia fisik prangko + album) pada mode **Operate**: grid dan kontrol tetap standar produk,
dunia masuk lewat palet, tipografi, kepadatan, dan satu gerakan tanda tangan.

## Prinsip

- Halaman album hijau botol adalah bidang yang tenang; prangko adalah satu-satunya benda berwarna.
- Tiap situs = satu prangko: kertas krem berperforasi, pelat tinta, monogram besar, nominal port.
- Status jujur: hidup = pelat terang; mati = pelat meredup + cap pos **DITUTUP** tetap tinggal.
- Satu gerakan saja: cap pos mendarat saat situs berubah hidup → mati.
- Bahasa Indonesia, santai dan lugas; label tombol menyebut aksinya.

## Token warna

| Token | Nilai | Pakai |
|---|---|---|
| `--page` | `#0E3A35` | Latar halaman album (committed color). |
| `--page-deep` | `#092A26` | Toast, bayangan dalam. |
| `--paper` | `#F6EFDD` | Kertas prangko, kartu dialog, input cari, tab aktif. |
| `--paper-bright` | `#FFFBF0` | Menu, input di dialog, tombol menu prangko. |
| `--ink` | `#17211E` | Teks di atas kertas. |
| `--ink-soft` | `#4E5B55` | Teks sekunder di kertas (6.3:1). |
| `--cream` | `#F3EBD8` | Teks utama di halaman (10.6:1). |
| `--cream-soft` | `#B7DCCD` | Tagline, catatan (8.4:1). |
| `--cream-dim` | `#9DC9BA` | Kolofon (6.9:1). |
| `--signal` | `#F26B3A` | Tombol utama "Tambah situs"; teks `--signal-ink` `#1B120C` (6.1:1). |
| `--cancel` | `#9B2B1F` | Tinta cap pos DITUTUP (multiply). |
| `--danger` | `#9B2B1F` | Hapus. |
| `--dot-live` / `--dot-dead` | `#1D7A52` / `#A53423` | Titik status. |
| `--focus-ring` | `#FFE08A` | Cincin fokus di halaman (di dialog: `#0E3A35`). |

Palet tinta prangko (semua pasangan bg/ink lolos AA ≥ 4.5:1, dicek di `tests/test_naming.py`):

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

Aturan pemilihan warna: entri otomatis baru mendapat warna yang paling sedikit dipakai
(`Hub.refresh`), sehingga delapan warna tersebar sebelum berulang.

## Tipografi

- **Bricolage Grotesque** (variable 200–800, di-bundle `static/fonts/`) — wordmark, nama situs,
  monogram, judul, tombol, isi dialog. Wordmark 800, tracking −0.04em, `clamp(2.75rem, 5.6vw, 4.6rem)`.
- **Fragment Mono** (400) — data: port, tanggal, hitungan statistik, status, label jenis, URL,
  teks cap pos. Bukan kostum teknis: hanya untuk angka/penanda.
- Monogram memakai unit container pelat (`clamp(44px, 40cqw, 68px)`), nama `clamp(14.5px, 9.4cqw, 16.5px)`.
- Semua label UI memakai huruf normal (tanpa uppercase paksa), kecuali teks cap pos.

## Tata letak

- `.page` maks 1320px, padding samping `clamp(18px, 4vw, 48px)`.
- Kepala: wordmark + prangko merek "M" (miring −4°) di kiri; tanggal hari ini + ringkasan
  `N situs · N hidup [· N mati] [· N tautan]` di kanan; garis rambut 1px di bawah.
- Bilah alat: pencarian (maks 380px, tombol pintas `/`), tab saringan, tombol "Pindai ulang"
  (garis) dan "Tambah situs" (sinyal) di kanan.
- Kisi: `repeat(auto-fill, minmax(172px, 1fr))`, gap `28px 22px`; rasio prangko 4:5.
  ≤560px: 2 kolom, gap `18px 12px`; ≤960px: kepala dan pencarian menumpuk, tab bisa digeser.
- Perforasi: titik setengah lingkaran warna `--page` di tiap sisi (9–12px), pelat inset 11px
  (9px di layar sempit) dengan garis dalam 1px opacity 0.2. Klik di mana pun prangko = buka situs.
- Tombol aksi prangko `⋯` (32px) menempel di pojok kanan atas, selalu terlihat.

## Komponen & keadaan

- **Prangko hidup** — pelat berwarna, status `● Hidup`; hover/focus: naik 4px + bayangan jatuh.
  Seluruh prangko adalah `<a target="_blank" rel="noopener noreferrer">`.
- **Prangko mati** — pelat disaturasi 45%, status `● Mati`, cap pos SVG (lingkaran ganda, teks
  melengkung `MARKAS · LOKAL`, `DITUTUP`, `TIDAK AKTIF`, tiga garis gelombang) di kanan atas,
  rotasi −9°, `mix-blend-mode: multiply`. Prangko menjadi `<button>`; klik memunculkan toast
  alasan. Menu menyediakan "Coba buka".
- **Prangko tautan luar / memeriksa** — status `○ Tautan luar` / `○ Memeriksa…`; nominal
  menampilkan host, bukan port.
- **Ubin tambah** — garis putus 2px, lingkaran `+`, label "Tambah situs", rasio sama 4:5.
- **Dialog** (tambah/sunting, tersembunyi, konfirmasi hapus): `<dialog>` native, kartu kertas
  `--paper` radius 14px, fokus awal di field Nama (atau Batal pada konfirmasi), error validasi
  di kotak merah muda, tombol "Batal" (garis) + "Simpan"/"Hapus".
- **Menu aksi** — popover kertas, item: Buka situs / Salin alamat / Sunting / Hapus (manual)
  atau Sembunyikan dari album (otomatis). Navigasi panah, Home/End, Esc mengembalikan fokus ke `⋯`.
- **Toast** — bawah tengah, `--page-deep` + garis krem, `role="status"`, hilang setelah 3,2 dtk.
- **Keadaan kosong** — panel garis putus: album kosong, pencarian tanpa hasil, filter tanpa isi,
  atau error server; selalu menyertakan satu tombol tindakan.
- **Kolofon** — "Hanya di jaringan rumah · dipindai HH.mm" dan tautan "Situs tersembunyi N".

## Akses dari HP (Wi-Fi rumah)

Tidak ada varian tampilan khusus HP: halaman yang sama dibuka di `http://192.168.1.4:4790`
dengan tata letak 2 kolom di 390px. Yang berubah hanya tujuan tautan: `effectiveUrl(site)`
memakai `lanUrl` (IP LAN + jembatan TCP untuk situs loopback-only) saat halaman dibuka lewat
IP LAN, dan tetap `url` loopback saat dibuka dari PC. Karena jembatan meneruskan TCP apa adanya,
situs yang dibuka dari HP tetap memakai host IP LAN di address bar dan seluruh aset/redirect
bekerja tanpa penulisan ulang.

## Gerak

- Satu gerakan tanda tangan: `.stamp.just-died .cancel` → `stamp-in` 460ms
  `cubic-bezier(.16, 1, .3, 1)` (opacity 0→0.84, scale 1.65→1, blur 2px→0). Dipicu hanya saat
  status berubah hidup → mati, bukan saat muat awal.
- Hover prangko: transform + drop-shadow 180ms; tombol/menu 150–200ms.
- `prefers-reduced-motion: reduce` mematikan semua animasi dan transisi (durasi 0.001ms).

## Aksesibilitas

- Kontras teks AA terverifikasi untuk seluruh token di atas; placeholder ≥ 4.5:1.
- Fokus keyboard: `/` fokus ke pencarian, `Esc` membersihkan/menutup, cincin fokus 3px
  `--focus-ring` di sekitar prangko (via `:has(:focus-visible)`) dan outline di kontrol lain.
- `skip-link` ke `#daftar-situs`; landmark `header`, `main`, `footer`; dialog memakai `aria-labelledby`.
- Tombol ikon punya `aria-label` ("Aksi untuk …", "Tutup dialog"); status tidak hanya warna
  (ada teks + cap pos). Target sentuh minimum 30px; tombol 36–44px.
- Animasi dihormati sesuai preferensi pengguna.

## Bukti visual

Tangkapan di `.impeccable/review/` diambil lewat MCP browse (Chrome) pada 29 Des 2026:

- `desktop-1440.png` — `http://127.0.0.1:4790`, 1440×900, keadaan final 8 situs hidup.
- `desktop-pc-lan-mode.png` — 1440×900 setelah dukungan LAN (dibuka dari loopback, tautan tetap loopback).
- `desktop-dead.png`, `dead-tile.png` — keadaan mati + cap DITUTUP (entri uji manual sementara).
- `mobile-390-full.png` — 390×844 penuh dari loopback (skala 1.6).
- `mobile-lan.png` — 390×844 penuh dari `http://192.168.1.4:4790` (jalur HP, tautan memakai IP LAN).
- `mobile-dialog.png` — dialog Tambah situs di 390px.
- `mobile-menu.png` — menu aksi di 390px.

Semua gambar adalah tangkapan layar langsung aplikasi (bukan komposisi eksternal); tidak ada
raster lain yang dikirim ke halaman.
