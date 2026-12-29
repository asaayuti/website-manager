# Todo — Markas

## Task 1 — Backend + tes
- [x] `markas/detector.py`, `markas/probe.py`, `markas/naming.py`, `markas/store.py`, `markas/hub.py`, `markas/server.py`, `server.py`
- [x] `tests/` unit + API, `python3 -m unittest discover -s tests` hijau (41 tes)

## Task 2 — Frontend album prangko
- [x] `static/index.html`, `static/app.css`, `static/stamps.css`, `static/js/` (7 modul)
- [x] Verifikasi browser desktop (1440×900) + mobile (390×844), interaksi (cari, filter, tambah, sunting, hapus, salin, sembunyikan/tampilkan, pindai, buka situs), console bersih, tanpa overflow, kontras AA, reduced motion

## Task 3 — Operasional
- [x] `scripts/start-markas.sh`, `systemd/markas.service`, terpasang di `~/.config/systemd/user/markas.service` (enabled + active)
- [x] Service running, `curl http://127.0.0.1:4790/api/state` menampilkan 8 situs nyata

## Task 4 — Verifikasi akhir + dokumen
- [x] Tes ulang (41 OK), screenshot akhir di `.impeccable/review/`, detektor impeccable bersih, review kode
- [x] `README.md`, `DESIGN.md`, `AGENTS.md`, laporan bukti

## Task 5 — Akses dari HP via Wi-Fi rumah
- [x] Markas bind `0.0.0.0:4790`; Host/Origin guard menerima IP LAN mesin (`netinfo.lan_ips()`)
- [x] `lanUrl` per situs + `lanIp` di state; frontend `effectiveUrl()` memilih loopback vs LAN
- [x] Jembatan TCP LAN (`markas/bridge.py`) untuk situs loopback-only (ProyekKu :3001, AGY :8781, Token Harbor :8788) + entri manual loopback; exclude PID Markas dari scan
- [x] Tes: 52 OK (bridge nyata, netinfo, lanUrl, Host/Origin LAN); verifikasi browser dari `http://192.168.1.4:4790` + klik ProyekKu lewat LAN
- [x] Service restart, curl LAN semua 8 situs OK, dokumen diperbarui

## Task 6 — Mockup redesign arah Bento (tanpa mengubah UI lama)
- [x] Referensi 3 gambar di `references/` + user pilih arah Bento (no. 3)
- [x] Mockup statis `mockups/bento/` (index.html, style.css, app.js) + salinan `static/mockups/bento/` untuk dibuka lewat server
- [x] Data asli 7 situs + 1 tersembunyi; interaksi: cari `/`, toggle status mati, rescan simulasi, dialog Tambah situs, toast
- [x] Verifikasi 1440×900, 768×1024, 390×844; CSP Markas; console bersih; detektor impeccable 0 temuan; 52 tes app tetap OK
- [x] Preview di `mockups/bento/previews/` + `mockups/bento/README.md`; UI lama di `/` tidak diubah

## Task 7 — Terapkan desain Bento ke aplikasi asli
- [x] Arsipkan UI album prangko lama ke `archive/ui-album-prangko/` (index, css, js, favicon, DESIGN.md, screenshot)
- [x] Tulis ulang `static/index.html`, `static/app.css`, `static/tiles.css`, `static/js/app.js`, `static/js/render.js`, favicon
- [x] Semua ubin situs + Tambah situs seragam (310×150 desktop, 350×138 tablet, 362×132/133 HP); hero+filter, jam live, aksi cepat, kolofon
- [x] Fitur tetap: deteksi otomatis, status hidup/mati + toast, cari `/`, filter Semua/Lokal/Manual/Mati, empty state, tambah/sunting/hapus manual, sembunyikan/tampilkan otomatis, salin alamat (timeout fallback), pindai ulang, LAN `lanUrl`
- [x] Verifikasi browser 1440×900, 768×1024, 390×844; dialog/menu/confirm/empty/dead; LAN href; console bersih; detector 0; 52 tes OK
- [x] Perbarui `DESIGN.md`, `README.md`, `AGENTS.md`, `PRODUCT.md`, screenshot `.impeccable/review/`, hapus salinan `static/mockups`

## Task 8 — Ikon launcher desktop Ubuntu + PWA
- [x] Ikon PNG `static/icons/` (180/192/512/maskable-512) + `static/manifest.webmanifest` + link di `index.html` + MIME `.webmanifest` di server
- [x] `scripts/markas-launcher.sh` + `launcher/markas.desktop`; terpasang di `~/Desktop/Markas.desktop` (trusted) dan `~/.local/share/applications/markas.desktop`; ikon di hicolor
- [x] Verifikasi: manifest & ikon HTTP 200, desktop-file-validate valid, 52 tes OK, service aktif; screenshot desktop asli belum diambil (butuh izin computer-use)

## Task 9 — Kelompokkan situs Hidup & Mati
- [x] `#groups` + `SITE_GROUPS`/`buildGroup` di `app.js`: kelompok Hidup → Mati → Tautan luar, judul + dot + jumlah; Mati kosong menampilkan catatan; tampilan utama selalu dua kelompok; filter/cari hanya kelompok berisi
- [x] `static/index.html` (bento-head dipisah dari #groups), `static/tiles.css` (group-head/dot/title/count/empty), ubin tetap seragam 310×150 / 350×138 / 362×133
- [x] Verifikasi: default Hidup:5 + Mati:7 (data asli), cari/filter, empty state, hide/restore Nocturne, tambah/hapus manual masuk kelompok Mati, desktop/tablet/HP tanpa overflow, console bersih, detect 0, 52 tes OK
- [x] Bukti before/after: `/home/sayuti/Pictures/browse-screenshot/2026-12-29-markas-grup-hidup-mati-sebelum-sesudah.png`; docs & review screenshot diperbarui
