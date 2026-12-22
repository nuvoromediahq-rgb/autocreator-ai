// AutoCreator AI - lean UI. Sirf 6 sections, koi faltu feature nahi.
const $=s=>document.querySelector(s);
const api=async(u,o={})=>{const r=await fetch(u,{headers:{'Content-Type':'application/json'},...o});
  const d=await r.json().catch(()=>({})); if(!r.ok) throw new Error(d.detail||d.error||r.status); return d};
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const fmtN=n=>Number(n||0).toLocaleString("en-IN");
const SECTIONS=["Overview","Video Editor","YouTube Dashboard","Instagram Dashboard","Automation Agent","Account Connections"];
const NAV_LABELS={"Overview":"🏠 Dashboard","Video Editor":"📚 Library / Upload",
"YouTube Dashboard":"▶️ YouTube","Instagram Dashboard":"📸 Instagram",
"Automation Agent":"🤖 Automation / Schedule","Account Connections":"🔗 Accounts"};
let current="Overview";
$("#nav").innerHTML=SECTIONS.map(s=>`<button data-s="${s}">${NAV_LABELS[s]}</button>`).join("");
$("#nav").onclick=e=>{if(e.target.dataset.s){current=e.target.dataset.s;render();
  $("#sidebar").classList.remove("open")}};
const menuBtn=$("#menuBtn"); if(menuBtn)menuBtn.onclick=()=>$("#sidebar").classList.toggle("open");
const themeBtn=$("#themeBtn"); if(themeBtn)themeBtn.onclick=()=>{const h=document.documentElement;
  h.dataset.theme=h.dataset.theme==="dark"?"light":"dark";localStorage.theme=h.dataset.theme};
if(localStorage.theme)document.documentElement.dataset.theme=localStorage.theme;
document.querySelectorAll("#bottomNav button").forEach(b=>b.onclick=()=>{current=b.dataset.s;render()});
const installBtn=$("#installBtn"); if(installBtn)installBtn.style.display="none";

const UPLOAD_CARD=`
  <div class="card" id="manualUploadCard">
    <h3>📤 Manual Upload — apni MP4 publish karo</h3>
    <label>Video file (.mp4)</label><input type="file" id="muFile" accept="video/mp4,.mp4">
    <label>Title</label><input id="muTitle" placeholder="Video title">
    <label>Description</label><textarea id="muDesc" rows="3" placeholder="Description + hashtags"></textarea>
    <label>Thumbnail (optional, jpg/png)</label><input type="file" id="muThumb" accept="image/jpeg,image/png">
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">
      <div><label>Privacy (YouTube)</label><select id="muPrivacy">
        <option value="public">Public</option><option value="private">Private</option>
        <option value="unlisted">Unlisted</option></select></div>
      <div><label>Platforms</label>
        <label><input type="checkbox" id="muYt" checked> YouTube</label>
        <label><input type="checkbox" id="muIg" checked> Instagram</label></div>
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">
      <div><label>YouTube channel</label><select id="muYtAcct">
        <option value="youtube">Channel 1</option><option value="youtube2">Channel 2</option></select></div>
      <div><label>Instagram account</label><select id="muIgAcct">
        <option value="instagram">Account 1</option><option value="instagram2">Account 2</option></select></div>
    </div>
    <p class="muted">🎬 Quality: file bilkul as-is jati hai, website recompress nahi karti.
    YouTube/Instagram apne server par khud compress karte hain — 1080p upload par sabse achhi quality milti hai.</p>
    <button class="btn" id="muBtn">🚀 Publish karo</button>
    <p id="muMsg" class="muted"></p>
  </div>
  <div class="card" id="libCard"><h3>📚 Library — Drive + Website videos</h3>
    <p class="muted">Upar title/description/privacy/platform bharo, phir kisi video par Post dabao.
    Post hone ke baad video library se delete ho jayegi. Same video dobara post nahi hogi.</p>
    <div id="libList"><p class="muted">⏳ Library load ho rahi hai…</p></div></div>`;

function formVals(){
  const plats=[]; if($("#muYt")?.checked)plats.push("youtube"); if($("#muIg")?.checked)plats.push("instagram");
  return {title:$("#muTitle")?.value.trim()||"", description:$("#muDesc")?.value||"",
          privacy:$("#muPrivacy")?.value||"public", platforms:plats.join(","),
          youtube_account:$("#muYtAcct")?.value||"youtube",
          instagram_account:$("#muIgAcct")?.value||"instagram"};
}
async function pollStatus(ids,msgEl){
  const real=ids.filter(x=>x);
  for(let i=0;i<60;i++){
    await new Promise(r=>setTimeout(r,5000));
    try{
      const d=await api("/api/publish/status?ids="+real.join(","));
      const lines=d.results.map(x=>`${x.platform}: ${x.status}`+
        (x.url?` — <a href="${esc(x.url)}" target="_blank">${esc(x.url)}</a>`:"")+
        (x.error?` ⚠ ${esc(x.error)}`:""));
      if(msgEl)msgEl.innerHTML=lines.join("<br>");
      if(d.results.every(x=>["published","failed","ambiguous"].includes(x.status))){
        loadLibrary(); return;
      }
    }catch(e){ /* polling chalti rahegi */ }
  }
  if(msgEl)msgEl.innerHTML+=" <br>⏳ Abhi bhi chal raha hai — Automation / Schedule me status dekho. Dobara upload mat karo.";
}
function showResults(r,msgEl){
  const lines=(r.results||[]).map(x=>`${x.platform}: ${x.status}`+
    (x.duplicate_prevented?" (duplicate roka gaya)":"")+
    (x.url?` — <a href="${esc(x.url)}" target="_blank">${esc(x.url)}</a>`:""));
  if(msgEl)msgEl.innerHTML=lines.join("<br>")+"<br>⏳ Background me publish ho raha hai…";
  pollStatus((r.results||[]).map(x=>x.id),msgEl);
}
async function loadLibrary(){
  const el=$("#libList"); if(!el)return;
  try{
    const d=await api("/api/library");
    let html="";
    if(!d.drive_connected)html+=`<p class="muted">Google Drive connected nahi hai.
      <a href="/api/oauth/drive/start">Drive connect karo</a> (ek baar).</p>`;
    const items=[...(d.local||[]).map(v=>({source:"local",ref:String(v.id),name:v.title||("Video #"+v.id)})),
                 ...(d.drive||[]).map(f=>({source:"drive",ref:f.id,name:f.name}))];
    html+=items.length?items.map(v=>`<div style="display:flex;justify-content:space-between;gap:10px;margin:8px 0;align-items:center">
      <span>${v.source==="drive"?"☁️":"💾"} ${esc(v.name)}</span>
      <button class="btn" data-libpost data-source="${v.source}" data-ref="${esc(v.ref)}">Post</button></div>`).join("")
      :`<p class="muted">Library khaali hai. Drive me MP4 daalo ya upar se upload karo.</p>`;
    el.innerHTML=html;
    el.querySelectorAll("[data-libpost]").forEach(b=>b.onclick=async()=>{
      const v=formVals(), msg=$("#muMsg");
      if(!v.title){if(msg)msg.textContent="⚠ Pehle upar Title bharo";return}
      if(!v.platforms){if(msg)msg.textContent="⚠ Kam se kam ek platform chuno";return}
      b.disabled=true; if(msg)msg.textContent="⏳ Queue me daal raha hoon…";
      try{
        const r=await api("/api/library/post",{method:"POST",body:JSON.stringify(
          {source:b.dataset.source,ref:b.dataset.ref,...v})});
        showResults(r,msg);
      }catch(e){if(msg)msg.textContent="⚠ "+e.message; b.disabled=false}
    });
  }catch(e){el.innerHTML=`<p class="muted">⚠ Library load fail: ${esc(e.message)}</p>`}
}
async function labelAccountSelectors(){
  try{
    const accts=await api("/api/accounts");
    const fill=(id,keys)=>{const el=$(id); if(!el)return;
      el.innerHTML=keys.map((k,i)=>{const a=accts.find(x=>x.platform===k);
        const name=a&&a.status==="connected"&&a.account_name?a.account_name:"connected nahi";
        return `<option value="${k}">${i+1}: ${esc(name)}</option>`}).join("")};
    fill("#muYtAcct",["youtube","youtube2"]); fill("#muIgAcct",["instagram","instagram2"]);
  }catch(e){}
}
function bindUpload(){
  labelAccountSelectors();
  const btn=$("#muBtn"); if(!btn)return;
  btn.onclick=async()=>{
    const msg=$("#muMsg"), v=formVals(), f=$("#muFile")?.files[0];
    if(!f){msg.textContent="⚠ Pehle MP4 file chuno";return}
    if(!v.title){msg.textContent="⚠ Title bharo";return}
    if(!v.platforms){msg.textContent="⚠ Kam se kam ek platform chuno";return}
    const fd=new FormData();
    fd.append("file",f); fd.append("title",v.title); fd.append("description",v.description);
    fd.append("privacy",v.privacy); fd.append("platforms",v.platforms);
    fd.append("youtube_account",v.youtube_account); fd.append("instagram_account",v.instagram_account);
    const th=$("#muThumb")?.files[0]; if(th)fd.append("thumbnail",th);
    btn.disabled=true; msg.textContent="⏳ Upload ho raha hai…";
    try{
      const r=await fetch("/api/manual-upload",{method:"POST",body:fd});
      const d=await r.json().catch(()=>({}));
      if(!r.ok)throw new Error(d.detail||r.status);
      showResults(d,msg);
    }catch(e){msg.textContent="⚠ "+e.message}
    btn.disabled=false;
  };
  loadLibrary();
}
function acctCard(a){
  const names={youtube:"▶️ YouTube Channel 1",youtube2:"▶️ YouTube Channel 2 (naya)",
    instagram:"📸 Instagram Account 1",instagram2:"📸 Instagram Account 2 (naya)",drive:"☁️ Google Drive"};
  const start={youtube:"/api/oauth/youtube/start",youtube2:"/api/oauth/youtube/start?slot=2",
    instagram:"/api/oauth/instagram/start",instagram2:"/api/oauth/instagram/start?slot=2",
    drive:"/api/oauth/drive/start"};
  const on=a.status==="connected";
  return `<div class="card"><h3>${names[a.platform]||esc(a.platform)}</h3>
    <p>${on?"✅ Connected":"❌ Connected nahi"}${a.account_name?` — <b>${esc(a.account_name)}</b>`:""}</p>
    ${on?`<button class="btn ghost" data-disc="${a.platform}">Disconnect</button>`
        :`<a class="btn" href="${start[a.platform]}">Connect karo</a>`}</div>`;
}
function ytPanel(y){
  if(!y||y.error)return `<div class="card">⚠ YouTube data nahi mila: ${esc(y?y.error:"")}</div>`;
  if(!y.connected)return `<div class="card">YouTube connected nahi hai. Accounts me jaakar connect karo.</div>`;
  const sm=y.summary||{}, vids=y.videos||[];
  return `<div class="grid">${[["👁 Total views",fmtN(sm.total_views)],["👥 Subscribers",fmtN(sm.subscribers)],
    ["🎬 Videos",fmtN(sm.video_count)],["📊 Avg views/video",fmtN(sm.avg_views)]]
    .map(([k,v])=>`<div class="card"><div class="big">${v}</div><div class="muted">${k}</div></div>`).join("")}</div>
    <h2>🎬 Videos — views ranking</h2>
    <input id="ytSearch" placeholder="🔍 Video search karo (title likho)…" style="margin-bottom:10px">
    <div id="ytList">
    ${vids.length?vids.map((v,i)=>`<div class="card ytItem" data-title="${esc(v.title.toLowerCase())}" style="display:flex;gap:13px;align-items:center">
      ${v.thumbnail?`<img src="${esc(v.thumbnail)}" style="width:104px;border-radius:12px;flex-shrink:0">`:""}
      <div style="min-width:0"><b>#${i+1} ${esc(v.title)}</b>
      <p class="muted" style="margin:4px 0">👁 ${fmtN(v.views)} · 👍 ${fmtN(v.likes)} · 💬 ${fmtN(v.comments)}
      ${v.privacy?` · ${esc(v.privacy)}`:""}<br><a href="${esc(v.url)}" target="_blank">Video kholo ↗</a>
      <button class="btn ghost" data-ytdelete="${esc(v.id)}" data-title="${esc(v.title)}">🗑 Delete</button></p></div></div>`).join("")
      :`<div class="card">Abhi channel par koi video nahi hai.</div>`}</div>`;
}
function igPanel(g){
  if(!g||g.error)return `<div class="card">⚠ Instagram data nahi mila: ${esc(g?g.error:"")}</div>`;
  if(!g.connected)return `<div class="card">Instagram connected nahi hai. Accounts me jaakar connect karo.</div>`;
  const p=g.profile||{}, posts=g.posts||[];
  return `<div class="grid">${[["📸 Username","@"+(p.username||"")],["👥 Followers",fmtN(p.followers_count)],
    ["🎬 Posts",fmtN(p.media_count)],["➕ Following",fmtN(p.follows_count)]]
    .map(([k,v])=>`<div class="card"><div class="big">${esc(v)}</div><div class="muted">${k}</div></div>`).join("")}</div>
    <h2>🎬 Posts — likes ranking</h2>
    <input id="igSearch" placeholder="🔍 Post search karo (caption likho)…" style="margin-bottom:10px">
    <div id="igList">
    ${posts.length?posts.map((x,i)=>`<div class="card igItem" data-title="${esc((x.caption||"").toLowerCase())}"><b>#${i+1}</b> ${esc((x.caption||"").split("\n")[0].slice(0,90))}
      <p class="muted">❤️ ${fmtN(x.like_count)} · 💬 ${fmtN(x.comments_count)}
      ${x.permalink?`<br><a href="${esc(x.permalink)}" target="_blank">Post kholo ↗</a>`:""}
      <button class="btn ghost" data-igdelete="${esc(x.id)}">🗑 Delete</button></p></div>`).join("")
      :`<div class="card">Abhi koi post nahi hai.</div>`}</div>`;
}

async function render(){
  $("#pageTitle").textContent=NAV_LABELS[current]||current;
  document.querySelectorAll("#nav button").forEach(b=>b.classList.toggle("active",b.dataset.s===current));
  document.querySelectorAll("#bottomNav button").forEach(b=>b.classList.toggle("active",b.dataset.s===current));
  window.scrollTo(0,0);
  const c=$("#content"); c.innerHTML=`<div class="card">Loading…</div>`;
  try{
    if(current==="Overview"){
      const [d,pub]=await Promise.all([api("/api/overview"),api("/api/published").catch(()=>[])]);
      const acct=p=>(d.accounts||[]).find(a=>a.platform===p)||{platform:p,status:"disconnected"};
      c.innerHTML=`
        <div class="grid">
          <div class="card"><div class="big">${fmtN(d.videos_ready)}</div><div class="muted">📚 Library videos ready</div></div>
          <div class="card"><div class="big">${fmtN(d.scheduled)}</div><div class="muted">⏳ Queue me</div></div>
          <div class="card"><div class="big">${fmtN(d.published)}</div><div class="muted">✅ Published total</div></div>
        </div>
        <div class="grid">${acctCard(acct("youtube"))}${acctCard(acct("instagram"))}</div>
        ${UPLOAD_CARD}
        <h2>✅ Haal me published</h2>
        ${(pub||[]).length?pub.slice(0,10).map(x=>`<div class="card">${esc(x.platform)} —
          <a href="${esc(x.url)}" target="_blank">${esc(x.url)}</a>
          <span class="muted">${esc((x.published_at||"").slice(0,16).replace("T"," "))}</span></div>`).join("")
          :`<div class="card">Abhi kuch publish nahi hua.</div>`}`;
      bindUpload(); bindDisconnect();
    }
    else if(current==="Video Editor"){
      c.innerHTML=UPLOAD_CARD; bindUpload();
    }
    else if(current==="YouTube Dashboard"){
      const acct=localStorage.ytAcct||"youtube";
      c.innerHTML=`<div class="card"><label>Channel chuno</label><select id="ytAcctSel">
        <option value="youtube" ${acct==="youtube"?"selected":""}>Channel 1</option>
        <option value="youtube2" ${acct==="youtube2"?"selected":""}>Channel 2</option></select></div>`
        +ytPanel(await api("/api/analytics/youtube?account="+acct).catch(e=>({error:e.message})));
      $("#ytAcctSel").onchange=e=>{localStorage.ytAcct=e.target.value;render()};
      bindSearch("#ytSearch",".ytItem");
      c.querySelectorAll("[data-ytdelete]").forEach(b=>b.onclick=async()=>{
        if(!confirm("Delete karo?\n"+b.dataset.title))return;
        b.disabled=true;
        try{const r=await api("/api/youtube/delete-video",{method:"POST",
          body:JSON.stringify({key:acct,value:b.dataset.ytdelete})});
          alert(r.ok?"✅ Delete ho gayi":"⚠ Delete fail: "+(r.error||r.status)); render()}
        catch(e){alert("⚠ "+e.message); b.disabled=false}});
    }
    else if(current==="Instagram Dashboard"){
      const acct=localStorage.igAcct||"instagram";
      c.innerHTML=`<div class="card"><label>Account chuno</label><select id="igAcctSel">
        <option value="instagram" ${acct==="instagram"?"selected":""}>Account 1</option>
        <option value="instagram2" ${acct==="instagram2"?"selected":""}>Account 2</option></select></div>`
        +igPanel(await api("/api/instagram/analytics?account="+acct).catch(e=>({error:e.message})));
      $("#igAcctSel").onchange=e=>{localStorage.igAcct=e.target.value;render()};
      bindSearch("#igSearch",".igItem");
      c.querySelectorAll("[data-igdelete]").forEach(b=>b.onclick=async()=>{
        if(!confirm("Ye post delete karo?"))return;
        b.disabled=true;
        try{const r=await api("/api/instagram/delete-post",{method:"POST",
          body:JSON.stringify({key:acct,value:b.dataset.igdelete})});
          alert(r.ok?"✅ Delete ho gayi":"⚠ Delete fail: "+(r.error||"")+"\n"+(r.note||"")); render()}
        catch(e){alert("⚠ "+e.message); b.disabled=false}});
    }
    else if(current==="Automation Agent"){
      const [q,pub]=await Promise.all([api("/api/schedule").catch(()=>[]),api("/api/published").catch(()=>[])]);
      c.innerHTML=`<div class="card"><h3>🤖 Automatic posting</h3>
        <p class="muted">Queue har 30 second me khud chalti hai. Same video dobara post nahi hoti —
        file hash par lock hai. Ambiguous error par auto-retry band rehta hai.</p>
        <button class="btn" id="runQ">▶️ Queue abhi chalao</button> <span id="runQMsg" class="muted"></span></div>
        <h2>⏳ Queue / Schedule</h2>
        ${q.length?q.slice(0,30).map(x=>`<div class="card"><b>${esc(x.title)}</b>
          <span class="badge">${esc(x.platform)}</span> <span class="badge">${esc(x.status)}</span>
          <p class="muted">${esc((x.scheduled_at||"").slice(0,16).replace("T"," "))} · attempts ${x.attempts||0}
          ${x.last_error?`<br>⚠ ${esc(x.last_error)}`:""}</p>
          ${x.status==="ambiguous"?`<button class="btn ghost" data-resolve="${x.id}">🔍 Platform par check karo (repost nahi hoga)</button>`:""}
          </div>`).join(""):`<div class="card">Queue khaali hai.</div>`}
        <h2>✅ Published</h2>
        ${pub.length?pub.slice(0,20).map(x=>`<div class="card">${esc(x.platform)} —
          <a href="${esc(x.url)}" target="_blank">${esc(x.url)}</a></div>`).join("")
          :`<div class="card">Abhi kuch publish nahi hua.</div>`}`;
      const rq=$("#runQ"); if(rq)rq.onclick=async()=>{rq.disabled=true;
        const m=$("#runQMsg"); if(m)m.textContent="⏳ Chal raha hai…";
        try{await api("/api/publish/run-queue",{method:"POST"}); render()}
        catch(e){if(m)m.textContent="⚠ "+e.message; rq.disabled=false}};
      c.querySelectorAll("[data-resolve]").forEach(b=>b.onclick=async()=>{
        b.disabled=true;
        try{const r=await api("/api/publish/resolve/"+b.dataset.resolve,{method:"POST"});
          alert(r.url?("Mil gayi: "+r.url):(r.note||r.status)); render()}
        catch(e){alert("⚠ "+e.message); b.disabled=false}});
    }
    else if(current==="Account Connections"){
      const accts=await api("/api/accounts");
      const seen={}; (accts||[]).forEach(a=>{if(!seen[a.platform])seen[a.platform]=a});
      c.innerHTML=`<div class="grid">${["youtube","youtube2","instagram","instagram2","drive"]
        .map(p=>acctCard(seen[p]||{platform:p,status:"disconnected"})).join("")}</div>
        <div class="card"><p class="muted">Dusra channel/account jodne ke liye Channel 2 / Account 2 par Connect dabao
        aur login ke time naya wala account chuno. Purana account waise hi rahega.
        Upload ke time selector se chuno kis channel par jayegi.</p></div>`;
      bindDisconnect();
    }
  }catch(e){
    c.innerHTML=`<div class="card">⚠ ${esc(e.message)}<br>
      <button class="btn" onclick="render()">Dobara try karo</button></div>`;
  }
}
function bindSearch(inputSel,itemSel){
  const inp=$(inputSel); if(!inp)return;
  inp.oninput=()=>{const q=inp.value.trim().toLowerCase();
    document.querySelectorAll(itemSel).forEach(el=>{
      el.style.display=!q||el.dataset.title.includes(q)?"":"none"})};
}
function bindDisconnect(){
  document.querySelectorAll("[data-disc]").forEach(b=>b.onclick=async()=>{
    if(!confirm(b.dataset.disc+" disconnect karo?"))return;
    try{await api("/api/oauth/"+b.dataset.disc+"/disconnect",{method:"POST"}); render()}
    catch(e){alert("⚠ "+e.message)}});
}
window.render=render;
render();
