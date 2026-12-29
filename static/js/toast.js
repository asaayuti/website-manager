let toastEl = null;
let hideTimer = null;

export function showToast(message, duration = 3200) {
  if (!toastEl) toastEl = document.getElementById('toast');
  if (!toastEl) return;
  toastEl.textContent = message;
  toastEl.classList.add('is-visible');
  window.clearTimeout(hideTimer);
  hideTimer = window.setTimeout(() => toastEl.classList.remove('is-visible'), duration);
}
