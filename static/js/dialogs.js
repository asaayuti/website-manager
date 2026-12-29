import * as api from './api.js';
import { PALETTE } from './render.js';
import { showToast } from './toast.js';

const byId = (id) => document.getElementById(id);

/* ---------- Dialog tambah / sunting situs ---------- */

let siteDialog = null;
let siteForm = null;
let editingId = null;
let saving = false;
let onSavedCb = null;
let usedColors = () => [];

export function initSiteDialog({ onSaved, getUsedColors }) {
  onSavedCb = onSaved;
  usedColors = getUsedColors || usedColors;
  siteDialog = byId('site-dialog');
  siteForm = byId('site-form');

  byId('swatches').innerHTML = PALETTE.map(
    (color) =>
      `<label class="swatch-item" title="${color.label}">` +
      `<input type="radio" name="color" value="${color.key}" aria-label="Warna ${color.label}">` +
      `<span class="swatch" data-color="${color.key}"></span></label>`
  ).join('');

  siteForm.addEventListener('submit', handleSubmit);
  siteForm.addEventListener('input', () => showFormError(''));
  siteDialog.querySelectorAll('[data-close-dialog]').forEach((btn) => {
    btn.addEventListener('click', () => siteDialog.close());
  });
  siteDialog.addEventListener('click', (event) => {
    if (event.target === siteDialog) siteDialog.close();
  });
  byId('site-monogram').addEventListener('input', (event) => {
    event.target.value = event.target.value.toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 2);
  });
}

function suggestColor() {
  const counts = new Map(PALETTE.map((c) => [c.key, 0]));
  for (const color of usedColors()) {
    if (counts.has(color)) counts.set(color, counts.get(color) + 1);
  }
  return PALETTE.reduce((best, c) => (counts.get(c.key) < counts.get(best.key) ? c : best), PALETTE[0]).key;
}

export function openSiteDialog(site = null) {
  editingId = site ? site.id : null;
  byId('site-dialog-title').textContent = site ? 'Sunting situs' : 'Tambah situs';
  byId('site-submit').textContent = 'Simpan';
  byId('site-name').value = site ? site.name : '';
  byId('site-url').value = site ? site.url : '';
  byId('site-monogram').value = site ? site.monogram : '';
  byId('site-icon').value = site && site.iconUrl ? site.iconUrl : '';
  const color = site ? site.color : suggestColor();
  const radio = siteForm.querySelector(`input[name="color"][value="${CSS.escape(color || '')}"]`);
  if (radio) radio.checked = true;
  showFormError('');
  siteDialog.showModal();
  byId('site-name').focus();
  byId('site-name').select();
}

function showFormError(message) {
  const el = byId('form-error');
  el.textContent = message;
  el.hidden = !message;
}

function setSaving(value) {
  saving = value;
  byId('site-submit').disabled = value;
  byId('site-submit').textContent = value ? 'Menyimpan…' : 'Simpan';
}

async function handleSubmit(event) {
  event.preventDefault();
  if (saving) return;
  const name = byId('site-name').value.trim();
  const url = byId('site-url').value.trim();
  if (!name) {
    showFormError('Nama wajib diisi.');
    byId('site-name').focus();
    return;
  }
  if (!url) {
    showFormError('Alamat situs wajib diisi.');
    byId('site-url').focus();
    return;
  }
  const checked = siteForm.querySelector('input[name="color"]:checked');
  const payload = {
    name,
    url,
    monogram: byId('site-monogram').value.trim() || null,
    iconUrl: byId('site-icon').value.trim() || null,
    color: checked ? checked.value : undefined,
  };
  setSaving(true);
  try {
    const wasEditing = Boolean(editingId);
    const next = wasEditing ? await api.updateSite(editingId, payload) : await api.createSite(payload);
    siteDialog.close();
    onSavedCb?.(next, wasEditing ? 'edit' : 'add');
  } catch (error) {
    showFormError(error.message || 'Gagal menyimpan situs.');
  } finally {
    setSaving(false);
  }
}

/* ---------- Dialog situs tersembunyi ---------- */

let hiddenDialog = null;
let hiddenListEl = null;
let hiddenItems = [];
let onToggleCb = null;

export function initHiddenDialog({ onToggle }) {
  onToggleCb = onToggle;
  hiddenDialog = byId('hidden-dialog');
  hiddenListEl = byId('hidden-list');
  hiddenDialog.querySelectorAll('[data-close-dialog]').forEach((btn) => {
    btn.addEventListener('click', () => hiddenDialog.close());
  });
  hiddenDialog.addEventListener('click', (event) => {
    if (event.target === hiddenDialog) hiddenDialog.close();
  });
}

export function openHiddenDialog(hidden) {
  hiddenItems = hidden || [];
  renderHiddenList();
  hiddenDialog.showModal();
}

export function updateHiddenDialog(hidden) {
  hiddenItems = hidden || [];
  renderHiddenList();
}

function renderHiddenList() {
  hiddenListEl.replaceChildren();
  if (!hiddenItems.length) {
    const li = document.createElement('li');
    li.className = 'hidden-empty';
    li.textContent = 'Tidak ada situs yang disembunyikan.';
    hiddenListEl.append(li);
    return;
  }
  for (const item of hiddenItems) {
    const li = document.createElement('li');
    li.className = 'hidden-row';
    const info = document.createElement('div');
    const name = document.createElement('p');
    name.className = 'hidden-name';
    name.textContent = item.name;
    const url = document.createElement('p');
    url.className = 'hidden-url';
    url.textContent = item.url;
    info.append(name, url);
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'btn-restore';
    button.textContent = 'Tampilkan';
    button.addEventListener('click', async () => {
      button.disabled = true;
      try {
        await onToggleCb?.(item.id);
      } catch {
        // toast error sudah ditangani app
      } finally {
        button.disabled = false;
      }
    });
    li.append(info, button);
    hiddenListEl.append(li);
  }
}

/* ---------- Dialog konfirmasi hapus ---------- */

let confirmDialog = null;
let pendingSite = null;
let onConfirmCb = null;
let deleting = false;

export function initConfirmDialog({ onConfirm }) {
  onConfirmCb = onConfirm;
  confirmDialog = byId('confirm-dialog');
  confirmDialog.querySelectorAll('[data-close-dialog]').forEach((btn) => {
    btn.addEventListener('click', () => confirmDialog.close());
  });
  confirmDialog.addEventListener('click', (event) => {
    if (event.target === confirmDialog) confirmDialog.close();
  });
  byId('confirm-delete').addEventListener('click', async () => {
    if (deleting || !pendingSite) return;
    deleting = true;
    byId('confirm-delete').disabled = true;
    try {
      await onConfirmCb?.(pendingSite);
      confirmDialog.close();
    } catch (error) {
      showToast(error.message || 'Gagal menghapus situs.');
    } finally {
      deleting = false;
      byId('confirm-delete').disabled = false;
    }
  });
}

export function openConfirmDialog(site) {
  pendingSite = site;
  byId('confirm-text').textContent = `“${site.name}” akan dihapus dari album. Tindakan ini tidak bisa dibatalkan.`;
  confirmDialog.showModal();
}
