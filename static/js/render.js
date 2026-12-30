import { icon } from './icons.js';

export const PALETTE = [
  { key: 'mustard', label: 'Mustard' },
  { key: 'coral', label: 'Koral' },
  { key: 'sage', label: 'Sage' },
  { key: 'sky', label: 'Langit' },
  { key: 'rose', label: 'Mawar' },
  { key: 'lilac', label: 'Lilac' },
  { key: 'cream', label: 'Krem' },
  { key: 'indigo', label: 'Indigo' },
];

const ARROW_SVG =
  '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" ' +
  'stroke-linecap="round" stroke-linejoin="round"><path d="M7 17 17 7"/><path d="M8 7h9v9"/></svg>';

export function statusInfo(site) {
  if (site.alive === true) return { label: 'Hidup', cls: 'is-live' };
  if (site.alive === false) return { label: 'Mati', cls: 'is-dead' };
  if (site.local) return { label: 'Memeriksa…', cls: 'is-unknown' };
  return { label: 'Tautan luar', cls: 'is-link' };
}

export function portLabel(site) {
  if (site.source === 'auto' || site.local) return `:${site.port}`;
  try {
    return new URL(site.url).host;
  } catch {
    return site.url;
  }
}

const LOOPBACK_HOSTS = new Set(['127.0.0.1', 'localhost', '::1', '[::1]']);
const TAILNET_RE = /^100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\./;
const PRIVATE_RE = /^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)/;

export function routeLabel(provider) {
  if (provider === 'tailscale') return 'Tailscale';
  if (provider === 'cloudflare') return 'Cloudflare';
  return provider || '';
}

function isTailnetHost(host) {
  return host.endsWith('.ts.net') || TAILNET_RE.test(host);
}

function isPrivateHost(host) {
  return (
    LOOPBACK_HOSTS.has(host) ||
    host.startsWith('127.') ||
    PRIVATE_RE.test(host) ||
    host.endsWith('.local')
  );
}

function remoteChoice(site, host) {
  const routes = Array.isArray(site.remoteUrls) ? site.remoteUrls : [];
  if (!routes.length) return null;
  const tailscale = routes.find((item) => item.provider === 'tailscale');
  const cloudflare = routes.find((item) => item.provider === 'cloudflare');
  if (isTailnetHost(host)) return tailscale?.url || null;
  if (!isPrivateHost(host)) return cloudflare?.url || tailscale?.url || null;
  return null;
}

// Dari PC (127.0.0.1/localhost) pakai URL loopback; dari HP di Wi-Fi pakai lanUrl;
// dari Tailscale/Cloudflare pakai alamat remote yang cocok bila tersedia.
export function effectiveUrl(site) {
  const host = window.location.hostname;
  const viaLoopback = LOOPBACK_HOSTS.has(host) || host.startsWith('127.');
  if (viaLoopback) return site.url;
  const remote = remoteChoice(site, host);
  if (remote) return remote;
  return site.lanUrl || site.url;
}

export function deadMessage(site) {
  if (site.source === 'auto') return `${site.name} sedang mati — port ${site.port} tidak menjawab.`;
  return `${site.name} sedang mati — alamatnya tidak menjawab.`;
}

function span(className, text) {
  const node = document.createElement('span');
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

export function buildTile(site, { justDied = false } = {}) {
  const status = statusInfo(site);
  const dead = site.alive === false;

  const slot = document.createElement('div');
  slot.className = 'slot slot-site';
  slot.dataset.id = site.id;

  const main = document.createElement(dead ? 'button' : 'a');
  main.className = `tile t-site ${status.cls}${dead ? ' is-dead' : ''}${justDied ? ' just-died' : ''}`;
  if (dead) {
    main.type = 'button';
  } else {
    main.href = effectiveUrl(site);
    main.target = '_blank';
    main.rel = 'noopener noreferrer';
  }

  const head = span('tile-head');
  const kind = span('tile-kind', `${site.source === 'auto' ? 'Lokal' : 'Manual'} · ${portLabel(site)}`);
  const statusEl = span(`status ${status.cls}`);
  statusEl.append(span('dot'), span('status-label', status.label));
  head.append(kind, statusEl);

  const body = span('tile-body');
  const chip = span('chip');
  chip.dataset.color = site.color || 'cream';
  chip.setAttribute('aria-hidden', 'true');
  const iconSrc = site.iconUrl || site.faviconUrl;
  if (iconSrc) {
    chip.classList.add('has-icon');
    const img = document.createElement('img');
    img.className = 'chip-img';
    img.alt = '';
    img.loading = 'lazy';
    img.decoding = 'async';
    img.src = iconSrc;
    img.addEventListener(
      'error',
      () => {
        img.remove();
        chip.classList.remove('has-icon');
        chip.textContent = site.monogram || '?';
      },
      { once: true },
    );
    chip.append(img);
  } else {
    chip.textContent = site.monogram || '?';
  }
  const name = document.createElement('h2');
  name.className = 'tile-name';
  name.textContent = site.name;
  body.append(chip, name);

  const foot = span('tile-foot');
  const remoteUrls = Array.isArray(site.remoteUrls) ? site.remoteUrls : [];
  if (remoteUrls.length) {
    const providers = [...new Set(remoteUrls.map((item) => routeLabel(item.provider)))];
    const route = span('tile-route', providers.filter(Boolean).join(' · '));
    route.title = remoteUrls.map((item) => item.url).join(' · ');
    foot.append(route);
  }
  const arrow = span('arrow');
  arrow.setAttribute('aria-hidden', 'true');
  arrow.innerHTML = ARROW_SVG;
  foot.append(arrow);

  main.append(head, body, foot);

  const menuBtn = document.createElement('button');
  menuBtn.type = 'button';
  menuBtn.className = 'menu-trigger';
  menuBtn.dataset.id = site.id;
  menuBtn.setAttribute('aria-haspopup', 'menu');
  menuBtn.setAttribute('aria-expanded', 'false');
  menuBtn.setAttribute('aria-label', `Aksi untuk ${site.name}`);
  menuBtn.innerHTML = icon('dots', 18);

  slot.append(main, menuBtn);
  return slot;
}

export function buildAddTile() {
  const slot = document.createElement('div');
  slot.className = 'slot slot-add';
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'tile t-add';
  const ring = span('add-ring');
  ring.setAttribute('aria-hidden', 'true');
  ring.innerHTML = icon('plus', 18);
  const text = span('add-text');
  const title = document.createElement('strong');
  title.textContent = 'Tambah situs';
  text.append(title, span('', 'Manual, di luar deteksi'));
  button.append(ring, text);
  slot.append(button);
  return slot;
}
