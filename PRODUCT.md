# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

delegated: Python 3 stdlib HTTP server (zero dependencies) serving a vanilla HTML/CSS/JS frontend, dijalankan sebagai systemd user service di 0.0.0.0:4790 (PC + Wi-Fi rumah). Alasan: launcher harus ringan, tahan restart, tanpa langkah build, auto-detect butuh akses proses/port mesin, dan bisa dibuka dari HP di Wi-Fi rumah.

## Users

Sayuti, pemilik satu mesin Linux yang menjalankan banyak website/dashboard pribadi (Next.js, FastAPI, Python). Dipakai di browser desktop saat butuh membuka situs miliknya sendiri dengan cepat, sesekali dari layar sempit. Satu pengguna, tanpa login.

## Product Purpose

Menjadi satu halaman peluncur (launcher) untuk semua website yang dimiliki: deretan ikon situs, klik ikon → situs terbuka. Berhasil bila semua situs yang sedang hidup dan situs manual langsung terlihat, statusnya jelas, dan satu klik membuka tujuan yang benar.

## Positioning

Bukan sekadar daftar bookmark: situs lokal ditemukan otomatis dari port + service systemd yang benar-benar berjalan di mesin, digabung dengan entri manual; status hidup/mati ikut diperbarui, dan pemilik bisa mengatur nama, ikon, atau menyembunyikan entri tanpa menyentuh kode.

## Operating Context

- Mesin: Linux, service systemd user (`meja-cockpit`, `clip-studio-frontend`, `clip-studio-backend`, `agy-quota-monitor`, `opencode-setup-web`, `proyekku`, `tokenharbor-proxy`, dll) dan proses ad-hoc.
- Dari PC semua akses lewat `http://127.0.0.1:<port>`; dari HP di Wi-Fi rumah lewat `http://192.168.1.4:4790` dan tautan ubin memakai IP LAN (`lanUrl`). Sebagian service hanya bind ke loopback (ProyekKu, AGY Quota Monitor, Token Harbor) sehingga dijembatani TCP oleh Website Manager di IP LAN port yang sama; Meja Cockpit bind ke IP LAN; sisanya bind `0.0.0.0`.
- Bahasa antarmuka: Indonesia, santai dan lugas.

## Capabilities and Constraints

- Grid ikon website; klik membuka situs di tab baru.
- Auto-detect lokal: memindai port TCP yang listen, mem-probe HTTP, mengambil judul halaman dan deskripsi service systemd; hasil dipakai untuk tile otomatis.
- Entri manual: tambah, ubah, hapus (nama, URL, ikon/monogram, warna, catatan).
- Entri otomatis bisa disembunyikan dan ditampilkan lagi.
- Status hidup/mati tiap situs, pencarian cepat, pindai ulang.
- Hanya jaringan rumah (Wi-Fi/LAN): Website Manager bind `0.0.0.0:4790`, tanpa PIN/login (pilihan user), tanpa data keluar mesin; `--host 127.0.0.1` tersedia untuk mode PC saja.
- Tautan ubin menyesuaikan asal halaman: dari PC memakai loopback (`url`), dari HP memakai `lanUrl` (IP LAN + jembatan TCP untuk situs loopback-only).
- Desain UI aktif: Bento Grid gelap dengan semua ubin situs + Tambah situs berukuran sama (diterapkan dari `mockups/bento/`; UI album prangko lama diarsipkan).
- Validasi Host/Origin hanya mengizinkan loopback + alamat IP milik mesin ini dan port server.
- Tidak ada fitur chat (dikonfirmasi user: murni dashboard launcher).

## Brand Commitments

Nama kerja: **Website Manager** — pusat kendali situs pribadi. Tidak ada aset merek sebelumnya.

## Evidence on Hand

- Port dan service nyata terdeteksi di mesin (lihat `data/detected.json` setelah pindai pertama): ProyekKu :3001, Clip Studio :3200 + API :8765, Meja Cockpit :3040, OpenCode Setup :4780, AGY Quota Monitor :8781, Token Harbor :8788, server statis :8080, OWASP Juice Shop :3311.
- Proyek terkait: `/home/sayuti/Documents/projects/web/proyekku`, `/home/sayuti/Documents/projects/opencode/opencode-setup-web`, `/home/sayuti/Documents/projects/content/clip-studio`, `/home/sayuti/Documents/projects/trading/tradingview-tools/cockpit`.

## Product Principles

- Satu klik dari halaman ini ke situs tujuan; tidak ada langkah perantara.
- Kondisi nyata mesin tercermin di layar; status mati ditampilkan jujur, bukan disembunyikan.
- Pengguna tetap pegang kendali: entri manual dan penyembunyian bisa diatur dari UI.
- Lokal, ringan, tanpa dependensi eksternal.
