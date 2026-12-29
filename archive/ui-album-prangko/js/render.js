import { POSTMARK_SVG, icon } from './icons.js';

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

// Dari PC (127.0.0.1/localhost) pakai URL loopback; dari HP (IP LAN) pakai lanUrl
// yang sudah disiapkan backend (IP LAN mesin + jembatan untuk situs loopback-only).
export function effectiveUrl(site) {
  const host = window.location.hostname;
  const viaLoopback = LOOPBACK_HOSTS.has(host) || host.startsWith('127.');
  return !viaLoopback && site.lanUrl ? site.lanUrl : site.url;
}

export function deadMessage(site) {
  if (site.source === 'auto') return `${site.name} sedang mati — port ${site.port} tidak menjawab.`;
  return `${site.name} sedang mati — alamatnya tidak menjawab.`;
}

function span(className, text) {
  const node = document.createElement('span');
  node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function buildMonogram(site) {
  const node = span('monogram', site.monogram || '?');
  node.setAttribute('aria-hidden', 'true');
  return node;
}

export function buildStamp(site, { justDied = false } = {}) {
  const status = statusInfo(site);
  const dead = site.alive === false;

  const slot = document.createElement('li');
  slot.className = 'slot';
  slot.dataset.id = site.id;

  const wrap = document.createElement('div');
  wrap.className = 'stamp-wrap';

  const main = document.createElement(dead ? 'button' : 'a');
  main.className = `stamp perf ${status.cls}${justDied ? ' just-died' : ''}`;
  if (dead) {
    main.type = 'button';
  } else {
    main.href = effectiveUrl(site);
    main.target = '_blank';
    main.rel = 'noopener noreferrer';
  }

  const plate = span('plate');
  plate.dataset.color = site.color || 'cream';

  const top = span('plate-top');
  top.append(span('plate-kind', site.source === 'auto' ? 'Lokal' : 'Manual'), span('plate-port', portLabel(site)));

  const art = span('plate-art');
  if (site.iconUrl) {
    const img = document.createElement('img');
    img.className = 'plate-img';
    img.alt = '';
    img.loading = 'lazy';
    img.src = site.iconUrl;
    img.addEventListener('error', () => img.replaceWith(buildMonogram(site)), { once: true });
    art.append(img);
  } else {
    art.append(buildMonogram(site));
  }

  const name = span('plate-name', site.name);
  const statusRow = span(`plate-status ${status.cls}`);
  statusRow.append(span('dot'), span('status-text', status.label));

  plate.append(top, art, name, statusRow);
  if (dead) {
    const cancel = span('cancel');
    cancel.innerHTML = POSTMARK_SVG;
    plate.append(cancel);
  }
  main.append(plate);

  const menuBtn = document.createElement('button');
  menuBtn.type = 'button';
  menuBtn.className = 'menu-trigger';
  menuBtn.dataset.id = site.id;
  menuBtn.setAttribute('aria-haspopup', 'menu');
  menuBtn.setAttribute('aria-expanded', 'false');
  menuBtn.setAttribute('aria-label', `Aksi untuk ${site.name}`);
  menuBtn.innerHTML = icon('dots', 18);

  wrap.append(main, menuBtn);
  slot.append(wrap);
  return slot;
}

export function buildAddTile() {
  const slot = document.createElement('li');
  slot.className = 'slot slot-add';
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'add-tile';
  const ring = span('plus-ring');
  ring.innerHTML = icon('plus', 20);
  button.append(ring, span('', 'Tambah situs'));
  slot.append(button);
  return slot;
}
