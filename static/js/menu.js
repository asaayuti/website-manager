import { icon } from './icons.js';
import { effectiveUrl, routeLabel } from './render.js';
import { showToast } from './toast.js';

let menuEl = null;
let activeTrigger = null;

export function initMenu() {
  menuEl = document.getElementById('menu');
  if (!menuEl) return;
  document.addEventListener('pointerdown', (event) => {
    if (menuEl.hidden) return;
    if (menuEl.contains(event.target)) return;
    if (activeTrigger && activeTrigger.contains(event.target)) return;
    closeMenu();
  });
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && !menuEl.hidden) {
      event.preventDefault();
      closeMenu(true);
    }
  });
  menuEl.addEventListener('keydown', onMenuKeydown);
  window.addEventListener('resize', () => {
    if (!menuEl.hidden) closeMenu();
  });
  window.addEventListener('scroll', () => {
    if (!menuEl.hidden) closeMenu();
  }, true);
}

export function isMenuOpen() {
  return Boolean(menuEl && !menuEl.hidden);
}

export function closeMenu(refocus = false) {
  if (!menuEl || menuEl.hidden) return;
  menuEl.hidden = true;
  menuEl.replaceChildren();
  if (activeTrigger) {
    activeTrigger.setAttribute('aria-expanded', 'false');
    if (refocus) activeTrigger.focus();
  }
  activeTrigger = null;
}

export function openMenu(trigger, site, callbacks) {
  if (!menuEl) initMenu();
  if (activeTrigger === trigger && !menuEl.hidden) {
    closeMenu(true);
    return;
  }
  closeMenu();
  activeTrigger = trigger;
  trigger.setAttribute('aria-expanded', 'true');

  const targetUrl = effectiveUrl(site);
  const items = [
    {
      label: site.alive === false ? 'Coba buka' : 'Buka situs',
      icon: 'external',
      run: () => window.open(targetUrl, '_blank', 'noopener'),
    },
    { label: 'Salin alamat', icon: 'copy', run: () => copyAddress(targetUrl) },
  ];
  const remoteRoutes = (Array.isArray(site.remoteUrls) ? site.remoteUrls : []).filter(
    (route) => route.url && routeLabel(route.provider),
  );
  if (remoteRoutes.length) items.push({ separator: true });
  for (const route of remoteRoutes) {
    const label = routeLabel(route.provider);
    items.push({
      label: `Buka lewat ${label}`,
      icon: 'external',
      run: () => window.open(route.url, '_blank', 'noopener'),
    });
    items.push({
      label: `Salin alamat ${label}`,
      icon: 'copy',
      run: () => copyAddress(route.url),
    });
  }
  items.push({ separator: true });
  if (site.source === 'manual') {
    items.push({ label: 'Sunting', icon: 'edit', run: () => callbacks.onEdit?.(site) });
    items.push({ label: 'Hapus', icon: 'trash', danger: true, run: () => callbacks.onDelete?.(site) });
  } else {
    items.push({ label: 'Sembunyikan dari album', icon: 'hide', run: () => callbacks.onHide?.(site) });
  }

  menuEl.replaceChildren();
  for (const item of items) {
    if (item.separator) {
      const sep = document.createElement('div');
      sep.className = 'menu-sep';
      sep.setAttribute('role', 'separator');
      menuEl.append(sep);
      continue;
    }
    const button = document.createElement('button');
    button.type = 'button';
    button.className = `menu-item${item.danger ? ' is-danger' : ''}`;
    button.setAttribute('role', 'menuitem');
    button.tabIndex = -1;
    const iconWrap = document.createElement('span');
    iconWrap.className = 'menu-icon';
    iconWrap.innerHTML = icon(item.icon, 16);
    const label = document.createElement('span');
    label.textContent = item.label;
    button.append(iconWrap, label);
    button.addEventListener('click', () => {
      const run = item.run;
      closeMenu();
      run();
    });
    menuEl.append(button);
  }

  menuEl.hidden = false;
  positionMenu(trigger);
  focusItem([...menuEl.querySelectorAll('.menu-item')], 0);
}

function onMenuKeydown(event) {
  const items = [...menuEl.querySelectorAll('.menu-item')];
  if (!items.length) return;
  const current = items.indexOf(document.activeElement);
  if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
    event.preventDefault();
    const dir = event.key === 'ArrowDown' ? 1 : -1;
    focusItem(items, (Math.max(current, 0) + dir + items.length) % items.length);
  } else if (event.key === 'Home') {
    event.preventDefault();
    focusItem(items, 0);
  } else if (event.key === 'End') {
    event.preventDefault();
    focusItem(items, items.length - 1);
  } else if (event.key === 'Tab') {
    closeMenu();
  }
}

function focusItem(items, index) {
  items.forEach((el, i) => { el.tabIndex = i === index ? 0 : -1; });
  items[index]?.focus();
}

function positionMenu(trigger) {
  const rect = trigger.getBoundingClientRect();
  const menuRect = menuEl.getBoundingClientRect();
  const margin = 8;
  let left = rect.right - menuRect.width + 4;
  left = Math.max(margin, Math.min(left, window.innerWidth - menuRect.width - margin));
  let top = rect.bottom + 6;
  if (top + menuRect.height > window.innerHeight - margin) {
    top = Math.max(margin, rect.top - menuRect.height - 6);
  }
  menuEl.style.left = `${Math.round(left)}px`;
  menuEl.style.top = `${Math.round(top)}px`;
}

async function copyAddress(url) {
  try {
    // Jangan tunggu selamanya bila izin clipboard tidak kunjung dijawab.
    await Promise.race([
      navigator.clipboard.writeText(url),
      new Promise((_, reject) => setTimeout(() => reject(new Error('timeout')), 800)),
    ]);
    showToast('Alamat disalin.');
    return;
  } catch {
    // lanjut ke cara cadangan di bawah
  }
  const ta = document.createElement('textarea');
  ta.value = url;
  ta.style.position = 'fixed';
  ta.style.opacity = '0';
  document.body.append(ta);
  ta.select();
  let ok = false;
  try { ok = document.execCommand('copy'); } catch { ok = false; }
  ta.remove();
  showToast(ok ? 'Alamat disalin.' : 'Gagal menyalin alamat.');
}
