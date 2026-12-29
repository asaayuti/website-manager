// Interaksi mockup Bento: jam, cari, aksi, dialog tambah situs, pratinjau status mati.

const $ = (id) => document.getElementById(id);
const PALETTE = ['mustard', 'coral', 'sage', 'sky', 'rose', 'lilac', 'cream', 'indigo'];
const ARROW_SVG =
  '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" ' +
  'stroke-linecap="round" stroke-linejoin="round"><path d="M7 17 17 7"/><path d="M8 7h9v9"/></svg>';

const clockEl = $('clock');
const dateEl = $('date');
const search = $('search');
const summaryPill = $('summary-pill');
const heroSub = $('hero-sub');
const actionMeta = $('action-meta');
const toastEl = $('toast');

function formatClock(date = new Date()) {
  return new Intl.DateTimeFormat('id-ID', { hour: '2-digit', minute: '2-digit' }).format(date);
}

function formatDate(date = new Date()) {
  return new Intl.DateTimeFormat('id-ID', {
    weekday: 'long', day: 'numeric', month: 'long', year: 'numeric',
  }).format(date);
}

function tick() {
  clockEl.textContent = formatClock();
  dateEl.textContent = formatDate();
}
tick();
window.setInterval(tick, 15000);

const initialScan = formatClock();
$('scan-time').textContent = initialScan;

let toastTimer = 0;
function showToast(message) {
  toastEl.textContent = message;
  toastEl.classList.add('is-visible');
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => toastEl.classList.remove('is-visible'), 3200);
}

function siteTiles() {
  return [...document.querySelectorAll('.tile[data-site]')];
}

function totals() {
  const tiles = siteTiles();
  const dead = tiles.filter((tile) => tile.classList.contains('is-dead')).length;
  return { total: tiles.length, alive: tiles.length - dead, dead };
}

function updateCounts() {
  const { total, alive, dead } = totals();
  const query = search.value.trim();
  const shown = siteTiles().filter((tile) => !tile.hidden).length;
  summaryPill.textContent = query
    ? `${shown} dari ${total} situs`
    : `${total} situs · ${alive} hidup${dead ? ` · ${dead} mati` : ''}`;
  heroSub.textContent = `Album situs pribadi — ${alive} situs hidup di mesin ini.`;
  actionMeta.textContent = `${total} situs · ${alive} hidup${dead ? ` · ${dead} mati` : ''}`;
}

function applyFilter() {
  const query = search.value.trim().toLowerCase();
  let shown = 0;
  for (const tile of siteTiles()) {
    const match = !query || (tile.dataset.search || '').includes(query);
    tile.hidden = !match;
    if (match) shown += 1;
  }
  const empty = $('empty-state');
  empty.hidden = !(query && shown === 0);
  if (query && shown === 0) {
    $('empty-text').textContent = `Tidak ada situs yang cocok dengan “${search.value.trim()}”. Coba kata lain atau hapus pencarian.`;
  }
  updateCounts();
}

search.addEventListener('input', applyFilter);
$('clear-search').addEventListener('click', () => {
  search.value = '';
  applyFilter();
  search.focus();
});

search.addEventListener('keydown', (event) => {
  if (event.key !== 'Escape') return;
  if (search.value) {
    search.value = '';
    applyFilter();
  } else {
    search.blur();
  }
});

document.addEventListener('keydown', (event) => {
  if (event.key !== '/' || event.metaKey || event.ctrlKey || event.altKey) return;
  const target = event.target;
  if (target instanceof HTMLElement && target.closest('input, textarea, select, [contenteditable="true"]')) return;
  if (document.querySelector('dialog[open]')) return;
  event.preventDefault();
  search.focus();
  search.select();
});

// Klik prangko... maksudnya ubin yang berstatus mati: jangan buka link, beri penjelasan.
document.querySelector('.bento').addEventListener('click', (event) => {
  const tile = event.target.closest('.tile[data-site]');
  if (!tile || !tile.classList.contains('is-dead')) return;
  event.preventDefault();
  const name = tile.querySelector('.tile-name')?.textContent || 'Situs';
  showToast(`${name} sedang mati — port tidak menjawab. Coba lagi atau pindai ulang.`);
});

// Pindai ulang (simulasi mockup).
$('rescan').addEventListener('click', () => {
  const button = $('rescan');
  if (button.disabled) return;
  button.disabled = true;
  button.classList.add('is-busy');
  window.setTimeout(() => {
    button.disabled = false;
    button.classList.remove('is-busy');
    $('scan-time').textContent = formatClock();
    const { alive, dead } = totals();
    showToast(`Pindaian selesai — ${alive} hidup${dead ? `, ${dead} mati` : ''}.`);
  }, 900);
});

// Pratinjau status mati pada ubin OWASP Juice Shop.
const deadToggle = $('dead-toggle');
deadToggle.addEventListener('click', () => {
  const tile = document.querySelector('.tile[data-id="owasp"]');
  if (!tile) return;
  const dead = tile.classList.toggle('is-dead');
  deadToggle.classList.toggle('is-on', dead);
  deadToggle.setAttribute('aria-pressed', String(dead));
  const status = tile.querySelector('.status');
  status.classList.toggle('is-dead', dead);
  status.querySelector('.status-label').textContent = dead ? 'Mati' : 'Hidup';
  applyFilter();
  showToast(
    dead
      ? 'Pratinjau: OWASP Juice Shop ditandai mati (data asli tetap hidup).'
      : 'Status OWASP Juice Shop dikembalikan ke Hidup.'
  );
});

$('hidden-link').addEventListener('click', () => {
  showToast('1 situs disembunyikan: Token Harbor (bukan milikmu).');
});

// Dialog tambah situs.
const dialog = $('add-dialog');
const form = $('add-form');
const errorEl = $('form-error');

function openAddDialog() {
  form.reset();
  errorEl.hidden = true;
  const nextColor = PALETTE[siteTiles().length % PALETTE.length];
  const radio = form.querySelector(`#swatches input[value="${nextColor}"]`);
  if (radio) radio.checked = true;
  dialog.showModal();
  $('site-name').focus();
}

$('open-add').addEventListener('click', openAddDialog);
$('tile-add').addEventListener('click', openAddDialog);
$('close-add').addEventListener('click', () => dialog.close());
$('cancel-add').addEventListener('click', () => dialog.close());
dialog.addEventListener('click', (event) => {
  if (event.target === dialog) dialog.close();
});

function escapeHtml(value) {
  return value.replace(/[&<>"']/g, (ch) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]
  ));
}

function normalizeUrl(raw) {
  let text = raw.trim();
  if (!text) return null;
  if (!/^https?:\/\//i.test(text)) text = `http://${text}`;
  try {
    const url = new URL(text);
    return url.hostname ? url.href : null;
  } catch {
    return null;
  }
}

function monogram(name) {
  const words = name.trim().split(/\s+/).filter(Boolean);
  if (!words.length) return '?';
  if (words.length === 1) return words[0][0].toUpperCase();
  return (words[0][0] + words[1][0]).toUpperCase();
}

form.addEventListener('submit', (event) => {
  event.preventDefault();
  const name = $('site-name').value.trim();
  const url = normalizeUrl($('site-url').value);
  if (!name) {
    errorEl.textContent = 'Nama wajib diisi.';
    errorEl.hidden = false;
    $('site-name').focus();
    return;
  }
  if (!url) {
    errorEl.textContent = 'Alamat situs tidak valid. Contoh: http://127.0.0.1:5000';
    errorEl.hidden = false;
    $('site-url').focus();
    return;
  }
  const color = form.querySelector('#swatches input:checked')?.value || 'mustard';
  let portLabel = 'Tautan';
  try {
    const parsed = new URL(url);
    portLabel = parsed.port ? `:${parsed.port}` : parsed.hostname;
  } catch {
    // biarkan label default
  }
  const tile = document.createElement('a');
  tile.className = 'tile t-new';
  tile.dataset.site = '';
  tile.dataset.id = `manual-${Date.now()}`;
  tile.dataset.search = `${name.toLowerCase()} ${url.toLowerCase()} manual ${portLabel.toLowerCase()}`;
  tile.href = url;
  tile.target = '_blank';
  tile.rel = 'noopener noreferrer';
  tile.innerHTML = `
    <div class="tile-head">
      <span class="tile-kind">Manual · ${escapeHtml(portLabel)}</span>
      <span class="status is-link"><span class="dot"></span><span class="status-label">Tautan</span></span>
    </div>
    <div class="tile-body">
      <span class="chip c-${color}" aria-hidden="true">${escapeHtml(monogram(name))}</span>
      <h2 class="tile-name">${escapeHtml(name)}</h2>
    </div>
    <div class="tile-foot"><span class="arrow" aria-hidden="true">${ARROW_SVG}</span></div>`;
  $('tile-add').before(tile);
  dialog.close();
  applyFilter();
  showToast(`“${name}” ditambahkan (mockup).`);
});
