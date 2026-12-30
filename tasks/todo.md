# Todo — Website Manager

## Task 1 — Backend + tes
- [x] `website_manager/detector.py`, `website_manager/probe.py`, `website_manager/naming.py`, `website_manager/store.py`, `website_manager/hub.py`, `website_manager/server.py`, `server.py`
- [x] `tests/` unit + API, `python3 -m unittest discover -s tests` hijau (41 tes)

## Task 2 — Frontend album prangko
- [x] `static/index.html`, `static/app.css`, `static/stamps.css`, `static/js/` (7 modul)
- [x] Verifikasi browser desktop (1440×900) + mobile (390×844), interaksi (cari, filter, tambah, sunting, hapus, salin, sembunyikan/tampilkan, pindai, buka situs), console bersih, tanpa overflow, kontras AA, reduced motion

## Task 3 — Operasional
- [x] `scripts/start-website-manager.sh`, `systemd/website-manager.service`, terpasang di `~/.config/systemd/user/website-manager.service` (enabled + active)
- [x] Service running, `curl http://127.0.0.1:4790/api/state` menampilkan 8 situs nyata

## Task 4 — Verifikasi akhir + dokumen
- [x] Tes ulang (41 OK), screenshot akhir di `.impeccable/review/`, detektor impeccable bersih, review kode
- [x] `README.md`, `DESIGN.md`, `AGENTS.md`, laporan bukti

## Task 5 — Akses dari HP via Wi-Fi rumah
- [x] Website Manager bind `0.0.0.0:4790`; Host/Origin guard menerima IP LAN mesin (`netinfo.lan_ips()`)
- [x] `lanUrl` per situs + `lanIp` di state; frontend `effectiveUrl()` memilih loopback vs LAN
- [x] Jembatan TCP LAN (`website_manager/bridge.py`) untuk situs loopback-only (ProyekKu :3001, AGY :8781, Token Harbor :8788) + entri manual loopback; exclude PID Website Manager dari scan
- [x] Tes: 52 OK (bridge nyata, netinfo, lanUrl, Host/Origin LAN); verifikasi browser dari `http://192.168.1.4:4790` + klik ProyekKu lewat LAN
- [x] Service restart, curl LAN semua 8 situs OK, dokumen diperbarui

## Task 6 — Mockup redesign arah Bento (tanpa mengubah UI lama)
- [x] Referensi 3 gambar di `references/` + user pilih arah Bento (no. 3)
- [x] Mockup statis `mockups/bento/` (index.html, style.css, app.js) + salinan `static/mockups/bento/` untuk dibuka lewat server
- [x] Data asli 7 situs + 1 tersembunyi; interaksi: cari `/`, toggle status mati, rescan simulasi, dialog Tambah situs, toast
- [x] Verifikasi 1440×900, 768×1024, 390×844; CSP Website Manager; console bersih; detektor impeccable 0 temuan; 52 tes app tetap OK
- [x] Preview di `mockups/bento/previews/` + `mockups/bento/README.md`; UI lama di `/` tidak diubah

## Task 7 — Terapkan desain Bento ke aplikasi asli
- [x] Arsipkan UI album prangko lama ke `archive/ui-album-prangko/` (index, css, js, favicon, DESIGN.md, screenshot)
- [x] Tulis ulang `static/index.html`, `static/app.css`, `static/tiles.css`, `static/js/app.js`, `static/js/render.js`, favicon
- [x] Semua ubin situs + Tambah situs seragam (310×150 desktop, 350×138 tablet, 362×132/133 HP); hero+filter, jam live, aksi cepat, kolofon
- [x] Fitur tetap: deteksi otomatis, status hidup/mati + toast, cari `/`, filter Semua/Lokal/Manual/Mati, empty state, tambah/sunting/hapus manual, sembunyikan/tampilkan otomatis, salin alamat (timeout fallback), pindai ulang, LAN `lanUrl`
- [x] Verifikasi browser 1440×900, 768×1024, 390×844; dialog/menu/confirm/empty/dead; LAN href; console bersih; detector 0; 52 tes OK
- [x] Perbarui `DESIGN.md`, `README.md`, `AGENTS.md`, `PRODUCT.md`, screenshot `.impeccable/review/`, hapus salinan `static/mockups`

## Task 8 — PWA (launcher via Chrome)
- [x] Ikon PNG `static/icons/` (180/192/512/maskable-512) + `static/manifest.webmanifest` + link di `index.html` + MIME `.webmanifest` di server
- [x] Verifikasi: manifest & ikon HTTP 200, 52 tes OK, service aktif
- [x] **Dihapus atas permintaan user:** launcher `.desktop` kustom (`~/Desktop/Website Manager.desktop`, `~/.local/share/applications/website_manager.desktop`, ikon hicolor, profil `~/.config/website_manager-chrome`, `launcher/`, `scripts/website_manager-launcher.sh`) — user install sendiri lewat PWA Chrome

## Task 9 — Kelompokkan situs Hidup & Mati
- [x] `#groups` + `SITE_GROUPS`/`buildGroup` di `app.js`: kelompok Hidup → Mati → Tautan luar, judul + dot + jumlah; Mati kosong menampilkan catatan; tampilan utama selalu dua kelompok; filter/cari hanya kelompok berisi
- [x] `static/index.html` (bento-head dipisah dari #groups), `static/tiles.css` (group-head/dot/title/count/empty), ubin tetap seragam 310×150 / 350×138 / 362×133
- [x] Verifikasi: default Hidup:5 + Mati:7 (data asli), cari/filter, empty state, hide/restore Nocturne, tambah/hapus manual masuk kelompok Mati, desktop/tablet/HP tanpa overflow, console bersih, detect 0, 52 tes OK
- [x] Bukti before/after: `/home/sayuti/Pictures/browse-screenshot/2026-12-29-website_manager-grup-hidup-mati-sebelum-sesudah.png`; docs & review screenshot diperbarui

## Task 10 — Ikon ubin pakai favicon asli website
- [x] `website_manager/probe.py`: `extract_icon_urls` (`rel=icon`, apple-touch-icon, `data:image`), `ProbeResult.icon_urls`; `website_manager/detector.py`: `iconCandidates` (link + fallback `/favicon.ico`)
- [x] `website_manager/icons.py`: `fetch_icon` (hanya host lokal + `data:image`, magic bytes, ≤512 KB, tolak HTML/script SVG) + `FaviconStore` (cache `data/icons/`, TTL gagal 5 menit); `GET /api/icon/<id>` CSP ketat
- [x] `website_manager/hub.py`: ambil favicon situs hidup auto + manual lokal, isi `faviconUrl` di state; entri manual `iconUrl` tetap menang
- [x] `static/js/render.js` + `static/tiles.css`: chip favicon (latar gelap netral, contain+padding) dengan fallback monogram saat gagal; `gridSignature` ikut `faviconUrl`
- [x] Tes: 64 OK (favicon fetch/data URI/cache/route/fallback); service restart; 5 situs dapat favicon (Clip Studio, Kopi Senja, Meja Cockpit, OpenCode Desktop, ProyekKu), AGY fallback monogram; desktop/HP/LAN console 0, tanpa overflow, ukuran ubin tetap 310×150 / 362×133
- [x] Bukti before/after: `/home/sayuti/Pictures/browse-screenshot/2026-12-29-website_manager-favicon-ubin-sebelum-sesudah.png`; docs diperbarui
