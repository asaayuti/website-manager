// Ikon SVG satu keluarga (stroke 1.8, ujung bulat) + cap pos prangko.

export const ICONS = {
  search: '<circle cx="11" cy="11" r="7"/><path d="M16.5 16.5 21 21"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  refresh:
    '<path d="M20 11a8 8 0 0 0-14.3-4.9L4 8"/><path d="M4 4v4h4"/><path d="M4 13a8 8 0 0 0 14.3 4.9L20 16"/><path d="M20 20v-4h-4"/>',
  dots: '<circle cx="5" cy="12" r="1.7" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.7" fill="currentColor" stroke="none"/><circle cx="19" cy="12" r="1.7" fill="currentColor" stroke="none"/>',
  close: '<path d="M6 6l12 12M18 6 6 18"/>',
  edit: '<path d="M4 20h4L19 9l-4-4L4 16v4z"/><path d="M13.5 6.5l4 4"/>',
  hide: '<path d="M3 3l18 18"/><path d="M10.6 5.2A10.6 10.6 0 0 1 12 5c5 0 9 4.5 10 7-.3.8-1 2-2.2 3.2"/><path d="M6.3 6.5C4.3 8 3 10.2 2 12c1 2.5 5 7 10 7 1.6 0 3-.4 4.3-1"/><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/>',
  trash:
    '<path d="M4 7h16"/><path d="M9 7V4h6v3"/><path d="M6 7l1 13h10l1-13"/><path d="M10 11v6M14 11v6"/>',
  copy: '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 0 1 2-2h9"/>',
  external: '<path d="M14 4h6v6"/><path d="M20 4l-9 9"/><path d="M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
  restore:
    '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
};

export function icon(name, size = 18, extraClass = '') {
  return (
    `<svg class="icon ${extraClass}" width="${size}" height="${size}" viewBox="0 0 24 24" ` +
    'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" ' +
    `stroke-linejoin="round" aria-hidden="true" focusable="false">${ICONS[name] || ''}</svg>`
  );
}

// Cap pos: lingkaran ganda + teks melengkung (arc didefinisikan di index.html) + garis gelombang.
export const POSTMARK_SVG = `
<svg viewBox="0 0 200 120" aria-hidden="true" focusable="false">
  <circle cx="56" cy="60" r="49" fill="none" stroke="currentColor" stroke-width="2.4"/>
  <circle cx="56" cy="60" r="42" fill="none" stroke="currentColor" stroke-width="1"/>
  <text class="cancel-arc"><textPath href="#pm-arc" startOffset="50%" text-anchor="middle">MARKAS · LOKAL</textPath></text>
  <text class="cancel-main" x="56" y="64" text-anchor="middle">DITUTUP</text>
  <text class="cancel-sub" x="56" y="78" text-anchor="middle">TIDAK AKTIF</text>
  <g fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round">
    <path d="M114 44q8-7 16 0t16 0t16 0t16 0"/>
    <path d="M114 60q8-7 16 0t16 0t16 0t16 0"/>
    <path d="M114 76q8-7 16 0t16 0t16 0t16 0"/>
  </g>
</svg>`;
