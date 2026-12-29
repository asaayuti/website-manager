# Mockup Bento — Markas

Mockup arah **Bento Grid** (referensi no. 3) untuk redesign Markas. **Sudah diterapkan ke UI
utama** di `static/` (http://127.0.0.1:4790); folder ini jadi arsip desain + preview. UI album
prangko lama ada di `archive/ui-album-prangko/`.

**Revisi:** semua ubin situs + ubin Tambah situs sekarang **berukuran sama** (3 kolom × 1 baris
di desktop = ±310×150, seperti kotak Clip Studio). Tidak ada lagi ubin sorotan biru ProyekKu
atau ubin tinggi Meja Cockpit. Hero, jam, dan aksi cepat tetap sebagai header di luar grid
ubin situs.

## Cara lihat

Desain ini **sudah menjadi UI utama** di http://127.0.0.1:4790 (dan http://192.168.1.4:4790 dari
HP). Salinan statis di `static/mockups/bento/` sudah dihapus karena mockup telah diterapkan;
folder ini menyimpan sumber mockup + preview di `previews/`.

## Isi mockup

- **Hero** — wordmark Markas, ringkasan `7 situs · 7 hidup`, pencarian `/` (interaktif, menyaring
  ubin dan menampilkan keadaan kosong).
- **Waktu lokal** — jam + tanggal (live).
- **Aksi cepat** — tombol Pindai ulang (simulasi 0,9 dtk) dan Tambah situs (membuka dialog).
- **Ubin situs seragam** — ProyekKu (`P`), AGY Quota Monitor (`AQ`), OWASP Juice Shop (`OJ`),
  Meja Cockpit (`MC`), Clip Studio (`CS`), Nocturne (`N`), OpenCode Desktop (`OD`), plus ubin
  **Tambah situs** — semuanya satu ukuran (3 kolom × 1 baris) dengan struktur sama: jenis + port,
  status `Hidup`, chip monogram berwarna, nama, dan tombol panah.
- **Tambah situs** — dialog gelap dengan field Nama, Alamat, 8 pilihan warna; situs baru muncul
  sebagai ubin sesi itu dengan ukuran yang sama (tidak disimpan; reload mengembalikan data).
- **Bar kolofon** — status jaringan rumah + waktu pindai, tautan *Situs tersembunyi 1* (Token
  Harbor), tombol *Pratinjau status mati* (toggle OWASP Juice Shop ke `Mati`), dan tag *Mockup · Bento*.
- **Data**: 7 situs asli Markas (semua hidup), 1 tersembunyi (Token Harbor). Tautan membuka situs lewat IP LAN.

## File

| File | Isi |
|---|---|
| `index.html` | Struktur halaman + ikon SVG inline. |
| `style.css` | Token warna, grid 12 kolom, ubin seragam, dialog, responsif (≤960px 6 kolom, ≤620px 1 kolom), reduced-motion. |
| `app.js` | Jam, pencarian, toggle status mati, rescan simulasi, dialog tambah situs. |
| `previews/desktop.png` | 1440×900, 7 situs + ubin tambah, 4 ubin per baris. |
| `previews/tablet.png` | 768×1024, 2 ubin per baris. |
| `previews/mobile.png` | 390×844 (full page), 1 kolom seragam. |
| `previews/dead.png` | 1440×900, pratinjau status mati. |
| `previews/dialog.png` | Dialog Tambah situs (desktop). |
| `previews/mobile-dialog.png` | Dialog Tambah situs (390px). |
| `previews/search-empty.png` | Keadaan pencarian tanpa hasil. |

## Catatan verifikasi

- Ukuran ubin situs + tambah: 1440px → 310×150 (semua 8 ubin sama), 768px → 350×138 (semua sama),
  390px → 362×132/133 (semua sama, selisih pembulatan); tidak ada overflow horizontal.
- 1440×900 muat satu layar tanpa scroll (sisa ruang di bawah kolofon).
- Console browser bersih; font Bricolage Grotesque + Fragment Mono termuat.
- Detektor impeccable: 0 temuan; kontras teks AA.
- Diuji lewat server Markas (`/static/mockups/bento/`) dengan CSP aktif: pencarian, toggle status
  mati, dialog tambah situs (ubin baru ikut berukuran sama), dan toast berjalan.
