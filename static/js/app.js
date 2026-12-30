import * as api from './api.js';
import {
  initConfirmDialog,
  initHiddenDialog,
  initSiteDialog,
  openConfirmDialog,
  openHiddenDialog,
  openSiteDialog,
  updateHiddenDialog,
} from './dialogs.js';
import { icon } from './icons.js';
import { initMenu, isMenuOpen, openMenu } from './menu.js';
import { buildAddTile, buildTile, deadMessage } from './render.js';
import { showToast } from './toast.js';

const $ = (id) => document.getElementById(id);

const els = {
  groups: $('groups'),
  empty: $('empty'),
  emptyTitle: $('empty-title'),
  emptyText: $('empty-text'),
  emptyAction: $('empty-action'),
  summaryPill: $('summary-pill'),
  heroSub: $('hero-sub'),
  actionMeta: $('action-meta'),
  clock: $('clock'),
  date: $('date'),
  scanNote: $('scan-note'),
  search: $('search'),
  rescan: $('rescan'),
  rescanLabel: $('rescan-label'),
  openAdd: $('open-add'),
  openHidden: $('open-hidden'),
  hiddenCount: $('hidden-count'),
};
const filterButtons = [...document.querySelectorAll('.filter')];

let state = null;
let filter = 'all';
let query = '';
let reachable = true;
let emptyHandler = null;
let lastGridSignature = '';
let knownAlive = new Map();
let refreshing = false;

/* ---------- jam ---------- */

function updateClock() {
  const now = new Date();
  els.clock.textContent = new Intl.DateTimeFormat('id-ID', { hour: '2-digit', minute: '2-digit' }).format(now);
  els.date.textContent = new Intl.DateTimeFormat('id-ID', {
    weekday: 'long', day: 'numeric', month: 'long', year: 'numeric',
  }).format(now);
}

/* ---------- state ---------- */

function gridSignature(snapshot) {
  return JSON.stringify({
    sites: (snapshot.sites || []).map((s) => [
      s.id, s.name, s.url, s.alive, s.color, s.monogram, s.iconUrl, s.faviconUrl, s.source, s.local, s.port, s.service,
      (s.remoteUrls || []).map((r) => [r.provider, r.url]),
    ]),
    hidden: (snapshot.hidden || []).map((h) => h.id),
    stats: snapshot.stats,
  });
}

function applyState(next, { force = false } = {}) {
  const wasReachable = reachable;
  const nextSignature = gridSignature(next);
  const justDied = new Set();
  for (const site of next.sites || []) {
    if (knownAlive.get(site.id) === true && site.alive === false) justDied.add(site.id);
  }
  state = next;
  reachable = true;
  if (force || nextSignature !== lastGridSignature) {
    knownAlive = new Map((next.sites || []).map((site) => [site.id, site.alive]));
    lastGridSignature = nextSignature;
    renderFilters();
    renderGrid(justDied);
    els.hiddenCount.textContent = String((next.hidden || []).length);
  }
  renderMeta();
  if (!wasReachable) renderFilters();
}

function findSite(id) {
  return (state?.sites || []).find((site) => site.id === id) || null;
}

/* ---------- render ---------- */

function render() {
  if (!state) return;
  renderFilters();
  renderGrid(new Set());
  renderMeta();
  els.hiddenCount.textContent = String((state.hidden || []).length);
}

function renderMeta() {
  if (!state) return;
  const stats = state.stats || {};
  const total = stats.total ?? 0;
  const alive = stats.alive ?? 0;
  const dead = stats.dead ?? 0;
  const links = stats.links ?? 0;
  const parts = [`${total} situs`, `${alive} hidup`];
  if (dead) parts.push(`${dead} mati`);
  if (links) parts.push(`${links} tautan`);
  els.actionMeta.textContent = parts.join(' · ');
  els.heroSub.textContent = `Album situs pribadi — ${alive} situs hidup di mesin ini.`;
  if (query.trim() || filter !== 'all') {
    els.summaryPill.textContent = `${filteredSites().length} dari ${total} situs`;
  } else {
    els.summaryPill.textContent = parts.join(' · ');
  }
  if (!reachable) {
    els.scanNote.textContent = 'server tidak terjangkau';
  } else if (state.lastScan) {
    els.scanNote.textContent = `dipindai ${formatClock(state.lastScan)}`;
  } else {
    els.scanNote.textContent = 'belum dipindai';
  }
}

function formatClock(iso) {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '';
  return new Intl.DateTimeFormat('id-ID', { hour: '2-digit', minute: '2-digit' }).format(date);
}

function renderFilters() {
  if (!state) return;
  const stats = state.stats || {};
  const tailscale = (state.sites || []).filter((site) =>
    (site.remoteUrls || []).some((route) => route.provider === 'tailscale'),
  ).length;
  const counts = { all: stats.total, local: stats.local, manual: stats.manual, dead: stats.dead, tailscale };
  for (const button of filterButtons) {
    const key = button.dataset.filter;
    button.setAttribute('aria-pressed', String(filter === key));
    const countEl = button.querySelector('.count');
    if (countEl) countEl.textContent = String(counts[key] ?? 0);
  }
}

function filteredSites() {
  const q = query.trim().toLowerCase();
  return (state?.sites || []).filter((site) => {
    if (filter === 'local' && !site.local) return false;
    if (filter === 'tailscale' && !(site.remoteUrls || []).some((route) => route.provider === 'tailscale')) {
      return false;
    }
    if (filter === 'manual' && site.source !== 'manual') return false;
    if (filter === 'dead' && site.alive !== false) return false;
    if (!q) return true;
    const haystack = [
      site.name, site.url, site.host || '', site.service || '', site.hint || '', `:${site.port ?? ''}`,
      ...(site.remoteUrls || []).map((route) => route.url || ''),
    ].join(' ').toLowerCase();
    return haystack.includes(q);
  });
}

const SITE_GROUPS = [
  { key: 'live', title: 'Hidup', dot: 'is-live', empty: 'Tidak ada situs hidup.' },
  { key: 'dead', title: 'Mati', dot: 'is-dead', empty: 'Tidak ada situs mati.' },
  { key: 'link', title: 'Tautan luar', dot: 'is-link', empty: 'Tidak ada tautan luar.' },
];

function groupOf(site) {
  if (site.alive === false) return 'dead';
  if (site.alive === true) return 'live';
  return 'link';
}

function makeNode(tag, className, text) {
  const node = document.createElement(tag);
  node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function buildGroup(def, sites, { justDied, withAdd = false }) {
  const section = makeNode('section', `site-group group-${def.key}`);
  section.setAttribute('aria-label', `${def.title} — ${sites.length} situs`);
  const head = makeNode('header', 'group-head');
  const dot = makeNode('span', `group-dot ${def.dot}`);
  dot.setAttribute('aria-hidden', 'true');
  head.append(dot, makeNode('h2', 'group-title', def.title), makeNode('span', 'group-count', String(sites.length)));
  section.append(head);
  if (!sites.length) {
    section.append(makeNode('p', 'group-empty', def.empty));
    return section;
  }
  const grid = makeNode('div', 'bento group-grid');
  const fragment = document.createDocumentFragment();
  for (const site of sites) fragment.append(buildTile(site, { justDied: justDied.has(site.id) }));
  if (withAdd) fragment.append(buildAddTile());
  grid.append(fragment);
  section.append(grid);
  return section;
}

function renderGrid(justDied) {
  if (!state) return;
  const sites = filteredSites();
  const q = query.trim();

  if (!sites.length) {
    els.groups.replaceChildren();
    showEmpty(q);
    return;
  }
  els.empty.hidden = true;
  emptyHandler = null;

  const active = document.activeElement;
  const activeSlot = active && active.closest ? active.closest('.slot[data-id]') : null;
  let restore = null;
  if (activeSlot && els.groups.contains(active)) {
    const cls = active.classList.contains('menu-trigger') ? '.menu-trigger'
      : active.classList.contains('tile') ? '.tile' : null;
    if (cls) restore = { id: activeSlot.dataset.id, cls };
  }

  const buckets = { live: [], dead: [], link: [] };
  for (const site of sites) buckets[groupOf(site)].push(site);

  const viewAll = filter === 'all' && !q;
  const fragment = document.createDocumentFragment();
  for (const def of SITE_GROUPS) {
    const list = buckets[def.key];
    if (viewAll) {
      // Tampilan utama selalu menampilkan kelompok Hidup & Mati; tautan luar hanya bila ada.
      if (def.key === 'link' && !list.length) continue;
      fragment.append(buildGroup(def, list, { justDied, withAdd: def.key === 'live' && list.length > 0 }));
    } else if (list.length) {
      fragment.append(buildGroup(def, list, { justDied }));
    }
  }
  els.groups.replaceChildren(fragment);

  if (restore) {
    const slot = els.groups.querySelector(`.slot[data-id="${CSS.escape(restore.id)}"]`);
    const target = slot?.querySelector(restore.cls);
    if (target) target.focus({ preventScroll: true });
  }
}

function showEmpty(q) {
  els.empty.hidden = false;
  let title = 'Belum ada situs di sini';
  let text = '';
  let actionLabel = '';
  let handler = null;

  if (!state || !state.sites.length) {
    title = 'Album masih kosong';
    text = 'Belum ada situs yang terdeteksi atau ditambahkan. Tambahkan situs pertama untuk mulai mengisi album.';
    actionLabel = 'Tambah situs';
    handler = () => openSiteDialog(null);
  } else if (q) {
    title = 'Tidak ada yang cocok';
    text = `Tidak ada situs yang cocok dengan “${q}”. Coba kata lain atau hapus pencarian.`;
    actionLabel = 'Hapus pencarian';
    handler = () => {
      els.search.value = '';
      query = '';
      render();
      els.search.focus();
    };
  } else if (filter === 'local') {
    title = 'Tidak ada situs lokal';
    text = 'Semua situs di album ini berasal dari entri manual.';
    actionLabel = 'Tampilkan semua';
    handler = () => setFilter('all');
  } else if (filter === 'tailscale') {
    title = 'Belum ada situs Tailscale';
    text = 'Belum ada situs lokal yang punya rute Tailscale Serve aktif.';
    actionLabel = 'Tampilkan semua';
    handler = () => setFilter('all');
  } else if (filter === 'manual') {
    title = 'Belum ada situs manual';
    text = 'Tambahkan situs yang tidak terdeteksi otomatis lewat tombol Tambah situs.';
    actionLabel = 'Tambah situs';
    handler = () => openSiteDialog(null);
  } else {
    title = 'Semua situs hidup';
    text = 'Tidak ada situs yang sedang mati saat ini.';
    actionLabel = 'Tampilkan semua';
    handler = () => setFilter('all');
  }

  els.emptyTitle.textContent = title;
  els.emptyText.textContent = text;
  els.emptyAction.hidden = !actionLabel;
  els.emptyAction.textContent = actionLabel;
  emptyHandler = handler;
}

function setFilter(next) {
  filter = next;
  renderFilters();
  renderGrid(new Set());
  renderMeta();
}

/* ---------- aksi server ---------- */

function handleSaved(next, mode) {
  applyState(next, { force: true });
  showToast(mode === 'edit' ? 'Perubahan disimpan.' : 'Situs ditambahkan.');
}

async function handleDelete(site) {
  const next = await api.deleteSite(site.id);
  applyState(next);
  showToast('Situs dihapus.');
}

async function handleHide(site) {
  try {
    const next = await api.hideSite(site.id);
    applyState(next);
    showToast(`“${site.name}” disembunyikan dari album.`);
  } catch (error) {
    showToast(error.message || 'Gagal menyembunyikan situs.');
  }
}

async function handleRestore(id) {
  try {
    const next = await api.unhideSite(id);
    applyState(next);
    updateHiddenDialog(next.hidden);
    showToast('Situs ditampilkan lagi.');
  } catch (error) {
    showToast(error.message || 'Gagal menampilkan situs.');
    throw error;
  }
}

async function runRefresh() {
  if (refreshing) return;
  refreshing = true;
  els.rescan.disabled = true;
  els.rescan.classList.add('is-busy');
  els.rescanLabel.textContent = 'Memindai…';
  try {
    const next = await api.refresh();
    applyState(next);
    const stats = next.stats;
    const parts = [`${stats.alive} hidup`];
    if (stats.dead) parts.push(`${stats.dead} mati`);
    showToast(`Pindaian selesai — ${parts.join(', ')}.`);
  } catch (error) {
    showToast(error.message || 'Gagal memindai ulang.');
  } finally {
    refreshing = false;
    els.rescan.disabled = false;
    els.rescan.classList.remove('is-busy');
    els.rescanLabel.textContent = 'Pindai ulang';
  }
}

async function poll() {
  if (document.hidden || isMenuOpen() || document.querySelector('dialog[open]')) return;
  try {
    const next = await api.getState();
    applyState(next);
  } catch {
    if (reachable) {
      reachable = false;
      renderMeta();
    }
  }
}

async function loadInitial() {
  try {
    const next = await api.getState();
    applyState(next, { force: true });
  } catch {
    reachable = false;
    state = null;
    els.summaryPill.textContent = 'Server tidak terjangkau';
    els.heroSub.textContent = 'Album situs pribadi — server tidak menjawab.';
    els.actionMeta.textContent = '—';
    els.scanNote.textContent = 'server tidak terjangkau';
    els.groups.replaceChildren();
    els.empty.hidden = false;
    els.emptyTitle.textContent = 'Tidak bisa memuat album';
    els.emptyText.textContent = 'Server Website Manager tidak menjawab. Pastikan service berjalan, lalu coba lagi.';
    els.emptyAction.hidden = false;
    els.emptyAction.textContent = 'Coba lagi';
    emptyHandler = loadInitial;
  }
}

/* ---------- event ---------- */

function onGridClick(event) {
  const addTile = event.target.closest('.t-add');
  if (addTile) {
    openSiteDialog(null);
    return;
  }
  const trigger = event.target.closest('.menu-trigger');
  if (trigger) {
    const site = findSite(trigger.dataset.id);
    if (site) {
      openMenu(trigger, site, {
        onEdit: (item) => openSiteDialog(item),
        onDelete: (item) => openConfirmDialog(item),
        onHide: handleHide,
      });
    }
    return;
  }
  const deadTile = event.target.closest('.tile.is-dead');
  if (deadTile) {
    event.preventDefault();
    const slot = deadTile.closest('.slot');
    const site = slot ? findSite(slot.dataset.id) : null;
    if (site) showToast(deadMessage(site));
  }
}

function onGlobalKeydown(event) {
  if (event.key !== '/' || event.metaKey || event.ctrlKey || event.altKey) return;
  const target = event.target;
  if (target instanceof HTMLElement && target.closest('input, textarea, select, [contenteditable="true"]')) return;
  if (document.querySelector('dialog[open]')) return;
  event.preventDefault();
  els.search.focus();
  els.search.select();
}

function initStaticIcons() {
  document.querySelectorAll('.icon-btn[data-close-dialog]').forEach((button) => {
    button.innerHTML = icon('close', 18);
  });
}

function init() {
  initStaticIcons();
  updateClock();
  window.setInterval(updateClock, 15000);

  initMenu();
  initSiteDialog({
    onSaved: handleSaved,
    getUsedColors: () => (state?.sites || []).map((site) => site.color),
  });
  initHiddenDialog({ onToggle: handleRestore });
  initConfirmDialog({ onConfirm: handleDelete });

  els.search.addEventListener('input', () => {
    query = els.search.value;
    renderGrid(new Set());
    renderMeta();
  });
  els.search.addEventListener('keydown', (event) => {
    if (event.key !== 'Escape') return;
    if (els.search.value) {
      els.search.value = '';
      query = '';
      render();
    } else {
      els.search.blur();
    }
  });
  filterButtons.forEach((button) => {
    button.addEventListener('click', () => setFilter(button.dataset.filter));
  });
  els.rescan.addEventListener('click', runRefresh);
  els.openAdd.addEventListener('click', () => openSiteDialog(null));
  els.openHidden.addEventListener('click', () => openHiddenDialog(state?.hidden || []));
  els.groups.addEventListener('click', onGridClick);
  els.emptyAction.addEventListener('click', () => {
    if (emptyHandler) emptyHandler();
  });
  document.addEventListener('keydown', onGlobalKeydown);

  loadInitial();
  window.setInterval(poll, 6000);
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden) poll();
  });
}

init();
