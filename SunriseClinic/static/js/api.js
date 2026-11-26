/* api.js - connects the front end to the Flask server.
   app.js holds the screens; this file loads data and saves every change through the server. */

// Small wrapper around fetch: sends/receives JSON and raises server errors.
async function api(url, method = 'GET', body) {
  const r = await fetch(url, {method, headers: {'Content-Type': 'application/json'}, body: body ? JSON.stringify(body) : undefined});
  const j = await r.json().catch(() => ({}));
  if (!r.ok) { const e = new Error(j.error || 'Something went wrong'); e.status = r.status; throw e; }
  return j;
}
// Reload all data the signed-in role may see (or just the staff names for the sign-in page).
async function load() {
  db = me ? await api('/api/state') : {staff: await api('/api/staff-list'), patients: [], appts: [], visits: []};
}
async function refresh() {
  try { await load(); } catch (e) { if (e.status === 401) me = null; else toast(e.message); }
  render();
}
// Run a server action; on failure show the message and return null.
async function run(fn) { try { return await fn(); } catch (e) { toast(e.message); if (e.status === 401) { me = null; render(); } return null; } }

async function login(e) {
  e.preventDefault();
  try { me = await api('/api/login', 'POST', {id: $('#u').value, pin: $('#p').value}); view = 'schedule'; resetIdle(); await refresh(); }
  catch { $('#err').textContent = 'Incorrect PIN. Please try again.'; $('#p').select(); }
  return false;
}
async function logout() { await api('/api/logout', 'POST'); me = null; await refresh(); }
async function setStatus(id, s) { if (await run(() => api('/api/appts/' + id + '/status', 'POST', {status: s}))) { await refresh(); toast('Updated'); } }

async function savePatient(e, id) {
  e.preventDefault();
  const d = {name: val('f1'), dob: $('#f2').value, gender: $('#f3').value, phone: val('f4'), address: val('f5'), emergency: val('f6'), notes: val('f7')};
  const dup = db.patients.find(x => x.id !== id && x.name.toLowerCase() === d.name.toLowerCase() && x.dob === d.dob);
  if (dup && !confirm('A patient with this name and birth date already exists (' + dup.id + '). Register anyway?')) return false;
  const r = await run(() => api(id ? '/api/patients/' + id : '/api/patients', id ? 'PUT' : 'POST', d));
  if (r) { closeM(); await refresh(); toast('Patient saved (' + r.id + ')'); }
  return false;
}
async function saveAppt(e, aid) {
  e.preventDefault();
  if (!pick) { toast('Please choose a time'); return false; }
  const d = {pid: $('#b1').value, did: $('#b2').value, date: $('#b3').value, time: pick, reason: val('b4')};
  const r = await run(() => api(aid ? '/api/appts/' + aid : '/api/appts', aid ? 'PUT' : 'POST', d));
  if (r) { selDate = d.date; closeM(); await refresh(); toast('Appointment saved'); }
  else { await load(); slotsUI(aid); }   // e.g. someone else took the slot: refresh the free times
  return false;
}
async function saveVisit(e, pid, aid) {
  e.preventDefault();
  const r = await run(() => api('/api/visits', 'POST', {pid, aid, diagnosis: val('v1'), treatment: val('v2'), notes: val('v3')}));
  if (r) { closeM(); await refresh(); toast('Visit recorded'); }
  return false;
}
async function saveStaff(e, id) {
  e.preventDefault();
  const role = $('#t2').value, d = {name: val('t1'), role, pin: val('t3')};
  if (role === 'doctor') { d.days = [...document.querySelectorAll('.days input:checked')].map(x => +x.value); d.start = $('#t4').value; d.end = $('#t5').value; }
  const r = await run(() => api(id ? '/api/staff/' + id : '/api/staff', id ? 'PUT' : 'POST', d));
  if (r) { closeM(); await refresh(); toast('Staff saved'); }
  return false;
}
function backup() { location.href = '/api/backup'; }
async function restore(f) {
  if (!f) return;
  let data; try { data = JSON.parse(await f.text()); } catch { toast('That file is not a valid backup'); return; }
  if (await run(() => api('/api/restore', 'POST', data))) { me = null; await refresh(); toast('Backup restored. Please sign in again.'); }
}

refresh();   // start the app: shows the sign-in page