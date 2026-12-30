# AGENTS.md — Website Manager

Peluncur situs pribadi di `http://127.0.0.1:4790` (PC) dan `http://192.168.1.4:4790` (HP di Wi-Fi
rumah), systemd user service `website-manager.service`.

## Perintah penting

```bash
cd /home/sayuti/Documents/projects/web/website-manager
python3 -m unittest discover -s tests          # 64 tes, harus OK
systemctl --user restart website-manager.service        # terapkan perubahan backend
journalctl --user -u website-manager.service -n 50 --no-pager
curl -s http://127.0.0.1:4790/api/state | python3 -m json.tool | head -40
curl -s http://192.168.1.4:4790/api/state | python3 -m json.tool | head -20   # dari jalur LAN
```

## Peta kode

- `website_manager/detector.py` — socket `/proc/net/tcp{,6}` → PID → unit systemd → probe HTTP; port
  infrastruktur di `DEFAULT_IGNORE_PORTS`; `classify_bind` → `bind_scope` (`any`/`lan`/`loopback`);
  socket milik PID Website Manager sendiri dikecualikan (`exclude_pids`).
- `website_manager/probe.py` — probe HTTP (ikuti redirect same-host), `extract_title`,
  `extract_icon_urls` (`<link rel="icon">`/apple-touch-icon), `normalize_url`, `is_local_url`, `check_url`.
- `website_manager/icons.py` — `fetch_icon` (hanya host lokal + `data:image`, validasi magic bytes,
  batas 512 KB) + `FaviconStore` (cache `data/icons/` + `index.json`, retry TTL 5 menit).
- `website_manager/naming.py` — nama dari `<title>`/Description systemd, monogram, palet `PALETTE`.
- `website_manager/netinfo.py` — `primary_lan_ip()` (IP LAN utama via `ip route get`) dan `lan_ips()`
  (semua IP non-loopback mesin: Wi-Fi, Tailscale, docker, lxc), cache 15 dtk.
- `website_manager/routes.py` — deteksi rute Tailscale Serve (`tailscale serve status --json`) dan
  Cloudflare Tunnel (`config.yml` di `~/.cloudflared`, `~/.config/cloudflared`, `/etc/cloudflared`),
  dipetakan ke port lokalnya; `build_state` menempel `remoteUrls` per situs.
- `website_manager/bridge.py` — `TcpBridge` (teruskan byte dua arah) + `BridgeManager` (selaraskan port
  loopback yang dijembatani di IP LAN). Listener bridge hanya di IP LAN, bukan 0.0.0.0.
- `website_manager/store.py` — `sites.json` (manual), `prefs.json` (hidden), `detected.json` (cache);
  validasi input; `build_state` mengisi `url` (PC) + `lanUrl` (HP) dan top-level `lanIp`;
  `faviconUrl` diisi `hub.state()` dari cache ikon (`iconUrl` manual tetap menang).
- `website_manager/hub.py` — refresh berkala + probe manual; 2× gagal berturut-turut baru `alive=False`;
  sebar warna untuk situs baru; ambil favicon situs hidup (auto + manual lokal); `_sync_bridges()`
  membuka bridge untuk auto `bind_scope=loopback` yang hidup + entri manual ber-host loopback.
- `website_manager/server.py` — handler HTTP, CSP, cek Host/Origin (loopback + `netinfo.lan_ips()`), rute
  API termasuk `GET /api/icon/<id>` (CSP `default-src 'none'`), berkas statis.
- `server.py` — CLI; default `--host 0.0.0.0` (PC + Wi-Fi), `--host 127.0.0.1` untuk PC saja;
  print alamat PC + HP saat start.
- `static/manifest.webmanifest` + `static/icons/` — PWA: user install sendiri lewat Chrome dari
  `127.0.0.1`/localhost (`<link rel="manifest">` di `static/index.html`; MIME `.webmanifest` di
  `website_manager/server.py`). Tidak ada launcher `.desktop` kustom yang di-install (sudah dihapus atas
  permintaan user). `scripts/start-website-manager.sh` hanya menjalankan server.
- `static/js/` — modul ES: `app.js` (state + render + event + jam; `SITE_GROUPS`/`buildGroup`
  mengelompokkan ubin ke `Hidup` → `Mati` → `Tautan luar` ke `#groups`), `render.js` (ubin bento +
  `effectiveUrl` + chip ikon `iconUrl || faviconUrl` dengan fallback monogram), `dialogs.js`,
  `menu.js`, `api.js`, `toast.js`, `icons.js`.
- `static/app.css` + `static/tiles.css` — token, header, kisi bento, ubin seragam, kelompok
  status (`.site-group`, `.group-head`); lihat `DESIGN.md`. Mockup asal di `mockups/bento/`;
  UI album prangko lama di `archive/ui-album-prangko/`.

## Konvensi

- Python 3 stdlib saja untuk backend; frontend vanilla JS/CSS tanpa build step dan tanpa CDN.
- Jangan menaruh data pengguna di kode; runtime hanya di `data/` (diabaikan Git).
- Default bind `0.0.0.0` untuk akses HP di Wi-Fi rumah; jangan menambah CORS, jangan
  port-forward ke internet. Cek Host/Origin tetap wajib (hanya loopback + IP mesin + port server).
- Tautan ubin: `effectiveUrl(site)` memilih `url` saat halaman dibuka via loopback, `lanUrl`
  saat via IP LAN, dan `remoteUrls` (Tailscale saat via tailnet/ts.net, Cloudflare saat via host
  publik) bila ada. Jangan memakai `site.url` langsung untuk href/menu/salin alamat.
- Semua ubin situs + ubin Tambah situs wajib satu ukuran (slot 3 kolom × 1 baris di desktop,
  3 kolom di tablet, 1 kolom di HP). Jangan menambah kartu sorotan atau ubin tinggi.
- Ubin situs dibangun `render.js` (`buildTile`) ke `#grid` (`.tile-slots` display:contents);
  tombol menu `⋯` (`.menu-trigger`) sibling di dalam `.slot`, bukan di dalam anchor.
- Desain aktif = Bento gelap (mockup `mockups/bento/` direvisi seragam lalu diterapkan).
- UI berbahasa Indonesia; teks tombol menyebut aksinya. Pertahankan kontras AA dan
  `prefers-reduced-motion`.
- Setelah mengubah `static/`, reload browser; setelah mengubah Python, restart `website-manager.service`
  dan jalankan ulang tes. Bridge hanya muncul setelah refresh/scan pertama.
- Gambar review ada di `.impeccable/review/` (diabaikan Git); jangan hapus tanpa alasan.
