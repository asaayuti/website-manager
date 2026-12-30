async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(path, {
      ...options,
      headers: options.body ? { 'Content-Type': 'application/json' } : undefined,
    });
  } catch {
    throw new Error('Tidak bisa terhubung ke server Website Manager.');
  }
  let data = null;
  try {
    data = await response.json();
  } catch {
    // biarkan data tetap null; status HTTP yang menentukan di bawah
  }
  if (!response.ok) {
    throw new Error((data && data.error) || `Permintaan gagal (${response.status}).`);
  }
  return data;
}

export const getState = () => request('/api/state');
export const refresh = () => request('/api/refresh', { method: 'POST' });
export const createSite = (fields) => request('/api/sites', { method: 'POST', body: JSON.stringify(fields) });
export const updateSite = (id, fields) =>
  request(`/api/sites/${encodeURIComponent(id)}`, { method: 'PUT', body: JSON.stringify(fields) });
export const deleteSite = (id) => request(`/api/sites/${encodeURIComponent(id)}`, { method: 'DELETE' });
export const hideSite = (id) => request('/api/hidden', { method: 'POST', body: JSON.stringify({ id }) });
export const unhideSite = (id) => request(`/api/hidden/${encodeURIComponent(id)}`, { method: 'DELETE' });
