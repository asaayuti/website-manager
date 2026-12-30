# Website Manager — album situs pribadi

Peluncur lokal untuk semua website yang berjalan di mesin ini. Tiap situs tampil sebagai satu
ubin seragam di kisi **Bento** gelap; klik ubin yang hidup untuk membuka situsnya di tab baru.
Situs lokal ditemukan otomatis dari port + service systemd yang benar-benar berjalan, dan kamu
bisa menambah situs manual, menyunting, menyembunyikan, atau menghapusnya.

**Buka di PC:** <http://127.0.0.1:4790>
**Buka di HP (Wi-Fi rumah):** <http://192.168.1.4:4790> — kalau IP LAN PC berubah, cek `ip -4 -o addr show scope global`.

Desain **Bento Grid** (dari mockup `mockups/bento/`) sudah diterapkan sebagai UI utama. Desain
album prangko lama diarsipkan di `archive/ui-album-prangko/`.

## Fitur

- **Kisi Bento seragam + dikelompokkan status** — header berisi hero (judul + pencarian `/` +
  filter), jam, dan aksi cepat; di bawahnya ubin situs dikelompokkan otomatis menjadi **Hidup**
  lalu **Mati** (plus **Tautan luar** bila ada), masing-masing dengan judul + jumlah. Semua ubin
  situs + ubin **Tambah situs** berukuran sama (3 kolom × 1 baris di desktop). Tiap ubin punya
  chip ikon situs asli (favicon diambil otomatis, fallback monogram berwarna), jenis + port, nama,
  status, panah buka, dan tombol menu `⋯`. Saat mencari/menyaring, hanya kelompok yang punya
  hasil yang ditampilkan.
- **Deteksi otomatis lokal** — memindai socket TCP yang listen (`/proc/net/tcp` + `tcp6`),
  memetakan PID → unit systemd user → deskripsi service, lalu mem-probe HTTP dan mengambil
  `<title>` halaman sebagai nama. Hanya halaman HTML berjudul yang masuk; port infrastruktur
  (DNS, adb, Syncthing, cloudflared, opencode-cli, dll.) diabaikan. Favicon dicari dari
  `<link rel="icon">`/apple-touch-icon lalu fallback `/favicon.ico`, diunduh **hanya dari host
  lokal**, divalidasi, dan di-cache di `data/icons/` (disajikan lewat `/api/icon/<id>`).
- **Entri manual** — tambah situs lewat tombol **Tambah situs** atau ubin tambah di ujung kisi.
  Isi nama, alamat (boleh tanpa `http://`), warna chip, monogram 1–2 huruf, dan URL ikon opsional.
  Situs manual dengan port lokal yang sama menggantikan entri hasil deteksi.
- **Sembunyikan / tampilkan lagi** — entri otomatis bisa disembunyikan lewat menu `⋯`;
  daftar tersembunyi ada di tautan *Situs tersembunyi* di bar kolofon. Entri yang
  disembunyikan juga tidak dijembatani ke LAN (bridge-nya ditutup).
- **Cari & saring** — tombol `/` memfokuskan pencarian; tab `Semua`, `Lokal`, `Tailscale`, `Manual`, `Mati`.
- **Status hidup** — pemindaian latar tiap 8 detik dan tombol **Pindai ulang**. Situs baru
  dicap mati setelah gagal dua kali berturut-turut, supaya probe yang lambat tidak membuat
  status salah.
- **Akses dari HP (Wi-Fi rumah)** — Website Manager bind `0.0.0.0:4790`. Saat dibuka dari HP, tautan
  ubin otomatis memakai IP LAN PC (`lanUrl`); situs yang hanya listen di `127.0.0.1`
  (ProyekKu :3001, AGY Quota Monitor :8781, Token Harbor :8788, entri manual loopback)
  dijembatani TCP oleh Website Manager di IP LAN dengan port yang sama (`website_manager/bridge.py`). Dari PC
  (`127.0.0.1`) tautan tetap memakai alamat loopback.
- **Tailscale Serve & Cloudflare Tunnel** — rute yang mengarah ke service lokal dideteksi
  otomatis (`tailscale serve status --json`, config cloudflared), ditandai di ubin, dan bisa
  dibuka/disalin lewat menu `⋯`. Saat Website Manager dibuka via tailnet/host publik, tautan ubin otomatis
  memakai alamat remote yang cocok.
- **Lokal & Wi-Fi rumah** — tanpa login/PIN, tanpa dependensi di luar Python 3 stdlib.

## Menjalankan

Service systemd user sudah terpasang (`~/.config/systemd/user/website-manager.service`):

```bash
systemctl --user status website-manager.service
systemctl --user restart website-manager.service
journalctl --user -u website-manager.service -f
```

Manual (tanpa systemd):

```bash
cd /home/sayuti/Documents/projects/web/website-manager
./scripts/start-website-manager.sh                       # 0.0.0.0:4790 (PC + Wi-Fi rumah)
python3 server.py --port 4790 --data-dir ./data # sama, default --host 0.0.0.0
python3 server.py --host 127.0.0.1 --port 4790  # PC saja
```

Saat start, log menampilkan alamat PC dan alamat HP:

```text
Website Manager berjalan di http://0.0.0.0:4790 (data: /home/sayuti/Documents/projects/web/website-manager/data)
  dari PC: http://127.0.0.1:4790  |  dari HP (Wi-Fi rumah): http://192.168.1.4:4790
```

## Install sebagai aplikasi (PWA Chrome)

Cara utama membuat ikon Desktop/dock adalah lewat PWA Chrome:

1. Buka http://127.0.0.1:4790 di Chrome (harus `127.0.0.1` / `localhost`, bukan IP LAN).
2. Klik ikon **Install** di address bar, atau menu ⋮ → *Cast, save and share* → *Install page as app…*
   (label bisa beda tergantung versi Chrome).
3. Chrome membuat launcher & ikon **Website Manager** sendiri di Desktop/dock/menu aplikasi.

### Launcher Desktop manual (opsional)

Launcher `.desktop` kustom tidak di-install otomatis oleh repo. Kalau perlu membuat/menyalinnya
sendiri (misalnya setelah ganti nama file launcher):

```bash
cat > ~/Desktop/Website-Manager.desktop <<'EOF'
[Desktop Entry]
Version=1.0
Terminal=false
Type=Application
Name=Website Manager
Exec=/opt/google/chrome/google-chrome --profile-directory=Default --app-id=oahcmhfhopmggmmjlkaodiljojfgiekn
Icon=/home/sayuti/.local/share/icons/hicolor/512x512/apps/chrome-oahcmhfhopmggmmjlkaodiljojfgiekn-Default.png
StartupWMClass=chrome-oahcmhfhopmggmmjlkaodiljojfgiekn-Default
EOF
chmod +x ~/Desktop/Website-Manager.desktop
gio set ~/Desktop/Website-Manager.desktop metadata::trusted true
```

`app-id` dan path ikon di atas milik instalasi PWA di mesin ini; sesuaikan lewat file
`~/.local/share/applications/chrome-*-Default.desktop` bila berbeda. Di GNOME, file `.desktop`
yang baru dibuat/di-rename wajib punya `metadata::trusted true`; tanpa itu icon Desktop
disembunyikan. Jika icon belum muncul, refresh Desktop atau login ulang singkat.

Pendukung PWA: `static/manifest.webmanifest` (nama, warna, `display: standalone`) + `static/icons/`
(`icon-192.png`, `icon-512.png`, `icon-maskable-512.png`, `icon-180.png`) + `<link rel="manifest">`
di `static/index.html`; MIME `.webmanifest` dilayani `website_manager/server.py`. Untuk menghapus hasil
install PWA: buka `chrome://apps` → hapus Website Manager, atau hapus entri `chrome-*-Default.desktop` milik
Website Manager di `~/.local/share/applications/`.

## Data

Semua data runtime ada di `data/` (diabaikan Git):

| Berkas | Isi |
|---|---|
| `data/sites.json` | Entri manual (nama, URL, warna, monogram, iconUrl). |
| `data/prefs.json` | Daftar id entri otomatis yang disembunyikan. |
| `data/detected.json` | Cache hasil deteksi terakhir (nama, URL, kandidat ikon, status, waktu cek). |
| `data/icons/` | Cache favicon situs (`<id>.<ext>` + `index.json`); dibuat ulang saat scan berikutnya. |

Menghapus `data/` mengembalikan Website Manager ke keadaan awal; pemindaian berikutnya mengisi ulang
entri otomatis.

## API

Endpoint menerima `Host` loopback (`127.0.0.1` / `localhost` / `::1`) dan alamat IP milik
mesin ini (mis. `192.168.1.4`, `100.86.22.78`); host asing ditolak `403`. Request tulis dengan
`Origin` asing atau port berbeda ditolak `403`. Field `lanUrl` di tiap situs berisi alamat yang
dipakai saat halaman dibuka dari HP; `lanIp` berisi IP LAN utama mesin.

| Method | Path | Fungsi |
|---|---|---|
| GET | `/api/state` | State lengkap: `sites`, `hidden`, `stats`, `lastScan` (tiap situs punya `iconUrl` manual + `faviconUrl` hasil deteksi). |
| GET | `/api/health` | `{"ok": true}`. |
| GET | `/api/icon/<id>` | Favicon ter-cache untuk situs (`image/*`), 404 bila tidak ada. |
| POST | `/api/refresh` | Pindai sekarang, kembalikan state baru. |
| POST | `/api/sites` | Tambah situs manual (`name`, `url`, `color?`, `monogram?`, `iconUrl?`). |
| PUT | `/api/sites/<id>` | Sunting sebagian field situs manual. |
| DELETE | `/api/sites/<id>` | Hapus situs manual. |
| POST | `/api/hidden` | Sembunyikan entri otomatis (`{"id": "auto-3001"}`). |
| DELETE | `/api/hidden/<id>` | Tampilkan lagi entri otomatis. |

Contoh:

```bash
curl -s http://127.0.0.1:4790/api/state | python3 -m json.tool
curl -s -X POST http://127.0.0.1:4790/api/sites \
  -H 'Content-Type: application/json' \
  -d '{"name":"Jurnal","url":"http://127.0.0.1:5000","color":"sage"}'
```

## Struktur

```text
website_manager/
├── server.py               # entrypoint CLI (default --host 0.0.0.0)
├── website_manager/
│   ├── detector.py         # /proc sockets → PID → systemd → probe HTTP + bind_scope + kandidat ikon
│   ├── probe.py            # probe HTTP, ekstrak <title> & <link rel="icon">, validasi URL, cek lokal
│   ├── icons.py            # unduh/validasi favicon lokal + cache data/icons/
│   ├── naming.py           # pembersih nama, monogram, palet tinta
│   ├── netinfo.py          # IP LAN utama + daftar IP milik mesin
│   ├── routes.py           # rute Tailscale Serve + Cloudflare Tunnel per port lokal
│   ├── bridge.py           # jembatan TCP LAN-IP:port → 127.0.0.1:port
│   ├── store.py            # sites/prefs/detected JSON + validasi + build_state (+lanUrl)
│   ├── hub.py              # loop pindai berkala, status manual, jembatan, state publik
│   └── server.py           # HTTP handler, routing, header keamanan, cek Host/Origin
├── static/
│   ├── index.html
│   ├── app.css             # token, tipografi, header, dialog, menu, toast, responsif
│   ├── tiles.css           # kisi bento, ubin seragam, chip, status, menu, keadaan kosong
│   ├── favicon.svg
│   ├── manifest.webmanifest   # PWA: nama, warna, ikon 192/512/maskable
│   ├── icons/              # icon-180/192/512/maskable-512.png
│   ├── fonts/              # Bricolage Grotesque + Fragment Mono (woff2, OFL)
│   └── js/                 # app, api, render, dialogs, menu, toast, icons (ES modules)
├── tests/                  # unittest (64 tes)
├── mockups/bento/          # mockup asal Bento + preview (referensi desain)
├── archive/ui-album-prangko/  # UI album prangko lama (index/css/js/screenshot)
├── references/             # 3 gambar referensi desain
├── scripts/start-website-manager.sh
├── systemd/website-manager.service
├── PRODUCT.md · DESIGN.md
└── tasks/
```

## Tes

```bash
cd /home/sayuti/Documents/projects/web/website-manager
python3 -m unittest discover -s tests
```

Mencakup parser socket, pemilihan host probe, `classify_bind`, pembersih nama, kontras palet,
probe HTTP (redirect/401/JSON/error) + ekstraksi link ikon, unduh/validasi/cache favicon
(termasuk penolakan HTML, SVG ber-script, URL internet, dan retry TTL), validasi + persistensi
store, penggabungan state + `lanUrl` + `faviconUrl`, API (termasuk rute `/api/icon/<id>`,
penolakan Host/Origin asing, penerimaan Host IP LAN, path traversal), jembatan TCP nyata
(HTTP lewat bridge), dan deteksi IP LAN dari output `ip`.

## Keamanan

- Default bind `0.0.0.0:4790` agar HP di Wi-Fi rumah bisa mengakses. Tanpa login/PIN: siapa pun
  di jaringan yang sama bisa membuka album dan mengubah entri. Jangan buka Wi-Fi publik atau
  port-forward 4790 ke internet. Pakai `--host 127.0.0.1` bila hanya untuk PC.
- Validasi `Host` hanya loopback + alamat IP milik mesin ini; `Origin` request tulis harus cocok
  host mesin + port server; tanpa header CORS.
- Jembatan LAN (`bridge.py`) hanya membuka listener di IP LAN untuk port yang terbukti
  loopback-only atau entri manual ber-host loopback, dan meneruskannya ke `127.0.0.1`; socket
  milik proses Website Manager sendiri dikecualikan dari pemindaian (`exclude_pids`).
- CSP ketat (`default-src 'self'`), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`,
  `Referrer-Policy: no-referrer`; berkas statis dilayani hanya dari `static/`.
- URL manual hanya `http`/`https`; tidak ada kredensial di URL.
- Favicon hanya diunduh dari host lokal/data URI (bukan internet), maksimal 512 KB, divalidasi
  sebagai gambar; SVG ber-script ditolak dan respons ikon memakai CSP `default-src 'none'`.
- Tidak ada data yang dikirim keluar mesin, kecuali browser memuat URL ikon eksternal bila
  kamu sendiri yang mengisinya.
