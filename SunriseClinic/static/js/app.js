/* app.js - screens and interface logic (state, views, forms).
   Data is loaded and saved through the functions in api.js. */
/* ===== Helpers ===== */
const $=s=>document.querySelector(s);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const iso=d=>{const x=new Date(d);return x.getFullYear()+'-'+String(x.getMonth()+1).padStart(2,'0')+'-'+String(x.getDate()).padStart(2,'0')};
const today=()=>iso(new Date());
const age=d=>d?Math.floor((Date.now()-new Date(d))/31557600000):'';
const fdate=d=>new Date(d+'T00:00').toLocaleDateString(undefined,{weekday:'short',day:'numeric',month:'short',year:'numeric'});
const DAYN=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
const toast=m=>{const t=document.createElement('div');t.className='toast';t.textContent=m;document.body.append(t);setTimeout(()=>t.remove(),2200)};

/* ===== Data (kept in SQLite on the server; see app.py) ===== */
let db={staff:[],patients:[],appts:[],visits:[]}; // filled from the server (see api.js)
const staff=id=>db.staff.find(s=>s.id===id);
const pat=id=>db.patients.find(p=>p.id===id);
const doctors=()=>db.staff.filter(s=>s.role==='doctor');

/* ===== State & permissions ===== */
let me=null,view='schedule',selDate=today(),q='',idle;
const NAV={reception:['schedule','patients'],doctor:['schedule','patients'],admin:['schedule','patients','staff']};
const LABEL={schedule:'Schedule',patients:'Patients',staff:'Staff & backup'};
const canClinical=()=>me.role!=='reception'; // receptionists never see clinical notes (basic privacy)
function resetIdle(){clearTimeout(idle);if(me)idle=setTimeout(()=>{me=null;closeM();render();toast('Signed out after 10 minutes of inactivity')},6e5)}
['click','keydown'].forEach(e=>addEventListener(e,resetIdle));

/* ===== Slots: only free, in-hours, future times are offered => no double-booking ===== */
function freeSlots(did,date,ignoreId){
  const d=staff(did);if(!d||!date)return[];
  if(!d.days.includes(new Date(date+'T00:00').getDay()))return[];
  const out=[],taken=db.appts.filter(a=>a.did===did&&a.date===date&&a.status!=='cancelled'&&a.id!==ignoreId).map(a=>a.time);
  const toM=t=>+t.slice(0,2)*60+ +t.slice(3);const now=new Date();const nowM=now.getHours()*60+now.getMinutes();
  for(let m=toM(d.start);m+20<=toM(d.end);m+=20){
    const t=String(Math.floor(m/60)).padStart(2,'0')+':'+String(m%60).padStart(2,'0');
    if(!taken.includes(t)&&!(date===today()&&m<nowM))out.push(t);
  }
  return out;
}

/* ===== Views ===== */
function render(){
  const app=$('#app');
  if(!me){
    app.innerHTML=`<div class="login"><div class="hero"><div class="sunball"></div><h1>Good morning, Sunrise Clinic</h1><p>Appointments and patient records, all in one calm place.</p></div>
    <div class="lbox"><form onsubmit="return login(event)"><h2>Sign in</h2>
    <label for="u">Your name</label><select id="u">${db.staff.map(s=>`<option value="${s.id}">${esc(s.name)}</option>`).join('')}</select>
    <label for="p">PIN</label><input id="p" type="password" inputmode="numeric" autocomplete="off" required>
    <p id="err" class="sub" style="color:var(--coral);min-height:1.4em"></p><button class="btn" style="width:100%">Sign in</button>
    <div class="hint">Demo PINs: Front Desk 1111 · Doctors/Nurses 2222 · Admin 3333.<br>Change them under Staff.</div></form></div></div>`;
    return;
  }
  app.innerHTML=`<div class="shell"><aside><div class="brand"><i></i>Sunrise Clinic</div>
  ${NAV[me.role].map(v=>`<button class="nav ${v===view?'on':''}" onclick="go('${v}')">${LABEL[v]}</button>`).join('')}
  <div class="who"><b>${esc(me.name)}</b>${me.role==='reception'?'Receptionist':me.role==='doctor'?'Clinical staff':'Administrator'}<br><button class="btn ghost sm" style="margin-top:.5rem" onclick="logout()">Sign out</button></div></aside>
  <main>${view==='schedule'?vSchedule():view==='patients'?vPatients():vStaff()}</main></div>`;
  if(view==='patients')plist();
}
function go(v){view=v;render()}

function vSchedule(){
  const list=db.appts.filter(a=>a.date===selDate&&(me.role!=='doctor'||a.did===me.id)).sort((a,b)=>a.time.localeCompare(b.time));
  const n=s=>list.filter(a=>a.status===s).length;
  return`<div class="top"><div><h1>${selDate===today()?'Today':'Schedule'}</h1><span class="sub">${fdate(selDate)}</span></div>
  <div class="noprint" style="display:flex;gap:.5rem;flex-wrap:wrap"><input type="date" style="width:auto" value="${selDate}" onchange="selDate=this.value||today();render()">
  <button class="btn ghost" onclick="window.print()">Print report</button>${me.role!=='doctor'?'<button class="btn sun" onclick="bookForm()">+ Book appointment</button>':''}</div></div>
  <div class="stats"><div class="card stat t"><b>${list.length-n('cancelled')}</b><span>Appointments</span></div><div class="card stat sun"><b>${n('arrived')}</b><span>Waiting now</span></div>
  <div class="card stat g"><b>${n('done')}</b><span>Seen</span></div><div class="card stat c"><b>${n('cancelled')}</b><span>Cancelled</span></div></div>
  <div class="card">${list.length?list.map(a=>{const p=pat(a.pid);return`<div class="row"><div class="time">${a.time}</div>
  <div><button class="name" onclick="openPatient('${a.pid}')">${esc(p?.name)}</button> <span class="sub">${a.pid}</span><div class="sub">${esc(staff(a.did)?.name)} · ${esc(a.reason||'Consultation')}</div></div>
  <div class="acts"><span class="badge b-${a.status}">${{booked:'Booked',arrived:'Waiting',done:'Seen',cancelled:'Cancelled'}[a.status]}</span>
  ${a.status==='booked'?`<button class="btn sm" onclick="setStatus('${a.id}','arrived')">Check in</button>`:''}
  ${a.status==='arrived'&&canClinical()?`<button class="btn sm" onclick="visitForm('${a.pid}','${a.id}')">Start visit</button>`:''}
  ${a.status==='arrived'&&!canClinical()?`<button class="btn sm ghost" onclick="setStatus('${a.id}','done')">Mark seen</button>`:''}
  ${['booked','arrived'].includes(a.status)&&me.role!=='doctor'?`<button class="btn sm ghost" onclick="bookForm('${a.pid}','${a.id}')">Reschedule</button><button class="btn sm red" onclick="setStatus('${a.id}','cancelled')">Cancel</button>`:''}</div></div>`}).join(''):
  `<div class="empty">No appointments on this day.${me.role!=='doctor'?' Use “Book appointment” to add one.':''}</div>`}</div>`;
}

function vPatients(){return`<div class="top"><h1>Patients</h1>${me.role!=='doctor'?'<button class="btn sun" onclick="patientForm()">+ Register patient</button>':''}</div>
  <input placeholder="Search by name, ID or phone…" value="${esc(q)}" oninput="q=this.value;plist()" aria-label="Search patients" style="margin-bottom:1rem"><div class="card" id="plist"></div>`}
function plist(){const k=q.toLowerCase().trim();
  const r=db.patients.filter(p=>!k||[p.name,p.id,p.phone].some(x=>x.toLowerCase().includes(k)));
  $('#plist').innerHTML=r.length?r.map(p=>`<div class="row" style="grid-template-columns:90px 1fr auto"><div class="time">${p.id}</div>
  <div><button class="name" onclick="openPatient('${p.id}')">${esc(p.name)}</button><div class="sub">${age(p.dob)} yrs · ${esc(p.gender)} · ${esc(p.phone)}</div></div>
  <button class="btn sm ghost" onclick="openPatient('${p.id}')">Open</button></div>`).join(''):`<div class="empty">No patient found. Check the spelling or register a new patient.</div>`}

function vStaff(){return`<div class="top"><h1>Staff & backup</h1><button class="btn sun" onclick="staffForm()">+ Add staff</button></div>
  <div class="card">${db.staff.map(s=>`<div class="row" style="grid-template-columns:1fr auto"><div><b>${esc(s.name)}</b> <span class="badge b-booked">${s.role}</span>
  <div class="sub">${s.role==='doctor'?s.days.map(d=>DAYN[d]).join(', ')+' · '+s.start+'–'+s.end:'—'}</div></div><button class="btn sm ghost" onclick="staffForm('${s.id}')">Edit</button></div>`).join('')}</div>
  <div class="card" style="margin-top:1rem"><h3>Backup</h3><p class="sub">Data stays on this computer. Save a backup file regularly and keep it somewhere safe.</p>
  <button class="btn" onclick="backup()">Download backup</button> <label class="btn ghost" style="display:inline-block;margin:0">Restore backup<input type="file" accept=".json" hidden onchange="restore(this.files[0])"></label></div>`}

/* ===== Modals ===== */
function closeM(){const d=$('#dlg');if(d.open)d.close()}
function modal(h){$('#dlg').innerHTML=h;$('#dlg').showModal()}
const foot=(label='Save')=>`<div style="display:flex;gap:.5rem;justify-content:flex-end;margin-top:1.2rem"><button type="button" class="btn ghost" onclick="closeM()">Cancel</button><button class="btn">${label}</button></div>`;
const val=id=>$('#'+id).value.trim();

function openPatient(id){
  const p=pat(id),vs=db.visits.filter(v=>v.pid===id).sort((a,b)=>b.date.localeCompare(a.date));
  const up=db.appts.filter(a=>a.pid===id&&a.date>=today()&&['booked','arrived'].includes(a.status)).sort((a,b)=>(a.date+a.time).localeCompare(b.date+b.time));
  modal(`<div class="top" style="margin:0"><div><h2>${esc(p.name)}</h2><span class="sub">${p.id} · ${age(p.dob)} yrs · ${esc(p.gender)}</span></div><button class="btn ghost sm" onclick="closeM()">Close</button></div>
  <p class="sub">Phone: ${esc(p.phone)}<br>Address: ${esc(p.address)||'—'}<br>Emergency contact: ${esc(p.emergency)||'—'}</p>
  ${p.notes?`<p class="badge b-arrived" style="border-radius:8px">⚠ ${esc(p.notes)}</p>`:''}
  <div style="display:flex;gap:.5rem;flex-wrap:wrap;margin:.6rem 0">
  ${me.role!=='doctor'?`<button class="btn sm" onclick="patientForm('${id}')">Edit details</button><button class="btn sm sun" onclick="bookForm('${id}')">Book appointment</button>`:''}
  ${canClinical()?`<button class="btn sm" onclick="visitForm('${id}')">Record visit</button>`:''}</div>
  <h3>Upcoming appointments</h3>${up.length?up.map(a=>`<div class="sub">${fdate(a.date)} at ${a.time} with ${esc(staff(a.did)?.name)}</div>`).join(''):'<div class="sub">None booked.</div>'}
  <h3 style="margin-top:1rem">Visit history</h3>${vs.length?vs.map(v=>`<div class="hist"><b>${fdate(v.date)}</b> · ${esc(staff(v.did)?.name)}
  ${canClinical()?`<div><b>Diagnosis:</b> ${esc(v.diagnosis)}</div><div><b>Treatment:</b> ${esc(v.treatment)}</div><div class="sub">${esc(v.notes)}</div>`:'<div class="sub">Clinical notes are visible to doctors and nurses only.</div>'}</div>`).join(''):'<div class="sub">No visits recorded yet.</div>'}`);
}
function patientForm(id){const p=id?pat(id):{};
  modal(`<form onsubmit="return savePatient(event,'${id||''}')"><h2>${id?'Edit patient':'Register patient'}</h2>
  <label for="f1">Full name</label><input id="f1" required value="${esc(p.name)}">
  <div class="grid2"><div><label for="f2">Date of birth</label><input id="f2" type="date" required max="${today()}" value="${p.dob||''}"></div>
  <div><label for="f3">Gender</label><select id="f3">${['Female','Male','Other'].map(g=>`<option ${p.gender===g?'selected':''}>${g}</option>`).join('')}</select></div></div>
  <label for="f4">Phone</label><input id="f4" type="tel" required value="${esc(p.phone)}">
  <label for="f5">Address</label><input id="f5" value="${esc(p.address)}">
  <label for="f6">Emergency contact (name and phone)</label><input id="f6" value="${esc(p.emergency)}">
  <label for="f7">Allergies or alerts</label><input id="f7" placeholder="e.g. Allergic to penicillin" value="${esc(p.notes)}">${foot()}</form>`)}

let pick='';
function bookForm(pid='',aid=''){const a=aid?db.appts.find(x=>x.id===aid):{};pick=a.time||'';
  modal(`<form onsubmit="return saveAppt(event,'${aid}')"><h2>${aid?'Reschedule':'Book'} appointment</h2>
  <label for="b1">Patient</label><select id="b1" ${aid?'disabled':''}>${db.patients.map(p=>`<option value="${p.id}" ${p.id===pid?'selected':''}>${esc(p.name)} (${p.id})</option>`).join('')}</select>
  <div class="grid2"><div><label for="b2">Doctor / nurse</label><select id="b2" onchange="slotsUI('${aid}')">${doctors().map(d=>`<option value="${d.id}" ${d.id===a.did?'selected':''}>${esc(d.name)}</option>`).join('')}</select></div>
  <div><label for="b3">Date</label><input id="b3" type="date" min="${today()}" value="${a.date||selDate>=today()&&selDate||today()}" onchange="slotsUI('${aid}')"></div></div>
  <label>Available times</label><div class="slots" id="slots"></div>
  <label for="b4">Reason for visit</label><input id="b4" value="${esc(a.reason)}" placeholder="e.g. Check-up, follow-up">${foot(aid?'Save changes':'Book')}</form>`);slotsUI(aid)}
function slotsUI(aid){const s=freeSlots($('#b2').value,$('#b3').value,aid);if(!s.includes(pick))pick='';
  $('#slots').innerHTML=s.length?s.map(t=>`<button type="button" class="slot ${t===pick?'on':''}" onclick="pick='${t}';slotsUI('${aid}')">${t}</button>`).join(''):'<span class="sub">No free times. This doctor may be off that day or fully booked. Try another date.</span>'}

function visitForm(pid,aid=''){const p=pat(pid);
  modal(`<form onsubmit="return saveVisit(event,'${pid}','${aid}')"><h2>Visit: ${esc(p.name)}</h2>${p.notes?`<p class="badge b-arrived">⚠ ${esc(p.notes)}</p>`:''}
  <label for="v1">Diagnosis</label><input id="v1" required><label for="v2">Treatment / prescription</label><input id="v2">
  <label for="v3">Notes</label><textarea id="v3" rows="3"></textarea>${foot('Save visit')}</form>`)}

function staffForm(id){const s=id?staff(id):{role:'doctor',days:[1,2,3,4,5],start:'08:00',end:'16:00'};
  modal(`<form onsubmit="return saveStaff(event,'${id||''}')"><h2>${id?'Edit':'Add'} staff</h2>
  <label for="t1">Name</label><input id="t1" required value="${esc(s.name)}">
  <div class="grid2"><div><label for="t2">Role</label><select id="t2" onchange="$('#avail').hidden=this.value!=='doctor'">${['reception','doctor','admin'].map(r=>`<option value="${r}" ${s.role===r?'selected':''}>${r}</option>`).join('')}</select></div>
  <div><label for="t3">PIN (4+ digits)</label><input id="t3" type="password" inputmode="numeric" minlength="4" ${id?'placeholder="Leave blank to keep"':'required'}></div></div>
  <div id="avail" ${s.role!=='doctor'?'hidden':''}><label>Working days</label><div class="days">${DAYN.map((n,i)=>`<label><input type="checkbox" value="${i}" ${(s.days||[]).includes(i)?'checked':''}>${n}</label>`).join('')}</div>
  <div class="grid2"><div><label for="t4">From</label><input id="t4" type="time" value="${s.start||'08:00'}"></div><div><label for="t5">Until</label><input id="t5" type="time" value="${s.end||'16:00'}"></div></div></div>${foot()}</form>`)}