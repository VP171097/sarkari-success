(() => {
const $ = s => document.querySelector(s);
const COLORS = {jobs:'#6d5efc',results:'#12b886',admit:'#f59f00',answer:'#e64980',admission:'#339af0',syllabus:'#9775fa',yojna:'#20c997',upcoming:'#ff7a59'};
const ICONS = {jobs:'M3 8h18v12H3zM8 8V5h8v3',results:'M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0zM7 6H4v2a3 3 0 0 0 3 3M17 6h3v2a3 3 0 0 1-3 3',admit:'M3 8a2 2 0 0 0 2-2h14a2 2 0 0 0 2 2v8a2 2 0 0 0-2 2H5a2 2 0 0 0-2-2z',answer:'M15 7a4 4 0 1 1-3 6.5L4 21v-3l2-1v-2l2-1 3.5-3.5A4 4 0 0 1 15 7z',admission:'M2 9l10-5 10 5-10 5zM6 11v5c3 2 9 2 12 0v-5',syllabus:'M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2zM4 19V5',yojna:'M12 3l2 5 5 2-5 2-2 5-2-5-5-2 5-2z',upcoming:'M12 7v5l3 2M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0z'};
const ic = k => `<svg viewBox="0 0 24 24"><path d="${ICONS[k]||''}"/></svg>`;
const st = {seen:new Set(JSON.parse(localStorage.getItem('ss-seen')||'[]')),follow:new Set(JSON.parse(localStorage.getItem('ss-follow')||'[]')),data:null,sec:'all',q:'',today:false,closing:false,sort:'new',ag:'',fresh:false,view:'grid',limit:30,saved:new Set(JSON.parse(localStorage.getItem('ss-saved')||'[]')),cur:null};
const esc = s => String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const PRIO=['syllabus','answer','admit','results','yojna','admission','jobs','upcoming'];
const YOJNA=/\b(yojana|yojna|scheme|bhatta|ladli|subsidy)\b/i, NOTYOJNA=/result|admit|answer key|syllabus/i;
/* A post can sit in several source categories; give it exactly one home section. */
function prim(p){
  if(p._p) return p._p;
  const secs=(p.sections||[]).filter(k=>st.data.sections.some(s=>s.key===k));
  if(secs.length<=1) return p._p=secs[0]||'jobs';
  if(YOJNA.test(p.title)&&!NOTYOJNA.test(p.title)&&secs.some(k=>['jobs','admission','upcoming','yojna'].includes(k))) return p._p='yojna';
  return p._p=PRIO.find(k=>secs.includes(k))||secs[0];
}
const secBy = k => st.data.sections.find(s=>s.key===k);

/* ---------- recruiting agency detection ---------- */
const AG_SRC = [['UPSC','UPSC|Union Public Service'],['SSC','SSC'],['Railway (RRB/RRC)','RRB|RRC|Railway|NTPC|RPF'],['IBPS','IBPS'],['SBI','SBI|State Bank'],['RBI','RBI|Reserve Bank'],['NABARD','NABARD'],['LIC','LIC|Life Insurance'],
['UPSSSC','UPSSSC'],['UPPSC','UPPSC|UPPCS'],['UPESSC','UPESSC|UPSESSB'],['UP Police','UP Police|UPPRPB'],['BPSC','BPSC'],['BSSC','BSSC'],['Bihar Police','Bihar Police|CSBC|BPSSC'],['RPSC','RPSC'],['RSSB','RSSB|RSMSSB|Rajasthan'],['MPPSC','MPPSC'],['MPESB','MPESB|MP ESB|MPPEB'],['HSSC','HSSC|HTET'],['HPSC','HPSC'],
['DSSSB','DSSSB'],['UKSSSC','UKSSSC'],['UKPSC','UKPSC'],['JSSC','JSSC'],['JPSC','JPSC'],['OSSC','OSSC|OSSSC'],['OPSC','OPSC'],['TNPSC','TNPSC'],['KPSC','KPSC'],['APPSC','APPSC'],['TSPSC','TSPSC|TGPSC'],['GPSC','GPSC'],['GSSSB','GSSSB'],['WBPSC','WBPSC'],['PSSSB','PSSSB|PPSC|Punjab'],
['NTA','NTA|CUET|UGC NET|JEE|NEET'],['CBSE','CBSE'],['KVS/NVS','KVS|NVS'],['DRDO','DRDO'],['ISRO','ISRO'],['Indian Army','Army|Agniveer'],['Indian Navy','Navy'],['Air Force','Air Force|IAF|AFCAT'],['BSF','BSF'],['CRPF','CRPF'],['CISF','CISF'],['ITBP','ITBP'],['SSB','SSB'],['AIIMS','AIIMS'],['NHM','NHM|NRHM'],['High Court','High Court'],['India Post','India Post|Postal|GDS'],['IIT/NIT','IIT|NIT|IIIT'],['Universities','University|Vishwavidyalaya'],['Banks & Insurance','Bank|Insurance|NICL|UIIC|NIACL'],['UP Govt','UP|Uttar Pradesh|JEECUP']];
const AG = AG_SRC.map(([l,r])=>[l,new RegExp('\\b(?:'+r+')\\b','i')]);
const STOP=new Set(['UP','MP','HP','UK','CM','JOIN','NEW','LATEST','THE','ONLINE','BIHAR','DELHI','INDIAN']);
function agencyOf(p){
  if(p._ag) return p._ag;
  for(const h of [p.title,p.org||'']) for(const [l,rx] of AG) if(rx.test(h)) return p._ag=l;
  const w=(p.title.split(/[\s|\/-]+/)[0]||'').replace(/[^A-Za-z]/g,'');
  return p._ag = (w.length>=3&&w===w.toUpperCase()&&!STOP.has(w)) ? w : 'Others';
}

/* ---------- helpers ---------- */
const parseDMY = s => { const m=/(\d{1,2})[\/\-.](\d{1,2})[\/\-.](\d{4})/.exec(s||''); return m?new Date(+m[3],+m[2]-1,+m[1]):null };
const daysLeft = p => { const d=parseDMY(p.last_date); if(!d) return null; const t=new Date(); t.setHours(0,0,0,0); return Math.round((d-t)/864e5) };
const ageDays = iso => (Date.now()-new Date(iso))/864e5;
const MAX_AGE = {jobs:60,admission:60,yojna:90,upcoming:14,results:60,admit:30,answer:30,syllabus:180};
const DATED = ['jobs','admission','yojna'];
/* Upcoming items are mostly result/admit-card notices: their "last date" is the old application deadline, so only form-type posts use it. */
const formLike = p => /online form|registration|apply/i.test(p.title);
const hasDeadline = (p,k) => DATED.includes(k) || (k==='upcoming' && formLike(p));
/* A post is stale once its deadline has passed, or it is older than its section's useful life. */
const isStale = p => {
  if(p._st!==undefined) return p._st;
  const d=daysLeft(p);
  return p._st = (k=>{
    if(hasDeadline(p,k) && d!==null) return d<0;           // has a real deadline: expired?
    return ageDays(p.modified||p.date) > (MAX_AGE[k]||90);  // otherwise: too old to matter
  })(prim(p));
};
const isExpired = isStale;
const vacNum = p => { const m=/[\d,]+/.exec(p.vacancy||''); return m?+m[0].replace(/,/g,''):0 };
const ago = iso => { const s=(Date.now()-new Date(iso))/1e3; if(s<60)return'just now'; if(s<3600)return Math.floor(s/60)+'m ago'; if(s<86400)return Math.floor(s/3600)+'h ago'; if(s<2592e3)return Math.floor(s/86400)+'d ago'; return new Date(iso).toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'}) };
const isToday = iso => new Date(iso).toDateString()===new Date().toDateString();
const isNew = iso => Date.now()-new Date(iso) < 864e5;
const toast = (msg,fn) => { const t=$('#toast'); t.textContent=msg; t.classList.add('on'); t.onclick=()=>{fn&&fn();t.classList.remove('on')}; clearTimeout(t._t); t._t=setTimeout(()=>t.classList.remove('on'),6000) };
const persist = () => { localStorage.setItem('ss-saved',JSON.stringify([...st.saved])); $('#savedCount').textContent=st.saved.size; $('#savedBtn').setAttribute('aria-label',st.saved.size+' saved posts') };

/* ---------- data ---------- */
/* home.json is the light list (details stripped); older deployments only have index.json */
async function fetchData(cache,q){
  for(const f of ['data/home.json','data/index.json']){
    try{ const r=await fetch(f+q,{cache}); if(r.ok){ st.light=f.includes('home'); return await r.json(); } }catch{}
  }
  throw new Error('data unavailable');
}
let detP=null;
function getDetails(id){
  if(!st.light) return Promise.resolve((st.data.posts[id]||{}).d);
  detP = detP || fetch('data/details.json?'+encodeURIComponent(st.data.updated),{cache:'force-cache'}).then(r=>r.json()).catch(()=>{detP=null;return null});
  return detP.then(m=>m&&m[id]);
}
async function load() {
  $('#grid').innerHTML = '<div class="skeleton"></div>'.repeat(6);
  st.data = await fetchData('no-cache','?'+(Date.now()/3e5|0));
  setLive('ok','Synced '+ago(st.data.updated));
  $('#synced').textContent = new Date(st.data.updated).toLocaleString('en-IN');
  init();
  setInterval(liveRefresh, 5*60e3);
  document.addEventListener('visibilitychange',()=>!document.hidden&&liveRefresh());
}
function setLive(c,t){ $('#live').className='live '+c; $('#liveText').textContent=t }

/* Re-read our own published data every few minutes (it is rebuilt every 30 min with full details).
   Nothing is fetched from anywhere else, so every post always shows complete information. */
async function liveRefresh() {
  try {
    const nd = await fetchData('no-store','?'+Date.now());
    if(nd.updated===st.data.updated){ setLive('ok','Synced '+ago(st.data.updated)); return; }
    const before = new Set(Object.keys(st.data.posts));
    const added = Object.keys(nd.posts).filter(i=>!before.has(i)).length;
    st.data = nd; detP = null;
    $('#synced').textContent = new Date(nd.updated).toLocaleString('en-IN');
    setLive('ok','Synced '+ago(nd.updated));
    renderAll();
    if(added) toast(`${added} new update${added>1?'s':''} — tap to view`,()=>{ st.q=''; setSec('all'); $('#sort').value='new'; st.sort='new'; renderGrid(); $('#toolbar').scrollIntoView({behavior:'smooth'}); });
  } catch { setLive('', 'Offline cache'); }
}
function init(){
  const T = st.data.sections.reduce((a,s)=>a+s.total,0);
  $('#stats').innerHTML = [['all','All posts',T],...st.data.sections.map(s=>[s.key,s.label,s.total])].slice(0,6).map(([k,l,n],i)=>`<div class="stat rv" role="button" tabindex="0" style="transition-delay:${i*70}ms" data-go="${k}"><b data-n="${n}">0</b><span>${esc(l)}</span></div>`).join('');
  document.querySelectorAll('.stat b').forEach(b=>{const n=+b.dataset.n,t0=performance.now();(function f(t){const p=Math.min(1,(t-t0)/1200);b.textContent=Math.round(n*(1-Math.pow(1-p,3))).toLocaleString('en-IN');p<1&&requestAnimationFrame(f)})(t0)});
  $('#stats').onkeydown=e=>{if(e.key==='Enter'||e.key===' '){const s=e.target.closest('.stat');if(s){e.preventDefault();s.click()}}};
$('#stats').onclick=e=>{const s=e.target.closest('.stat');if(s){setSec(s.dataset.go);$('#toolbar').scrollIntoView({behavior:'smooth'})}};
  renderAll(); persist(); observeReveal();
}
const all = () => Object.values(st.data.posts);
function renderAll(){ renderChips(); renderAgencies(); renderTicker(); renderGrid(); renderToday(); }
const forYou = () => all().filter(p=>st.follow.has(agencyOf(p))&&!isStale(p));
function renderChips(){
  const c = $('#chips');
  c.innerHTML = [['all','All',all().length-all().filter(isExpired).length],...st.data.sections.map(s=>[s.key,s.label,secPosts(s.key).length])]
    .map(([k,l,n])=>`<button class="chip ${st.sec===k?'on':''}" data-k="${k}">${esc(l)}<small>${n}</small></button>`).join('')
    + (st.follow.size?`<button class="chip fy ${st.sec==='foryou'?'on':''}" data-k="foryou">⭐ For you<small>${forYou().length}</small></button>`:'')
    + `<button class="chip ${st.sec==='archive'?'on':''}" data-k="archive"><svg viewBox="0 0 24 24"><path d="M3 5h18v4H3zM5 9v10h14V9M10 13h4"/></svg>Archive<small>${all().filter(isExpired).length}</small></button>`
    + `<button class="chip ${st.sec==='saved'?'on':''}" data-k="saved"><svg viewBox="0 0 24 24"><path d="M6 3h12v18l-6-4-6 4z"/></svg>Saved<small>${st.saved.size}</small></button>`;
  c.onclick = e => { const b=e.target.closest('.chip'); if(b) setSec(b.dataset.k) };
  document.querySelectorAll('#tabbar [data-k]').forEach(b=>b.classList.toggle('on',b.dataset.k===st.sec));
}
function renderAgencies(){
  const cnt={}; all().forEach(p=>{const a=agencyOf(p); if(a!=='Others')cnt[a]=(cnt[a]||0)+1});
  const top=Object.entries(cnt).sort((a,b)=>b[1]-a[1]);
  if(st.ag&&!cnt[st.ag]) top.push([st.ag,0]);
  $('#agSel').innerHTML=`<option value="">All agencies</option>`+top.map(([a,n])=>`<option value="${esc(a)}"${st.ag===a?' selected':''}>${esc(a)} (${n})</option>`).join('');
  $('#agSel').classList.toggle('on',!!st.ag);
}
$('#agSel').onchange=e=>{st.ag=e.target.value;st.limit=30;renderGrid()};

/* ---------- More filters: state, qualification, fee, apply mode, posted within ---------- */
const STATES=[['Andhra Pradesh','Andhra',''],['Arunachal Pradesh','Arunachal',''],['Assam','Assam',''],['Bihar','Bihar',''],['Chhattisgarh','Chhattisgarh','CG'],['Delhi','Delhi|DSSSB',''],['Goa','\\bGoa\\b',''],['Gujarat','Gujarat|GSSSB|GPSC',''],['Haryana','Haryana|HSSC|HPSC',''],['Himachal Pradesh','Himachal|HPSSC','HP'],['Jammu & Kashmir','Jammu|Kashmir|JKSSB',''],['Jharkhand','Jharkhand|JSSC|JPSC',''],['Karnataka','Karnataka|KPSC|KEA',''],['Kerala','Kerala',''],['Madhya Pradesh','Madhya Pradesh|MPESB|MPPSC','MP'],['Maharashtra','Maharashtra|MPSC|Mumbai',''],['Manipur','Manipur',''],['Meghalaya','Meghalaya',''],['Mizoram','Mizoram',''],['Nagaland','Nagaland',''],['Odisha','Odisha|Orissa|OSSC|OPSC',''],['Punjab','Punjab|PSSSB|PPSC',''],['Rajasthan','Rajasthan|RSSB|RPSC|RSMSSB',''],['Sikkim','Sikkim',''],['Tamil Nadu','Tamil|TNPSC','TN'],['Telangana','Telangana|TSPSC|TGPSC',''],['Tripura','Tripura',''],['Uttar Pradesh','Uttar Pradesh|UPSSSC|UPPSC|UPESSC|UPPRPB|Lucknow','UP'],['Uttarakhand','Uttarakhand|UKSSSC|UKPSC',''],['West Bengal','West Bengal|WBPSC|Kolkata','WB']]
  .map(([n,a,b])=>[n,a?new RegExp(a,'i'):null,b?new RegExp('\\b'+b+'\\b'):null]);
const QUALN={'8th-pass':'8th Pass','10th-pass':'10th Pass','12th-pass':'12th Pass','graduate':'Graduate','post-graduate':'Post Graduate','iti':'ITI','diploma':'Diploma','engineering':'Engineering (B.E / B.Tech)'};
const _st=new WeakMap();
function stateOf(p){ if(_st.has(p)) return _st.get(p);
  let r=''; for(const t of [p.title,p.org||'',p.location||'']){ const h=STATES.find(([n,a,b])=>(a&&a.test(t))||(b&&b.test(t))); if(h){r=h[0];break} }
  _st.set(p,r); return r; }
const isFree=p=>{const f=(p.d&&p.d.fees)||[]; return f.length>0&&f.every(([,v])=>/^\W*(rs\.?\s*)?0\b|\bnil\b|\bfree\b/i.test(v))};
const MF={state:'',qual:'',fee:'',mode:'',within:''};
const mfActive=()=>Object.values(MF).filter(Boolean).length;
function mfMatch(p){
  if(MF.state&&stateOf(p)!==MF.state) return false;
  if(MF.qual&&!((p.d&&p.d.qual)||[]).includes(MF.qual)) return false;
  if(MF.fee==='free'&&!isFree(p)) return false;
  if(MF.mode&&!String(p.mode||'').toLowerCase().includes(MF.mode)) return false;
  if(MF.within&&ageDays(p.date)>+MF.within) return false;
  return true;
}
const mfPop=document.createElement('div'); mfPop.className='mf-pop'; mfPop.hidden=true; mfPop.setAttribute('role','dialog'); mfPop.setAttribute('aria-label','More filters'); document.body.appendChild(mfPop);
function mfBuild(){
  const sc={},qc={}; all().forEach(p=>{const s=stateOf(p); if(s)sc[s]=(sc[s]||0)+1; ((p.d&&p.d.qual)||[]).forEach(q=>qc[q]=(qc[q]||0)+1)});
  const opt=(v,l,cur)=>`<option value="${esc(v)}"${cur===v?' selected':''}>${esc(l)}</option>`;
  mfPop.innerHTML=`<div class="mf-h"><b>More filters</b><button type="button" class="mf-x" aria-label="Close">×</button></div>
  <label>State<select data-f="state">${opt('','Any state',MF.state)}${Object.entries(sc).sort((a,b)=>b[1]-a[1]).map(([n,c])=>opt(n,`${n} (${c})`,MF.state)).join('')}</select></label>
  <label>Qualification<select data-f="qual">${opt('','Any qualification',MF.qual)}${Object.entries(qc).sort((a,b)=>b[1]-a[1]).map(([q,c])=>opt(q,`${QUALN[q]||q} (${c})`,MF.qual)).join('')}</select></label>
  <label>Application fee<select data-f="fee">${opt('','Any',MF.fee)}${opt('free','Free (no fee)',MF.fee)}</select></label>
  <label>Apply mode<select data-f="mode">${opt('','Any',MF.mode)}${opt('online','Online',MF.mode)}${opt('offline','Offline',MF.mode)}</select></label>
  <label>Posted<select data-f="within">${opt('','Any time',MF.within)}${opt('1','Last 24 hours',MF.within)}${opt('7','Last 7 days',MF.within)}${opt('30','Last 30 days',MF.within)}</select></label>
  <div class="mf-f"><button type="button" class="mf-clear">Clear all</button><button type="button" class="mf-done">Show results</button></div>`;
}
function mfSync(){ const n=mfActive(), b=$('#mfN'); b.hidden=!n; b.textContent=n; $('#mfBtn').classList.toggle('on',n>0); }
function mfPlace(){
  const r=$('#mfBtn').getBoundingClientRect(), h=mfPop.offsetHeight;
  mfPop.style.left=Math.max(12,Math.min(r.left,innerWidth-mfPop.offsetWidth-12))+'px';
  let t=r.bottom+8; if(t+h>innerHeight-12) t=Math.max(12,r.top-h-8);
  mfPop.style.top=t+'px';
}
function mfOpen(open){
  if(open) mfBuild();
  mfPop.hidden=!open; $('#mfBtn').setAttribute('aria-expanded',open);
  if(open) mfPlace();
}
$('#mfBtn').onclick=e=>{e.stopPropagation(); mfOpen(mfPop.hidden)};
mfPop.onchange=e=>{const f=e.target.dataset.f; if(!f) return; MF[f]=e.target.value; st.limit=30; mfSync(); renderGrid()};
mfPop.onclick=e=>{
  if(e.target.closest('.mf-x,.mf-done')) mfOpen(false);
  if(e.target.closest('.mf-clear')){ Object.keys(MF).forEach(k=>MF[k]=''); st.limit=30; mfSync(); mfBuild(); renderGrid() }
};
document.addEventListener('click',e=>{ if(!mfPop.hidden&&!e.target.closest('.mf-pop,#mfBtn')) mfOpen(false) });
addEventListener('keydown',e=>{ if(e.key==='Escape'&&!mfPop.hidden) mfOpen(false) });
addEventListener('scroll',()=>{ if(!mfPop.hidden&&innerWidth>760) mfPlace() },{passive:true});addEventListener('resize',()=>{ if(!mfPop.hidden) mfPlace() });
function setSec(k,fresh=false){ st.sec=k; st.fresh=fresh; st.limit=30; renderChips(); renderGrid(); }
function renderTicker(){
  const items = [...all()].sort((a,b)=>b.date.localeCompare(a.date)).slice(0,14);
  const h = items.map(p=>`<a data-id="${p.id}">${esc(p.title)}</a>`).join('');
  $('#ticker').innerHTML = h+h;
  $('#ticker').onclick = e => { const a=e.target.closest('a'); if(a) openPost(+a.dataset.id) };
}
function filt(list){
  const q = st.q.trim().toLowerCase();
  if(st.ag) list = list.filter(p=>agencyOf(p)===st.ag);
  if(mfActive()) list = list.filter(mfMatch);
  if(q) list = list.filter(p=>q.split(/\s+/).every(w=>(p.title+' '+(p.org||'')+' '+agencyOf(p)).toLowerCase().includes(w)));
  if(st.fresh) list = list.filter(p=>isNew(p.date));
  if(st.today) list = list.filter(p=>isToday(p.date));
  if(st.closing) list = list.filter(p=>{const d=daysLeft(p);return d!==null&&d>=0&&d<=7});
  const live=x=>x&&x>=Date.now()-864e5?x:9e15;
  const s = {new:(a,b)=>b.date.localeCompare(a.date),mod:(a,b)=>b.modified.localeCompare(a.modified),vac:(a,b)=>vacNum(b)-vacNum(a),
    last:(a,b)=>live(parseDMY(a.last_date))-live(parseDMY(b.last_date))}[st.sort];
  return [...list].sort(s);
}
const secPosts = k => secBy(k).ids.map(i=>st.data.posts[i]).filter(p=>p&&prim(p)===k&&!isStale(p));
function visible(){
  const list = st.sec==='foryou' ? forYou() : st.sec==='saved' ? all().filter(p=>st.saved.has(p.id)) : st.sec==='archive' ? all().filter(isExpired) : secPosts(st.sec);
  return filt(list);
}
function card(p,i,hideTag){
  const k=prim(p), d=daysLeft(p);
  const showLD=hasDeadline(p,k)&&p.last_date&&!/^\s*(n\/?a|na|none|nil|-+|—)\s*$/i.test(String(p.last_date));
  const ld=esc(String(p.last_date||'').slice(0,26));
  const dl = !showLD?'':d===null?`<span class="pill">📅 Last date: ${ld}</span>`:d<0?`<span class="pill dead">Closed · ${ld}</span>`:d<=7?`<span class="pill hot">⏳ Last date: ${ld} · ${d===0?'today':d+'d left'}</span>`:`<span class="pill ok">📅 Last date: ${ld}</span>`;
  return `<article class="card${st.seen.has(p.id)?' seen':''}" data-id="${p.id}" style="--tc:${COLORS[k]};animation-delay:${Math.min(i,12)*30}ms">
    <div class="c-top">${hideTag===true?'':`<span class="tag">${esc(secBy(k).label)}</span>`}${agencyOf(p)!=='Others'?`<span class="agtag" data-ag="${esc(agencyOf(p))}">${esc(agencyOf(p))}</span>`:''}${isNew(p.date)?'<span class="new">NEW</span>':''}<span>${ago(p.date)}</span>
      <button class="save ${st.saved.has(p.id)?'on':''}" data-save="${p.id}" aria-label="Save" title="Save"><svg viewBox="0 0 24 24"><path d="M6 3h12v18l-6-4-6 4z"/></svg></button></div>
    <h3>${esc(p.title)}</h3>${p.org?`<div class="org">${esc(p.org)}</div>`:''}
    <div class="c-foot">${dl?`<div class="c-dl">${dl}</div>`:''}<div class="pills">${/^\s*[\d,]+/.test(p.vacancy||'')&&p.vacancy.length<=24?`<span class="pill">👥 ${esc(p.vacancy)}</span>`:''}</div>
      <button class="vd" type="button" aria-label="View details: ${esc(p.title)}">View details <svg viewBox="0 0 24 24"><path d="M5 12h14M13 6l6 6-6 6"/></svg></button></div></article>`;
}
const PREVIEW = 6;
function renderGrid(){
  const g=$('#grid');
  if(st.sec==='all'){
    g.className='stack'+($('.view .on')?.dataset.view==='list'?' list':'');
    let total=0;
    const html = st.data.sections.map(sec=>{
      const list = filt(secPosts(sec.key));
      if(!list.length) return ''; total+=list.length;
      return `<section class="sec rv" style="--tc:${COLORS[sec.key]}" id="sec-${sec.key}">
        <div class="sec-h"><span class="sec-ic">${ic(sec.key)}</span><h2>${esc(sec.label)}</h2><small>${list.length} update${list.length>1?'s':''}</small>
        <button class="va" data-go="${sec.key}">View all <svg viewBox="0 0 24 24"><path d="M5 12h14M13 6l6 6-6 6"/></svg></button></div>
        <div class="sgrid grid">${list.slice(0,PREVIEW).map((p,i)=>card(p,i,sec.key==='syllabus'||sec.key==='yojna')).join('')}</div></section>`;
    }).filter(Boolean).map((h,i)=>i%2===1?h+'<div class="ad-slot" data-slot="inline"></div>':h).join('');
    $('#meta').textContent = `${total} update${total===1?'':'s'} across ${st.data.sections.length} sections${st.q?` for “${st.q}”`:''}`;
    g.innerHTML = html || `<div class="empty"><h3>Nothing here yet</h3><p>Try another search or clear the filters.</p></div>`;
    $('#more').hidden=true; observeReveal(); window.ssAds&&ssAds(); return;
  }
  const list = visible();
  g.className='grid'+($('.view .on')?.dataset.view==='list'?' list':'');
  $('#meta').innerHTML = `${list.length} update${list.length===1?'':'s'}${st.fresh?' from the last 24 hours':''}${st.q?` for “${esc(st.q)}”`:''}`+(st.fresh?` <button class="clr" id="clrFresh">✕ Show all ${esc(secBy(st.sec)?.label||'')}</button>`:'');
  const cf=$('#clrFresh'); if(cf) cf.onclick=()=>setSec(st.sec);
  g.innerHTML = list.length ? list.slice(0,st.limit).map(card).join('') : `<div class="empty"><h3>Nothing here yet</h3><p>Try another category or clear the filters.</p></div>`;
  $('#more').hidden = list.length<=st.limit;
  window.ssTrack&&ssTrack('view_section',{section:st.sec});
}
$('#grid').addEventListener('click',e=>{
  const at=e.target.closest('.agtag'); if(at){e.stopPropagation();st.ag=at.dataset.ag;st.limit=30;renderAgencies();renderGrid();return}
  const va=e.target.closest('[data-go]'); if(va){setSec(va.dataset.go);$('#toolbar').scrollIntoView({behavior:'smooth'});return}
  const s=e.target.closest('[data-save]'); if(s){e.stopPropagation();toggleSave(+s.dataset.save);return}
  const c=e.target.closest('.card'); if(c) openPost(+c.dataset.id);
});
$('#grid').addEventListener('pointermove',e=>{const c=e.target.closest('.card');if(c){const r=c.getBoundingClientRect();c.style.setProperty('--mx',e.clientX-r.left+'px');c.style.setProperty('--my',e.clientY-r.top+'px')}});
function toggleSave(id){ const was=st.saved.has(id); was?st.saved.delete(id):st.saved.add(id); if(!was){document.querySelectorAll(`[data-save="${id}"]`).forEach(burst);toast('Saved ✓ — find it under Saved')} persist(); renderChips(); if(st.sec==='saved')renderGrid(); else document.querySelectorAll(`[data-save="${id}"]`).forEach(b=>b.classList.toggle('on',st.saved.has(id))); if(st.cur===id)$('#dSave').style.color=st.saved.has(id)?'var(--c)':'' }

/* ---------- controls ---------- */
$('#more').onclick=()=>{st.limit+=30;renderGrid()};
$('#fToday').onchange=e=>{st.today=e.target.checked;renderGrid()};
$('#fClosing').onchange=e=>{st.closing=e.target.checked;renderGrid()};
$('#sort').onchange=e=>{st.sort=e.target.value;renderGrid()};
document.querySelectorAll('.view button').forEach(b=>b.onclick=()=>{document.querySelectorAll('.view button').forEach(x=>x.classList.toggle('on',x===b));$('#grid').classList.toggle('list',b.dataset.view==='list')});
$('#heroForm').onsubmit=e=>{e.preventDefault();st.q=$('#heroInput').value;st.sec='all';st.limit=30;renderChips();renderGrid();$('#toolbar').scrollIntoView({behavior:'smooth'})};
$('#heroInput').oninput=e=>{st.q=e.target.value;st.limit=30;renderGrid()};
$('#savedBtn').onclick=()=>{setSec('saved');$('#toolbar').scrollIntoView({behavior:'smooth'})};
$('#themeBtn').onclick=()=>{const t=document.documentElement.dataset.theme==='dark'?'light':'dark';document.documentElement.dataset.theme=t;localStorage.setItem('ss-theme',t)};

/* ---------- search palette ---------- */
let pSel=0,pRes=[];
const pOpen=()=>{$('#searchOv').hidden=false;$('#pInput').value='';pRender();setTimeout(()=>$('#pInput').focus(),20)};
const pClose=()=>$('#searchOv').hidden=true;
function pRender(){
  const q=$('#pInput').value.trim().toLowerCase();
  pRes=[...all()].filter(p=>!q||q.split(/\s+/).every(w=>p.title.toLowerCase().includes(w))).sort((a,b)=>b.date.localeCompare(a.date)).slice(0,30);
  pSel=0;
  $('#pList').innerHTML=pRes.map((p,i)=>`<li class="${i?'':'on'}" data-i="${i}"><span class="tag" style="--tc:${COLORS[prim(p)]}">${esc(secBy(prim(p)).label)}</span><span>${esc(p.title)}</span></li>`).join('')||'<li>No matches</li>';
}
$('#openSearch').onclick=pOpen; $('#pInput').oninput=pRender;
$('#searchOv').onclick=e=>{if(e.target.id==='searchOv')pClose();const li=e.target.closest('li[data-i]');if(li){pClose();openPost(pRes[+li.dataset.i].id)}};
document.addEventListener('keydown',e=>{
  const typing=/INPUT|SELECT/.test(document.activeElement.tagName);
  if((e.key==='/'&&!typing)||((e.ctrlKey||e.metaKey)&&e.key==='k')){e.preventDefault();pOpen()}
  if(e.key==='Escape'){pClose();closeDrawer()}
  if(!$('#searchOv').hidden&&(e.key==='ArrowDown'||e.key==='ArrowUp')){e.preventDefault();pSel=Math.max(0,Math.min(pRes.length-1,pSel+(e.key==='ArrowDown'?1:-1)));document.querySelectorAll('#pList li').forEach((l,i)=>{l.classList.toggle('on',i===pSel);i===pSel&&l.scrollIntoView({block:'nearest'})})}
  if(!$('#searchOv').hidden&&e.key==='Enter'&&pRes[pSel]){pClose();openPost(pRes[pSel].id)}
});

/* ---------- detail drawer ---------- */
function dNotes(ns){
  if(!Array.isArray(ns)||!ns.length) return '';
  return ns.map(t=>`<section class="dsec"><h4>📌 ${esc(t.t)}</h4>${t.i.length>1?`<ul class="docs">${t.i.map(x=>`<li>${esc(x)}</li>`).join('')}</ul>`:`<p>${esc(t.i[0])}</p>`}</section>`).join('');
}
function dSteps(ss){
  if(!Array.isArray(ss)||!ss.length) return '';
  return ss.map(t=>`<section class="dsec"><h4>📝 ${esc(t.t)}</h4><ol class="steps">${t.i.map(x=>`<li>${esc(x)}</li>`).join('')}</ol></section>`).join('');
}
function dTables(ts){
  if(!Array.isArray(ts)||!ts.length) return '';
  return ts.map(t=>`<section class="dsec"><h4>📋 ${esc(t.t||t.h[0])}</h4><div class="dtw"><table class="dt"><thead><tr>${t.h.map(h=>`<th>${esc(h)}</th>`).join('')}</tr></thead><tbody>${t.r.map(r=>`<tr>${r.map((c,i)=>`<td${/^[\d,.\s-]+$/.test(c)&&c?' class="n"':c.length>40?' class="tx"':''} data-l="${esc(t.h[i])}">${esc(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div></section>`).join('');
}
async function openPost(id){
  const p=st.data.posts[id]; if(!p) return; st.cur=id;
  if(!st.seen.has(id)){st.seen.add(id);localStorage.setItem('ss-seen',JSON.stringify([...st.seen].slice(-600)));document.querySelectorAll(`.card[data-id="${id}"]`).forEach(c=>c.classList.add('seen'))}
  $('#dSave').style.color=st.saved.has(id)?'var(--c)':'';
  const facts=[['Agency',agencyOf(p)!=='Others'?agencyOf(p):''],['Organisation',p.org],['Apply mode',p.mode],['Location',p.location],['Vacancy',p.vacancy],['Last date',p.last_date],['Posted',new Date(p.date).toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'})]].filter(f=>f[1]);
  $('#dBody').innerHTML=`<span class="tag" style="--tc:${COLORS[prim(p)]}">${esc(secBy(prim(p)).label)}</span><h2 class="t">${esc(p.title)}</h2>${agencyOf(p)!=='Others'?`<button class="follow ${st.follow.has(agencyOf(p))?'on':''}" data-fa="${esc(agencyOf(p))}">${st.follow.has(agencyOf(p))?'★ Following':'☆ Follow'} ${esc(agencyOf(p))}</button>`:''}
    <div class="facts">${facts.map(f=>`<div class="fact"><small>${f[0]}</small><b>${esc(f[1])}</b></div>`).join('')}</div>
    <div class="art" id="art"></div>`;
  $('#drawer').classList.add('open'); $('#scrim').classList.add('on'); $('#drawer').setAttribute('aria-hidden','false'); $('#drawer').inert=false; document.body.style.overflow='hidden';
  history.replaceState(null,'','#post-'+id);
  $('#art').innerHTML='<div class="skeleton" style="height:140px"></div>';
  const d=(await getDetails(id))||p.d||{};
  if(st.cur!==id) return;
  const list=(title,rows,ico)=>Array.isArray(rows)&&rows.length?`<section class="dsec"><h4>${ico} ${title}</h4><dl>${rows.map(([a,b])=>`<div><dt>${esc(a)}</dt><dd>${esc(b)}</dd></div>`).join('')}</dl></section>`:'';
  const srcOk=u=>!/rojgarresult/i.test(u)||/\/wp-content\/uploads\//i.test(u);
  const isUrl=u=>/^https?:\/\//.test(u)&&srcOk(u);
  const mk=([l,u])=>isUrl(u)?`<a class="lnk" href="${esc(u)}" target="_blank" rel="noopener nofollow">${esc(l)} ↗</a>`:`<span class="lnk off">${esc(l)}: ${esc(u)}</span>`;
  const all_=(Array.isArray(d.links)?d.links:[]).filter(([l,u])=>srcOk(u));
  const TOP=12;
  const links=all_.slice(0,TOP).map(mk).join('')+(all_.length>TOP?`<details class="more-l"><summary>Show ${all_.length-TOP} more links</summary><div class="lnks">${all_.slice(TOP).map(mk).join('')}</div></details>`:'');
  $('#art').innerHTML = (links?`<section class="dsec"><h4>🔗 Links <small>(${all_.length})</small></h4><div class="lnks">${links}</div></section>`:'')
    + list('Important dates',d.dates,'📅') + list('Application fee',d.fees,'💳') + list('Age limit',d.age,'🎂')
    + list('Eligibility',d.elig,'✅') + (Array.isArray(d.tables)&&d.tables.length?'':list('Vacancy details',d.vac,'👥')) + dTables(d.tables) + dSteps(d.steps) + dNotes(d.notes)
    + (Array.isArray(d.docs)&&d.docs.length?`<section class="dsec"><h4>📄 Documents required</h4><ul class="docs">${d.docs.map(x=>`<li>${esc(x)}</li>`).join('')}</ul></section>`:'')
    + list('Key details',d.info,'ℹ️')
    + (p.qualification?`<section class="dsec"><h4>🎓 Qualification</h4><p>${esc(p.qualification)}</p></section>`:'')
    + '<div class="ad-slot" data-slot="drawer"></div>';
  window.ssAds&&ssAds($('#art')); window.ssTrack&&ssTrack('view_post',{post_id:id,title:p.title.slice(0,90)});
}
function closeDrawer(){ st.cur=null; $('#drawer').classList.remove('open'); $('#scrim').classList.remove('on'); $('#drawer').setAttribute('aria-hidden','true'); $('#drawer').inert=true; document.body.style.overflow=''; if(location.hash)history.replaceState(null,'',location.pathname+location.search) }
$('#dClose').onclick=closeDrawer; $('#scrim').onclick=closeDrawer;
$('#dSave').onclick=()=>st.cur&&toggleSave(st.cur);
$('#dShare').onclick=async()=>{const p=st.data.posts[st.cur];if(!p)return;const u=new URL('p/'+st.cur+'.html',location.href).href;try{navigator.share?await navigator.share({title:p.title,url:u}):(await navigator.clipboard.writeText(u),toast('Link copied'))}catch{}};

/* ---------- delight: motion + personal touches ---------- */
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
let io;
function observeReveal(){
  const els=[...document.querySelectorAll('.rv:not(.in)')];
  if(reduce||!('IntersectionObserver' in window)){els.forEach(e=>e.classList.add('in'));return}
  io=io||new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}}),{rootMargin:'0px 0px -8% 0px',threshold:.06});
  els.forEach(e=>io.observe(e));
}
function countUp(b,n,ms=1000){const t0=performance.now();(function f(t){const p=Math.min(1,(t-t0)/ms);b.textContent=Math.round(n*(1-Math.pow(1-p,3))).toLocaleString('en-IN');p<1&&requestAnimationFrame(f)})(t0)}
function renderToday(){
  const n={};all().forEach(p=>{if(isNew(p.date)&&!isStale(p)){const k=prim(p);n[k]=(n[k]||0)+1}});
  const keys=st.data.sections.map(s=>s.key).filter(k=>n[k]);
  const el=$('#today'); if(!keys.length){el.innerHTML='';return}
  el.innerHTML=`<span class="t-l"><i></i>Fresh in the last 24 hours</span>`+keys.map(k=>`<button data-go="${k}" style="--tc:${COLORS[k]}">${ic(k)}<b data-n="${n[k]}">0</b> ${esc(secBy(k).label)}</button>`).join('');
  el.querySelectorAll('b').forEach(b=>countUp(b,+b.dataset.n,900));
  el.onclick=e=>{const b=e.target.closest('[data-go]');if(b){setSec(b.dataset.go,true);$('#toolbar').scrollIntoView({behavior:'smooth'})}};
}
function burst(btn){
  btn.classList.remove('pop');void btn.offsetWidth;btn.classList.add('pop');
  if(reduce)return;
  for(let i=0;i<9;i++){const s=document.createElement('i');s.className='bp';const a=i/9*Math.PI*2,r=18+Math.random()*10;s.style.cssText=`--dx:${Math.cos(a)*r}px;--dy:${Math.sin(a)*r}px;background:hsl(${20+i*35} 90% 60%)`;btn.appendChild(s);setTimeout(()=>s.remove(),700)}
}
$('#dBody').addEventListener('click',e=>{const b=e.target.closest('.follow');if(!b)return;const a=b.dataset.fa;
  st.follow.has(a)?st.follow.delete(a):st.follow.add(a);localStorage.setItem('ss-follow',JSON.stringify([...st.follow]));
  b.classList.toggle('on',st.follow.has(a));b.textContent=(st.follow.has(a)?'★ Following ':'☆ Follow ')+a;renderChips();
  toast(st.follow.has(a)?`Following ${a} — see its posts under “For you”`:`Unfollowed ${a}`)});
/* scroll progress + back to top + parallax */
const prog=$('#prog'),toTop=$('#toTop');let tick=false;
addEventListener('scroll',()=>{if(tick)return;tick=true;requestAnimationFrame(()=>{const h=document.documentElement,m=h.scrollHeight-innerHeight;prog.style.transform=`scaleX(${m>0?scrollY/m:0})`;toTop.classList.toggle('show',scrollY>700);tick=false})},{passive:true});
toTop.onclick=()=>scrollTo({top:0,behavior:'smooth'});
if(!reduce&&matchMedia('(pointer:fine)').matches){let raf;addEventListener('pointermove',e=>{cancelAnimationFrame(raf);raf=requestAnimationFrame(()=>{const a=document.querySelector('.aurora');a.style.setProperty('--px',(e.clientX/innerWidth-.5).toFixed(3));a.style.setProperty('--py',(e.clientY/innerHeight-.5).toFixed(3))})},{passive:true})}
/* mobile tab bar */
$('#tabbar').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.act==='search')return pOpen();setSec(b.dataset.k);b.dataset.k==='all'?scrollTo({top:0,behavior:'smooth'}):$('#toolbar').scrollIntoView({behavior:'smooth'})});
/* installable app */
let dip;addEventListener('beforeinstallprompt',e=>{e.preventDefault();dip=e;$('#installBtn').hidden=false});
$('#installBtn').onclick=async()=>{if(!dip)return;dip.prompt();await dip.userChoice;dip=null;$('#installBtn').hidden=true};
if('serviceWorker' in navigator&&/^https?:$/.test(location.protocol)) addEventListener('load',()=>navigator.serviceWorker.register('sw.js').catch(()=>{}));

/* Navigation: #cat-<section> links (top nav, menu, footer, other pages) */
function hashGo(){
  const m=/^#cat-([a-z]+)/.exec(location.hash); if(!m||!st.data) return;
  let k=m[1]; const ok=['all','archive','saved','foryou',...st.data.sections.map(s=>s.key)];
  if(!ok.includes(k)) return; if(k==='foryou'&&!st.follow.size) k='all';
  st.q=''; setSec(k);
  if(k==='all') window.scrollTo({top:0,behavior:'smooth'}); else $('#toolbar').scrollIntoView({behavior:'smooth'});
}
document.addEventListener('click',e=>{const l=e.target.closest('a[href^="#cat-"]'); if(l){e.preventDefault(); const h=l.getAttribute('href'); history.replaceState(null,'',h==='#cat-all'?location.pathname+location.search:h); st.q=''; setSec(h.slice(5)==='all'?'all':h.slice(5)); if(h==='#cat-all') window.scrollTo({top:0,behavior:'smooth'}); else hashGo()}});
window.addEventListener('hashchange',()=>{hashGo();const m=/^#post-(\d+)/.exec(location.hash);if(m)openPost(+m[1])});
load().then(()=>{hashGo();const m=/^#post-(\d+)/.exec(location.hash);if(m)openPost(+m[1])}).catch(e=>{console.error(e);$('#grid').innerHTML='<div class="empty"><h3>Couldn\'t load data</h3><p>Run <code>python3 scripts/fetch_data.py</code> and serve over http.</p></div>';setLive('','Error')});
})();

/* nav search button: hide while the hero search is visible */
(function(){var hs=document.getElementById('heroForm'),sb=document.getElementById('openSearch');if(!hs||!sb||!('IntersectionObserver' in window))return;
document.body.classList.add('hero-search-on');
new IntersectionObserver(function(en){document.body.classList.toggle('hero-search-on',en[0].isIntersecting)},{rootMargin:'-64px 0px 0px 0px'}).observe(hs)})();
