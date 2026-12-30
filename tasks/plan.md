# Rencana — Website Manager (launcher situs pribadi)

> Revisi: desain album prangko sudah diganti **Bento Grid** dan diterapkan ke UI utama
> (lihat `tasks/todo.md` Task 7 dan `DESIGN.md`); UI lama diarsipkan di `archive/ui-album-prangko/`.

## Tujuan
Website launcher lokal di `http://127.0.0.1:4790`: kisi ikon situs yang dimiliki, klik → situs terbuka. Deteksi otomatis service lokal + entri manual. Lokal only, tanpa login, tanpa chat.

## Arsitektur
- **Backend:** Python 3 stdlib (`http.server.ThreadingHTTPServer`), tanpa dependensi.
  - `website_manager/detector.py` — baca socket listen dari `/proc/net/tcp{,6}`, map inode→PID→cgroup unit→deskripsi systemd, probe HTTP (`GET /`, ikuti redirect ≤2, ambil `<title>`), filter non-HTML, abaikan port infra.
  - `website_manager/store.py` — `data/sites.json` (manual), `data/prefs.json` (tersembunyi), `data/detected.json` (cache deteksi); merge manual mengungguli auto dengan URL sama.
  - `website_manager/server.py` — routing statis + API JSON: `GET /api/state`, `POST /api/refresh`, `POST/PUT/DELETE /api/sites`, `POST /api/hidden`, `DELETE /api/hidden/<id>`. Validasi Origin/Host lokal, skema URL http/https.
  - `server.py` — entrypoint: background scanner tiap 8 dtk + sinyal shutdown.
- **Frontend:** `static/index.html`, `static/app.css`, `static/app.js`, font lokal `static/fonts/` (Bricolage Grotesque variable + Fragment Mono).
  - Dunia visual: album prangko (lihat surface brief `.impeccable`), mode Operate, code-led.
  - Fitur: grid prangko (monogram/ikon, nama, port, status), cap DITUTUP untuk mati, cari `/`, filter Semua/Lokal/Manual/Mati, tambah/sunting/hapus manual, sembunyikan/tampilkan auto, salin alamat, pindai ulang, toast, dialog aksesibel, responsif 390–1440px, reduced-motion.
- **Operasional:** `scripts/start-website-manager.sh`, unit `~/.config/systemd/user/website-manager.service` (enable + start), README, DESIGN.md.
- **Tes:** `unittest` untuk parser socket, pembersih nama, probe HTTP (server tes lokal), merge/store, API (server thread + data dir sementara). Verifikasi browser nyata via MCP browse (desktop 1440×900 + mobile 390×844): screenshot, console, interaksi (cari, filter, tambah, sunting, hapus, sembunyikan, pindai, klik).

## Scope OUT
- Chat, login/auth, multi-user, deployment publik, TLS, database eksternal.

## Task list
1. Backend deteksi + store + API + tes unit/integrasi → `python3 -m unittest` hijau, curl API nyata.
2. Frontend album prangko (HTML/CSS/JS) → render browser desktop+mobile, interaksi lolos, console bersih.
3. Integrasi systemd + start script + README → service running, HTTP 200 di 127.0.0.1:4790, auto-detect menampilkan service nyata.
4. Verifikasi akhir (tes ulang, screenshot akhir, cek kontras/a11y, review) + DESIGN.md.
