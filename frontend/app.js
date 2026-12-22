const $=s=>document.querySelector(s);
const api=async(u,o={})=>{const r=await fetch(u,{headers:{'Content-Type':'application/json'},...o});
  const d=await r.json().catch(()=>({})); if(!r.ok) throw new Error(d.detail||r.status); return d};
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const SECTIONS=["Overview","Video Editor","YouTube Dashboard","Instagram Dashboard","Automation Agent","Account Connections"];
const NAV_LABELS={"Overview":"🏠 Dashboard","YouTube Dashboard":"▶️ YouTube","Instagram Dashboard":"📸 Instagram",
"Overall Report":"📊 Overall Report","Viral Lab":"🔥 Viral Lab","AI Assistant":"🤖 Chatbot","Muse Admin":"🛠 Muse Admin","Account Connections":"🔗 Accounts",
"Documentary Studio":"🎬 Create Documentary","Voice Studio":"🎙 Voice Studio","Video Editor":"📚 Library / Upload","Thumbnail Studio":"🖼 Thumbnail Studio","SEO Studio":"🏷 SEO Studio",
"Viral Analysis":"📉 Viral Analysis","AI Command Center":"🧠 AI Command Center","Motion Plan":"🎞 Motion Plan","Timeline Editor":"🎬 Timeline Editor","Telegram Storage":"✈️ Telegram Storage","Automation Agent":"🤖 Automation / Schedule","Google AI Studio":"🌐 Google AI Video Studio","Usage Monitor":"💸 Usage Monitor"};
let current="Overview";
$("#nav").innerHTML=SECTIONS.map(s=>`<button data-s="${s}">${NAV_LABELS[s]||s}</button>`).join("");
$("#nav").onclick=e=>{if(e.target.dataset.s){current=e.target.dataset.s;render();
  $("#sidebar").classList.remove("open")}};
$("#menuBtn").onclick=()=>$("#sidebar").classList.toggle("open");
$("#themeBtn").onclick=()=>{const h=document.documentElement;
  h.dataset.theme=h.dataset.theme==="dark"?"light":"dark";localStorage.theme=h.dataset.theme};
if(localStorage.theme)document.documentElement.dataset.theme=localStorage.theme;
document.querySelectorAll("#bottomNav button").forEach(b=>b.onclick=()=>{current=b.dataset.s;render()});

const ideaCards=list=>list.length?`<div class="grid">${list.map(i=>`<div class="card">
  <span class="badge">${esc(i.platform)}</span> <span class="badge">${esc(i.category)}</span>
  <h3>${esc(i.title)}</h3><p class="muted">${esc(i.summary)}</p>
  ${i.source_url?`<a href="${esc(i.source_url)}" target="_blank">Source: ${esc(i.source_name)}</a>`:`<p class="muted">Source: ${esc(i.source_name)}</p>`}
  <button class="btn" onclick="makeScript('${esc(i.title).replace(/'/g,"\\'")}')">Make script</button></div>`).join("")}</div>`
  :`<div class="card">No ideas yet. Run AI Research first.</div>`;
window.makeScript=async t=>{current="Script Generator";render(t)};


const fmtN=n=>Number(n||0).toLocaleString("en-IN");
function ytPanel(y){
  if(!y||y.error) return `<div class="card">⚠ YouTube data nahi mila: ${esc(y?y.error:"")}</div>`;
  if(!y.connected) return `<div class="card">YouTube connected nahi hai. Account Connections me jaakar connect karo.</div>`;
  const sm=y.summary||{}, vids=y.videos||[];
  const medal=["🥇","🥈","🥉"];
  const row=(v,i,tag)=>`<div class="card" style="display:flex;gap:13px;align-items:center">
    ${v.thumbnail?`<img src="${esc(v.thumbnail)}" style="width:104px;border-radius:12px;flex-shrink:0">`:""}
    <div style="min-width:0"><b>${tag||medal[i]||("#"+(i+1))} ${esc(v.title)}</b>
    <p class="muted" style="margin:4px 0">👁 ${fmtN(v.views)} views · 👍 ${fmtN(v.likes)} · 💬 ${fmtN(v.comments)}
    ${v.privacy?` · ${esc(v.privacy)}`:""}<br><a href="${esc(v.url)}" target="_blank">Video kholo ↗</a></p></div></div>`;
  return `<div class="grid">
    ${[["👁 Total views",fmtN(sm.total_views)],["👥 Subscribers",fmtN(sm.subscribers)],
       ["🎬 Videos",fmtN(sm.video_count)],["📊 Avg views/video",fmtN(sm.avg_views)]]
       .map(([k,v])=>`<div class="card"><div class="big">${v}</div><div class="muted">${k}</div></div>`).join("")}
    </div>
    ${sm.best?`<h2>🏆 Sabse zyada rank karne wali</h2>${row(sm.best,0,"🏆")}`:""}
    ${sm.worst?`<h2>📉 Sabse kam chalne wali</h2>${row(sm.worst,0,"📉")}`:""}
    <h2>🎬 Saari videos - views ke hisaab se ranking</h2>
    ${vids.length?`<div style="display:flex;flex-direction:column;gap:11px">${vids.map((v,i)=>row(v,i)).join("")}</div>`
      :`<div class="card">Abhi channel par koi video nahi hai.</div>`}
    <p class="muted">Note: private videos par views lagbhag nahi aate. Google verification ke baad public hongi to asal ranking dikhegi.</p>`;
}


function jobPanel(data){
  const jobs=(data&&data.jobs)||[], w=(data&&data.worker)||{};
  const rows=jobs.slice(0,10).map(j=>`<div style="margin:9px 0">
    <b>${esc(j.topic||j.params?.topic_text||"Auto topic")}</b>
    <span class="badge">${esc(j.status)}</span> <span class="badge">${esc(j.stage)}</span>
    <span class="muted">job ${esc(j.id)} · ${esc((j.created_at||"").slice(0,16).replace("T"," "))}</span>
    <div style="background:rgba(127,127,127,.25);border-radius:99px;height:9px;margin:5px 0">
      <div style="width:${Math.min(100,j.progress||0)}%;height:9px;border-radius:99px;background:linear-gradient(90deg,#8b5cf6,#ec4899)"></div></div>
    <span class="muted">${j.progress||0}%${j.error?" · ⚠ "+esc(j.error):""}${j.cancel_requested?" · cancel manga gaya":""}</span>
    <div style="display:flex;gap:7px;margin-top:5px;flex-wrap:wrap">
    ${j.status==="running"?`<button class="btn ghost jobCancel" data-id="${esc(j.id)}" style="margin:0">⏹ Cancel</button>`:""}
    ${["failed","cancelled","done"].includes(j.status)?`<button class="btn ghost jobRetry" data-id="${esc(j.id)}" style="margin:0">🔁 Retry / dobara banao</button>`:""}
    </div></div>`).join("");
  return `<h2>🧵 Render Jobs</h2><div class="card">
    <p class="muted">Worker: ${esc(w.engine||"")} · FFmpeg ${w.ffmpeg?"✅":"❌"} · CPU ${w.cpu_cores??"—"}
    · RAM ${w.ram_mb?w.ram_mb+" MB":"—"} · disk free ${w.disk_free_mb??"—"} MB
    · abhi ${w.running?"⏳ chal raha hai":"idle"} · ek saath 1 render (free server)</p>
    ${rows||'<p class="muted">Abhi koi render job nahi. Documentary banao, job yahan progress ke saath dikhega.</p>'}
    <p id="jobMsg" class="muted"></p></div>`;
}
function bindJobs(){
  document.querySelectorAll(".jobCancel").forEach(b=>b.onclick=async()=>{
    b.disabled=true;const r=await api("/api/jobs/"+b.dataset.id+"/cancel",{method:"POST"}).catch(e=>({note:String(e)}));
    const m=document.querySelector("#jobMsg");if(m)m.textContent=r.note||"Cancel flag lag gaya";});
  document.querySelectorAll(".jobRetry").forEach(b=>b.onclick=async()=>{
    b.disabled=true;const r=await api("/api/jobs/"+b.dataset.id+"/retry",{method:"POST"}).catch(e=>({note:String(e)}));
    const m=document.querySelector("#jobMsg");if(m)m.textContent=r.note||"Retry shuru";
    setTimeout(render,1500);});
}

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
      <button class="btn" id="muBtn">🚀 Publish karo</button>
      <p id="muMsg" class="muted"></p>
    </div>
    <div class="card" id="libCard"><h3>📚 Library — Drive + Website videos</h3>
      <p class="muted">Upar title/description/privacy/platform bharo, phir kisi video par Post dabao. Post hone ke baad video library se delete ho jayegi.</p>
      <div id="libList"><p class="muted">⏳ Library load ho rahi hai…</p></div></div>
`;
async function render(prefill=""){
  $("#pageTitle").textContent=current;
  document.querySelectorAll("#nav button").forEach(b=>b.classList.toggle("active",b.dataset.s===current));
  document.querySelectorAll("#bottomNav button").forEach(b=>b.classList.toggle("active",b.dataset.s===current));
  window.scrollTo(0,0);
  const c=$("#content"); c.innerHTML=`<div class="card">Loading…</div>`;
  try{
  if(current==="Overview"){
    const [d,st,pub,doc,dash,jobData]=await Promise.all([api("/api/overview"),
      api("/api/autopilot/status").catch(()=>({})),
      api("/api/published").catch(()=>[]),
      api("/api/documentary/status").catch(()=>({})),api("/api/documentary/dashboard").catch(()=>({})),api("/api/jobs").catch(()=>({jobs:[]}))]);
    const docOn=doc.enabled===true;
    const nowIST=new Date(new Date().toLocaleString("en-US",{timeZone:"Asia/Kolkata"}));
    const slots=((doc.slots_ist&&doc.slots_ist.length)?doc.slots_ist:(st.times_ist||[])).slice().sort();
    const mins=nowIST.getHours()*60+nowIST.getMinutes();
    let next=slots.find(t=>{const[a,b]=t.split(":").map(Number);return a*60+b>mins});
    const nextLabel=next?`Aaj ${next} IST`:(slots.length?`Kal ${slots[0]} IST`:"—");
    const acct=p=>d.accounts.find(a=>a.platform===p)||{};
    const yt=acct("youtube"), ig=acct("instagram");
    const latest=(pub||[]).slice(0,6);
    c.innerHTML=`
    <div class="hero">
      <div class="hero-badge"><span class="pulse-dot ${docOn?"on":"off"}"></span>
        Documentary Automation ${docOn?"ON":"OFF"}</div>
      <h2 class="hero-title">🎬 The Blueprint Files</h2>
      <p class="muted">🌈 Rang-biranga motion-graphics animation, ladki ki engaging
      voice, background song + sound effects. Documentary yahi website banati hai
      aur YouTube + Instagram upload karti hai — roz 9, 1, 5, 9 baje IST.</p>
      <div class="hero-stats">
        <div><div class="big count" data-n="${slots.length||4}">0</div><div class="muted">videos / din</div></div>
        <div><div class="big">${esc(nextLabel)}</div><div class="muted">agla upload</div></div>
        <div><div class="big count" data-n="${d.published||0}">0</div><div class="muted">published</div></div>
      </div>
      <p class="muted">⏰ Slots IST: ${slots.map(esc).join(" · ")||"—"} ·
      🌐 ${st.language==="en"?"English":"Hindi"} · 🔓 YouTube ${esc(st.youtube_privacy||"")}</p>
    </div>

    <div class="grid" style="margin-top:16px">
      ${[["🎬 Generated total",dash.generated_total||0],["⏳ Processing",dash.processing?("1 · "+esc(dash.topic||"")):0],
         ["✅ Ready preview",dash.ready_preview?"Haan":"Nahi"],["📅 Scheduled",dash.scheduled||0],
         ["🚀 Published",dash.published||0],["⚠ Failed jobs",dash.failed||0],
         ["🤖 Automation",dash.automation_on?"ON":"OFF"],["💸 Aaj generated",(dash.usage||{}).today||0]]
        .map(([k,v])=>`<div class="card stat"><div class="big" style="font-size:27px">${v}</div><div class="muted">${k}</div></div>`).join("")}
    </div>
    <h2>🎬 Documentary Studio</h2>
    <div class="card">
      <p class="muted">Topic likho — research, script, colorful VOX-style animation
      (map, timeline, chart, infographic), English voice-over aur Hindi subtitles
      server khud banayega. Preview neeche Testing Video me dikhega.</p>
      <label>📌 Enter Topic (khaali chhodo to auto mystery topic)</label>
      <input id="studioTopic" placeholder="e.g. How the Panama Canal was built">
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">
        <div><label>⏱ Duration</label>
          <select id="studioDur"><option value="short">Short ~40s (9:16)</option>
          <option value="long">Long ~3 min (9:16)</option>
          <option value="doc5">Documentary ~5 min (16:9 1080p)</option>
          <option value="doc10">10 min (server cap ~8 min)</option>
          <option value="doc15">15 min (server cap ~8 min)</option>
          <option value="doc20">20 min (server cap ~8 min)</option>
          <option value="doc30">30 min (server cap ~8 min)</option></select></div>
        <div><label>🎙 Voice</label>
          <select id="studioVoice"><option value="aria">Aria (female)</option>
          <option value="jenny">Jenny (female)</option>
          <option value="sonia">Sonia (female, UK)</option>
          <option value="andrew">Andrew (male)</option></select></div>
      </div>
      <label>🎨 Animation Style</label>
      <select id="studioStyle"><option value="vox">VOX Explainer (map/chart/timeline)</option>
      <option value="cartoon">Cartoon Documentary (character + bade captions)</option>
      <option value="cinematic">Cinematic (light rays, glow, environment)</option>
      <option value="educational">Educational (diagram/graph)</option></select>
      <label style="display:flex;gap:8px;align-items:center">
        <input type="checkbox" id="studioHindi" checked style="width:auto;margin:0">
        🇮🇳 Hindi subtitles (English voice-over ke saath)</label>
      <label style="display:flex;gap:8px;align-items:center">
        <input type="checkbox" id="studioZero" ${doc.zero_token_mode?"checked":""} style="width:auto;margin:0">
        💸 ZERO WEBSITE TOKEN MODE (Gemini band, template+Wikipedia, sab free)</label>
      <p class="muted">⏱ Render time estimate: Short ~2-4 min · Long ~8-12 min · 5-8min documentary ~15-25 min (free server).
      <a href="/api/documentary/srt">⬇ Latest SRT subtitles download</a></p>
      <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px">
        <button class="btn" id="studioGen">🎬 Generate Documentary (preview)</button>
        <button class="btn" id="studioPub">🚀 Generate + Publish</button>
      </div>
      <p id="studioMsg" class="muted"></p>
      <p class="muted">📊 Generation usage: aaj <b>${(doc.usage||{}).today||0}</b> ·
        total <b>${(doc.usage||{}).total||0}</b> · Cost: free (server + edge-tts)${doc.gemini_configured?" · Gemini script/Hindi ON":" · Gemini key nahi — template script"}<br>
        ⏰ Schedule: roz ${slots.map(esc).join(" · ")} IST auto documentary ·
        ▶️ YouTube ${esc(yt.status||"")} · 📸 Instagram ${esc(ig.status||"")}<br>
        ℹ️ ${esc(doc.claude_note||"")}</p>
      ${(doc.history&&doc.history.length)?`<h3>🗂 Version History (purani versions safe)</h3>
      <div style="display:flex;flex-direction:column;gap:9px">${doc.history.slice(0,8).map(h=>`
        <div style="display:flex;gap:11px;align-items:center">
          ${h.thumb?`<img src="${esc(h.thumb)}" style="width:52px;border-radius:9px;flex-shrink:0">`:""}
          <div style="min-width:0"><b>${esc(h.topic||"")}</b>
          <p class="muted" style="margin:2px 0">${esc((h.at||"").slice(0,16).replace("T"," "))} ·
          ${esc(h.mode||"")} · ${Math.round(h.duration_sec||0)}s
          ${(h.published||[]).map(x=>x.url?`· <a href="${esc(x.url)}" target="_blank">link ↗</a>`:"").join("")}
          ${h.note?`<br>${esc(h.note)}`:""}</p></div></div>`).join("")}</div>`:""}
    </div>
    <h2>🧪 Testing Video</h2>
    ${UPLOAD_CARD}
    <div class="card">
      ${doc.preview&&doc.preview.url?`
      <video controls playsinline preload="metadata" poster="${esc(doc.preview.thumb||"")}?v=${encodeURIComponent(doc.preview.at||"")}"
        style="width:100%;max-width:340px;aspect-ratio:9/16;border-radius:16px;display:block;margin:0 auto;background:#0f172a"
        src="${esc(doc.preview.url)}?v=${encodeURIComponent(doc.preview.at||"")}"></video>
      <p style="text-align:center;margin:10px 0 2px"><b>${esc(doc.preview.topic||"")}</b></p>
      <p class="muted" style="text-align:center">Latest generated documentary — yahin play karke check karo</p>`
      :`<p class="muted">Abhi koi testing video nahi bani. Neeche wala button dabao,
        video yahi website me banegi aur yahin play hogi.</p>`}
      <div style="display:flex;gap:8px;flex-wrap:wrap;justify-content:center;margin-top:10px">
        <button class="btn" id="docTest">🧪 Testing video banao</button>
        <button class="btn" id="docUpload">🚀 Documentary banao + Upload karo</button>
      </div>
      <p id="docMsg" class="muted" style="text-align:center">${doc.running?
        "⏳ Documentary ban rahi hai… ("+esc(doc.topic||"")+")":
        doc.state==="failed"?"⚠ Last fail: "+esc(doc.last_error||""):
        doc.last_result&&doc.last_result.published&&doc.last_result.published.length?
        "✅ Last upload: "+doc.last_result.published.map(x=>esc(x.url||x.result||"")).join(" · "):""}</p>
    </div>
    ${jobPanel(jobData)}
    <h2>🔗 Accounts</h2>
    <div class="grid">
      <div class="card"><h3>▶️ YouTube</h3><p><span class="pulse-dot ${yt.status==="connected"?"on":"off"}"></span>
        <b>${esc(yt.account_name||"Not connected")}</b> · ${esc(yt.status||"")}</p></div>
      <div class="card"><h3>📸 Instagram</h3><p><span class="pulse-dot ${ig.status==="connected"?"on":"off"}"></span>
        <b>${esc(ig.account_name||"Not connected")}</b> · ${esc(ig.status||"")}</p></div>
    </div>
    <h2>🎛️ Quick control</h2>
    <div class="card">
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <button class="btn" id="qToggle">${docOn?"⏸ Documentary automation band karo":"▶ Documentary automation chalu karo"}</button>
        <button class="btn ghost" onclick="current='Muse Admin';render()">🛠 Admin Control</button>
        <button class="btn ghost" onclick="current='AI Assistant';render()">🤖 Chatbot se bolo</button>
      </div><p id="qMsg" class="muted"></p>
    </div>
    <h2>🆕 Latest published</h2>
    ${latest.length?`<div style="display:flex;flex-direction:column;gap:11px">${latest.map(x=>
      `<div class="card"><span class="badge">${esc(x.platform)}</span>
       <p style="margin:6px 0"><a href="${esc(x.url)}" target="_blank">${esc(x.url)}</a></p>
       <p class="muted">${esc((x.published_at||"").slice(0,16).replace("T"," "))}</p></div>`).join("")}</div>`
      :`<div class="card">Abhi kuch publish nahi hua. Agla slot: ${esc(nextLabel)}</div>`}
    <h2>▶️ YouTube performance</h2><div id="ytPerf"><div class="card">YouTube data load ho raha hai…</div></div>`;
    document.querySelectorAll(".count").forEach(el=>{
      const target=+el.dataset.n||0;let v=0;const step=Math.max(1,Math.ceil(target/24));
      const tick=()=>{v=Math.min(target,v+step);el.textContent=v;if(v<target)requestAnimationFrame(tick)};
      requestAnimationFrame(tick)});
    const qt=$("#qToggle");
    if(qt)qt.onclick=async()=>{qt.disabled=true;
      await api("/api/settings",{method:"POST",body:JSON.stringify(
        {key:"documentary_automation",value:docOn?"0":"1"})});
      $("#qMsg").textContent=docOn?"⏸ Documentary automation band ho gayi.":"▶ Documentary automation chalu ho gayi!";
      setTimeout(render,700)};
    const docRun=async(mode,btn)=>{btn.disabled=true;
      $("#docMsg").textContent="⏳ Documentary server par ban rahi hai… 2-4 minute lag sakte hain, page yahin rakho.";
      const payload={mode,
        topic:($("#studioTopic")||{}).value||"",
        duration:($("#studioDur")||{}).value||"short",
        voice:($("#studioVoice")||{}).value||"aria",
        hindi_subtitles:($("#studioHindi")||{}).checked!==false,
        style:($("#studioStyle")||{}).value||"vox"};
      const zeroEl=$("#studioZero");
      if(zeroEl)await api("/api/settings",{method:"POST",body:JSON.stringify(
        {key:"zero_token_mode",value:zeroEl.checked?"1":"0"})}).catch(()=>{});
      const sm=$("#studioMsg"); if(sm)sm.textContent="⏳ Server par ban rahi hai…";
      try{const r=await api("/api/documentary/run",{method:"POST",
        body:JSON.stringify(payload)});
        if(r.error){$("#docMsg").textContent="⚠ "+r.error;btn.disabled=false;return}
      }catch(e){$("#docMsg").textContent="⚠ "+e.message;btn.disabled=false;return}
      const poll=setInterval(async()=>{
        const s=await api("/api/documentary/status").catch(()=>null);
        if(!s)return;
        if(s.running){$("#docMsg").textContent="⏳ Ban rahi hai… "+(s.topic||"");return}
        clearInterval(poll);render()},6000)};
    const dt=$("#docTest"),du=$("#docUpload");
    if(dt)dt.onclick=()=>docRun("test",dt);
    if(du)du.onclick=()=>docRun("publish",du);
    const sg=$("#studioGen"),sp=$("#studioPub");
    if(sg)sg.onclick=()=>docRun("test",sg);
    if(sp)sp.onclick=()=>docRun("publish",sp);
    bindJobs();
    if(doc.running){const poll=setInterval(async()=>{
      const s=await api("/api/documentary/status").catch(()=>null);
      if(s&&!s.running){clearInterval(poll);if(current==="Overview")render()}},8000)}
    api("/api/analytics/youtube").then(y=>{const el=$("#ytPerf");if(el)el.innerHTML=ytPanel(y)})
      .catch(e=>{const el=$("#ytPerf");if(el)el.innerHTML=`<div class="card">⚠ ${esc(e.message)}</div>`})}

  else if(current==="Documentary Studio"){current="Overview";render()}

  else if(current==="Voice Studio"){
    const cat=await api("/api/voice/catalog").catch(()=>({voices:[],settings:{}}));
    const ss=cat.settings||{};
    c.innerHTML=`<div class="hero"><h2 class="hero-title">🎙 Voice Studio</h2>
    <p class="muted">Har voice ka ▶ PLAY dabao — asal awaaz sunegi, fake nahi.
    Provider: ${esc(cat.provider||"edge-tts")}. ${esc(cat.limits||"")}</p></div>
    <div class="card"><h3>🎛 Narration controls</h3>
      <label>Bolne ki style</label>
      <select id="vsStyle">${Object.keys(cat.narration_styles||{}).map(k=>
        `<option value="${k}" ${ss.narration_style===k?"selected":""}>${k}</option>`).join("")}</select>
      <label>Speed (rate %): <b id="vsRateV">${ss.voice_rate??-5}</b></label>
      <input type="range" id="vsRate" min="-30" max="30" value="${ss.voice_rate??-5}">
      <label>Pitch (Hz): <b id="vsPitchV">${ss.voice_pitch??2}</b></label>
      <input type="range" id="vsPitch" min="-15" max="15" value="${ss.voice_pitch??2}">
      <label>Preview line</label>
      <input id="vsText" value="In February 1959, nine hikers ran into the snow. Barefoot. Nobody knows why.">
      <button class="btn" id="vsSave">💾 Controls save karo</button>
      <p id="vsMsg" class="muted"></p></div>
    <div class="grid">${(cat.voices||[]).map(v=>`<div class="card">
      <h3>${esc(v.name)} ${ss.default_voice===v.id?"✅ default":""}</h3>
      <p class="muted">${esc(v.language)} · ${esc(v.accent)} · ${esc(v.gender)}<br>${esc(v.style)}</p>
      <button class="btn" data-play="${esc(v.voice)}">▶ PLAY suno</button>
      <button class="btn ghost" data-default="${esc(v.id)}">Default banao</button>
      <audio controls preload="none" style="width:100%;margin-top:8px;display:none"></audio>
    </div>`).join("")}</div>`;
    const styles=cat.narration_styles||{};
    $("#vsStyle").onchange=e=>{const st=styles[e.target.value];if(!st)return;
      $("#vsRate").value=st.rate;$("#vsPitch").value=st.pitch;
      $("#vsRateV").textContent=st.rate;$("#vsPitchV").textContent=st.pitch};
    $("#vsRate").oninput=e=>$("#vsRateV").textContent=e.target.value;
    $("#vsPitch").oninput=e=>$("#vsPitchV").textContent=e.target.value;
    $("#vsSave").onclick=async()=>{
      for(const [k,v] of [["narration_style",$("#vsStyle").value],
        ["voice_rate",$("#vsRate").value],["voice_pitch",$("#vsPitch").value]])
        await api("/api/settings",{method:"POST",body:JSON.stringify({key:k,value:String(v)})});
      $("#vsMsg").textContent="✅ Save ho gaya — agli documentary me yahi speed/pitch lagegi."};
    c.querySelectorAll("[data-play]").forEach(b=>b.onclick=async()=>{
      const audio=b.parentElement.querySelector("audio");
      b.textContent="⏳ Awaaz ban rahi hai…";b.disabled=true;
      try{const r=await api("/api/voice/preview",{method:"POST",body:JSON.stringify(
        {text:$("#vsText").value,language:b.dataset.play,
         rate:+$("#vsRate").value,pitch:+$("#vsPitch").value})});
        if(!r.ok)throw new Error("voice preview fail — server par edge-tts check karo");
        audio.src=r.file+"?t="+Date.now();audio.style.display="block";await audio.play();
        b.textContent="▶ PLAY suno";
      }catch(e){b.textContent="⚠ "+e.message}
      b.disabled=false});
    c.querySelectorAll("[data-default]").forEach(b=>b.onclick=async()=>{
      await api("/api/settings",{method:"POST",body:JSON.stringify(
        {key:"documentary_voice",value:b.dataset.default})});render()});
  }
  else if(current==="Video Editor"){
    const [doc,sb]=await Promise.all([api("/api/documentary/status").catch(()=>({})),
      api("/api/documentary/storyboard").catch(()=>({scenes:[]}))]);
    const ss=doc.studio_settings||{};
    c.innerHTML=`<div class="hero"><h2 class="hero-title">✂️ Video Editor / Library</h2>
    <p class="muted">Latest documentary yahin dekho, settings badal kar naya version banao.
    Purani versions history me safe rehti hain. Automation band nahi hoti.</p></div>
    ${UPLOAD_CARD}
    <div class="card">
      ${doc.preview&&doc.preview.url?`<video controls playsinline preload="metadata"
        poster="${esc(doc.preview.thumb||"")}?v=${encodeURIComponent(doc.preview.at||"")}" src="${esc(doc.preview.url)}?v=${encodeURIComponent(doc.preview.at||"")}"
        style="width:100%;max-width:340px;aspect-ratio:9/16;border-radius:16px;display:block;margin:0 auto;background:#0f172a"></video>
        <p style="text-align:center"><b>${esc(doc.preview.topic||"")}</b></p>`
        :`<p class="muted">${esc((doc.preview&&doc.preview.message)||"Abhi preview nahi hai — pehle documentary banao. History neeche hai.")}</p>`}
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">
        <div><label>🎙 Voice</label><select id="edVoice">
          ${(doc.voices||[]).map(v=>`<option value="${esc(v.id)}" ${ss.default_voice===v.id?"selected":""}>${esc(v.name)} (${esc(v.accent)})</option>`).join("")}
        </select></div>
        <div><label>🎨 Style</label><select id="edStyle">
          ${(doc.styles||[]).map(v=>`<option value="${esc(v.id)}">${esc(v.label)}</option>`).join("")}
        </select></div>
      </div>
      <label>🔊 Voice volume: <b id="edVv">${ss.vol_voice??1}</b></label>
      <input type="range" id="edVolVoice" min="0" max="1.5" step="0.05" value="${ss.vol_voice??1}">
      <label>🎵 Music volume: <b id="edVm">${ss.vol_music??0.55}</b></label>
      <input type="range" id="edVolMusic" min="0" max="1" step="0.05" value="${ss.vol_music??0.55}">
      <label>💥 Sound effects volume: <b id="edVs">${ss.vol_sfx??0.35}</b></label>
      <input type="range" id="edVolSfx" min="0" max="1" step="0.05" value="${ss.vol_sfx??0.35}">
      <label>🇮🇳 Subtitle size: <b id="edSub">${ss.subtitle_size??27}</b></label>
      <input type="range" id="edSubSize" min="20" max="40" step="1" value="${ss.subtitle_size??27}">
      <label>Subtitle position</label>
      <select id="edSubPos"><option value="bottom" ${ss.subtitle_position!=="top"?"selected":""}>Neeche (bottom)</option>
      <option value="top" ${ss.subtitle_position==="top"?"selected":""}>Upar (top)</option></select>
      <button class="btn" id="edRegen">🔁 Naya version banao (preview)</button>
      <p id="edMsg" class="muted"></p>
      <label>🤖 Assistant ko bolo (Hindi/English)</label>
      <input id="edCmd" placeholder="e.g. cinematic karo / voice badlo / music kam karo">
      <button class="btn ghost" id="edCmdBtn">Command chalao</button>
    </div>
    <h2>🎞 Storyboard — ${esc(sb.topic||"")}</h2>
    <div class="card" style="overflow:auto">${(sb.scenes||[]).length?
      `<table style="width:100%;border-collapse:collapse;font-size:13.5px">
       <tr><th align="left">#</th><th align="left">Narration</th><th align="left">Visual</th>
       <th align="left">Camera</th><th align="left">SFX</th><th align="left">Time</th></tr>
       ${sb.scenes.map(x=>`<tr style="border-top:1px solid var(--line)">
         <td>${x.scene}</td><td>${esc(x.narration)}</td><td>${esc(x.visual)}</td>
         <td>${esc(x.camera)}</td><td>${esc(x.sfx)}</td><td>${x.duration_sec}s</td></tr>`).join("")}
       </table>`:`<p class="muted">${esc(sb.note||"Storyboard abhi nahi bana.")}</p>`}
    </div>
    <h2>🗂 Video Library / History</h2>
    <div style="display:flex;flex-direction:column;gap:9px">${(doc.history||[]).map(h=>`
      <div class="card" style="display:flex;gap:11px;align-items:center">
        ${h.thumb?`<img src="${esc(h.thumb)}" style="width:52px;border-radius:9px">`:""}
        <div><b>${esc(h.topic||"")}</b><p class="muted" style="margin:2px 0">
        ${esc((h.at||"").slice(0,16).replace("T"," "))} · ${esc(h.mode||"")} · ${Math.round(h.duration_sec||0)}s
        ${(h.published||[]).map(x=>x.url?`· <a href="${esc(x.url)}" target="_blank">link ↗</a>`:"").join("")}</p></div>
      </div>`).join("")||`<div class="card">Abhi koi video nahi bani.</div>`}</div>`;
    const muB=$("#muBtn"); if(muB)muB.onclick=async()=>{
      const f=$("#muFile").files[0], msg=$("#muMsg");
      if(!f){msg.textContent="⚠ Pehle MP4 file chuno";return}
      if(!$("#muTitle").value.trim()){msg.textContent="⚠ Title likho";return}
      const plats=[]; if($("#muYt").checked)plats.push("youtube"); if($("#muIg").checked)plats.push("instagram");
      if(!plats.length){msg.textContent="⚠ Ek platform chuno";return}
      const fd=new FormData();
      fd.append("file",f); fd.append("title",$("#muTitle").value.trim());
      fd.append("description",$("#muDesc").value); fd.append("privacy",$("#muPrivacy").value);
      fd.append("platforms",plats.join(","));
      const th=$("#muThumb").files[0]; if(th)fd.append("thumbnail",th);
      $("#muBtn").disabled=true; msg.textContent="⏳ Upload + publish ho raha hai, page band mat karo…";
      try{
        const r=await fetch("/api/manual-upload",{method:"POST",body:fd});
        const d=await r.json().catch(()=>({}));
        if(!r.ok) throw new Error(d.detail||r.status);
        msg.innerHTML=d.results.map(x=>x.url
          ?`✅ ${esc(x.platform)}: <a href="${esc(x.url)}" target="_blank">${esc(x.url)}</a>`
          :`⚠ ${esc(x.platform)}: ${esc(x.status||"")} ${esc(x.error||"")}`).join("<br>");
      }catch(e){msg.textContent="⚠ "+e.message}
      $("#muBtn").disabled=false};
    (async()=>{const el=$("#libList"); if(!el)return;
      try{const lib=await api("/api/library");
        let h="";
        if(!lib.drive_connected) h+=`<p class="muted">⚠ Google Drive connected nahi hai. <a href="/api/oauth/drive/start">Drive connect karo</a> — phir Drive ki videos yahan dikhengi.</p>`;
        else if(lib.drive_error) h+=`<p class="muted">⚠ Drive: ${esc(lib.drive_error)}</p>`;
        const row=(src,ref,name,meta)=>`<div style="display:flex;gap:10px;align-items:center;justify-content:space-between;border-top:1px solid var(--line);padding:8px 0">
          <div><b>${esc(name)}</b><p class="muted" style="margin:2px 0">${esc(meta)}</p></div>
          <button class="btn" data-libpost="${src}:${esc(ref)}" data-name="${esc(name)}">🚀 Post</button></div>`;
        h+=(lib.drive||[]).map(f=>row("drive",f.id,f.name,`Google Drive · ${f.size_mb||"?"} MB`)).join("");
        h+=(lib.local||[]).map(v=>row("local",v.id,v.title||("Video "+v.id),"Website library")).join("");
        el.innerHTML=h||`<p class="muted">Library khaali hai. Drive me video daalo ya upar se MP4 upload karo.</p>`;
        el.querySelectorAll("[data-libpost]").forEach(b=>b.onclick=async()=>{
          const [src,ref]=b.dataset.libpost.split(/:(.+)/);
          const title=$("#muTitle").value.trim()||b.dataset.name.replace(/\.mp4$/i,"");
          const plats=[]; if($("#muYt").checked)plats.push("youtube"); if($("#muIg").checked)plats.push("instagram");
          b.disabled=true; b.textContent="⏳ Posting…";
          try{const d=await api("/api/library/post",{method:"POST",body:JSON.stringify(
            {source:src,ref,title,description:$("#muDesc").value,privacy:$("#muPrivacy").value,platforms:plats.join(",")})});
            $("#muMsg").innerHTML=d.results.map(x=>x.url?`✅ ${esc(x.platform)}: <a href="${esc(x.url)}" target="_blank">${esc(x.url)}</a>`:`⚠ ${esc(x.platform)}: ${esc(x.error||x.status||"")}`).join("<br>")
              +(d.deleted_from_library?"<br>🗑 Library se delete ho gayi.":"");
            setTimeout(render,1500);
          }catch(e){$("#muMsg").textContent="⚠ "+e.message; b.disabled=false; b.textContent="🚀 Post"}});
      }catch(e){el.innerHTML=`<p class="muted">⚠ Library load fail: ${esc(e.message)}</p>`}})();
    const bind=(id,out)=>{const el=$(id);if(el)el.oninput=e=>$(out).textContent=e.target.value};
    bind("#edVolVoice","#edVv");bind("#edVolMusic","#edVm");bind("#edVolSfx","#edVs");bind("#edSubSize","#edSub");
    const saveSettings=async()=>{
      for(const [k,v] of [["vol_voice",$("#edVolVoice").value],["vol_music",$("#edVolMusic").value],
        ["vol_sfx",$("#edVolSfx").value],["subtitle_size",$("#edSubSize").value],
        ["subtitle_position",$("#edSubPos").value],["documentary_voice",$("#edVoice").value]])
        await api("/api/settings",{method:"POST",body:JSON.stringify({key:k,value:String(v)})})};
    $("#edRegen").onclick=async()=>{await saveSettings();
      $("#edMsg").textContent="⏳ Naya version server par ban raha hai…";
      const r=await api("/api/documentary/run",{method:"POST",body:JSON.stringify(
        {mode:"test",topic:"__last__",voice:$("#edVoice").value,style:$("#edStyle").value,
         hindi_subtitles:true,duration:"short"})}).catch(e=>({error:e.message}));
      $("#edMsg").textContent=r.error?("⚠ "+r.error):"✅ Ban raha hai — kuch minute me yahi preview update hoga."};
    $("#edCmdBtn").onclick=async()=>{
      const cmd=$("#edCmd").value.toLowerCase();
      if(cmd.includes("cinematic"))$("#edStyle").value="cinematic";
      else if(cmd.includes("cartoon"))$("#edStyle").value="cartoon";
      else if(cmd.includes("vox"))$("#edStyle").value="vox";
      if(cmd.includes("music")&&(cmd.includes("kam")||cmd.includes("less"))){
        $("#edVolMusic").value=0.25;$("#edVm").textContent="0.25"}
      if(cmd.includes("voice")||cmd.includes("awaaz")){
        $("#edMsg").textContent="🎙 Voice Studio me jaakar voice suno aur default chuno, phir yahan regenerate karo.";return}
      $("#edRegen").click()};
  }
  else if(current==="Thumbnail Studio"){
    const doc=await api("/api/documentary/status").catch(()=>({}));
    const th=doc.thumbnails||{};
    c.innerHTML=`<div class="hero"><h2 class="hero-title">🖼 Thumbnail Studio</h2>
    <p class="muted">1280×720, 3 variations. Ek select karo — agli YouTube upload par wahi
    thumbnail official API se lagega (unverified app par YouTube mana kar sakta hai, status sach dikhega).</p></div>
    <div class="card"><label>Thumbnail title</label>
    <input id="thTitle" value="${esc(th.title||"")}" placeholder="e.g. The Ship With Nobody On Board">
    <button class="btn" id="thGen">🖼 3 variations banao / regenerate</button>
    <p id="thMsg" class="muted"></p></div>
    ${(th.files||[]).length?`<div class="grid">${th.files.map((f,i)=>`<div class="card">
      <img src="${esc(f)}?t=${Date.now()}" style="width:100%;border-radius:12px">
      <p><b>Variation ${i+1}</b> ${th.selected===i?"✅ selected":""}</p>
      <button class="btn" data-sel="${i}">Select karo</button>
      <a class="btn ghost" href="${esc(f)}" download>Download</a></div>`).join("")}</div>`
      :`<div class="card">Abhi thumbnail nahi bana. Upar title likh kar banao, ya documentary generate karo — thumbnail khud ban jayega.</div>`}`;
    $("#thGen").onclick=async()=>{$("#thMsg").textContent="⏳ Bana raha hoon…";
      await api("/api/documentary/thumbnails",{method:"POST",body:JSON.stringify({title:$("#thTitle").value})});
      render()};
    c.querySelectorAll("[data-sel]").forEach(b=>b.onclick=async()=>{
      await api("/api/documentary/thumbnails",{method:"POST",body:JSON.stringify({selected:+b.dataset.sel})});
      render()});
  }
  else if(current==="SEO Studio"){
    const pack=await api("/api/documentary/seo").catch(()=>({empty:true}));
    const field=(label,id,val)=>`<label>${label}</label>
      <textarea id="${id}" rows="${String(val||"").length>180?6:2}">${esc(val||"")}</textarea>
      <button class="btn ghost" data-copy="${id}">📋 Copy</button>`;
    c.innerHTML=`<div class="hero"><h2 class="hero-title">🏷 YouTube SEO Studio</h2>
    <p class="muted">Latest documentary ka SEO pack — publish me yahi use hota hai.</p></div>
    <div class="card"><label>Topic se naya SEO pack banao</label>
    <input id="seoTopic" placeholder="e.g. Dyatlov Pass mystery">
    <button class="btn" id="seoGen">🏷 SEO banao</button><p id="seoMsg" class="muted"></p></div>
    ${pack.empty?`<div class="card">${esc(pack.note||"")}</div>`
      :`<div class="card">${field("Title","seoTitle",pack.title)}
        ${field("Description (chapters + sources ke saath)","seoDesc",pack.description)}
        ${field("Hashtags","seoHash",pack.hashtags)}
        ${field("Tags","seoTags",pack.tags)}
        ${field("Pinned comment suggestion","seoPin",pack.pinned_comment)}
        <p class="muted">⏱ Chapters: ${(pack.chapters||[]).map(esc).join(" · ")}<br>
        📚 Sources: ${(pack.sources||[]).map(esc).join("; ")}${pack.note?`<br>${esc(pack.note)}`:""}</p>
        <a class="btn" href="/api/documentary/srt">⬇ SRT subtitles download</a></div>`}`;
    c.querySelectorAll("[data-copy]").forEach(b=>b.onclick=()=>{
      navigator.clipboard&&navigator.clipboard.writeText($("#"+b.dataset.copy).value);
      b.textContent="✅ Copied"});
    $("#seoGen").onclick=async()=>{$("#seoMsg").textContent="⏳ Bana raha hoon…";
      await api("/api/documentary/seo",{method:"POST",body:JSON.stringify({title:$("#seoTopic").value})});
      render()};
  }
  else if(current==="Viral Analysis"){
    c.innerHTML=`<div class="card">⏳ Asli analytics se analysis ho raha hai…</div>`;
    const v=await api("/api/documentary/viral-analysis").catch(e=>({error:String(e)}));
    if(v.error){c.innerHTML=`<div class="card">⚠ ${esc(v.error)}</div>`}
    else c.innerHTML=`<div class="hero"><h2 class="hero-title">📉 WHY IS MY VIDEO NOT GOING VIRAL?</h2>
    <p class="muted">Asli YouTube/Instagram data par diagnosis. Viral hone ki guarantee koi nahi de sakta.</p></div>
    <div class="card"><p class="muted">⚠ ${esc(v.unavailable||"")}</p>
    <p>▶️ YouTube ${v.youtube_connected?"connected":"not connected"} · 📸 Instagram ${v.instagram_connected?"connected":"not connected"}
    ${v.summary?`· 👁 total ${fmtN(v.summary.total_views)} views · avg ${fmtN(v.summary.avg_views)}/video · 👥 ${fmtN(v.summary.subscribers)} subs`:""}</p></div>
    <h2>🔍 Problems mili</h2>
    ${(v.issues||[]).length?v.issues.map(x=>`<div class="card"><b>${esc(x.issue)}</b>
      <p class="muted">Saboot: ${esc(x.evidence)}<br>Hal: ${esc(x.solution)}</p></div>`).join("")
      :`<div class="card">Koi badi problem nahi mili data me.</div>`}
    <h2>🎬 Video-by-video diagnosis</h2>
    ${(v.videos||[]).length?`<div style="display:flex;flex-direction:column;gap:11px">${v.videos.map(x=>
      `<div class="card"><b>${esc(x.title||"")}</b>
       <p class="muted">👁 ${fmtN(x.views)} · 👍 ${fmtN(x.likes)} · 💬 ${fmtN(x.comments)} · ${esc(x.privacy||"")}
       ${x.url?`· <a href="${esc(x.url)}" target="_blank">kholo ↗</a>`:""}</p>
       ${(x.problems||[]).map(p=>`<p style="margin:3px 0">• ${esc(p)}</p>`).join("")}</div>`).join("")}</div>`
      :`<div class="card">Abhi video data nahi hai.</div>`}
    <h2>🚀 Viral Improvement Suggestions</h2>
    <div class="card"><p><b>Better title (${esc((v.alt||{}).source||"")}):</b> ${esc((v.alt||{}).title||"")}<br>
    <b>Better hook:</b> ${esc((v.alt||{}).hook||"")}</p>
    ${(v.suggestions||[]).map(x=>`<p style="margin:4px 0">• ${esc(x)}</p>`).join("")}</div>`;
  }
  else if(current==="Automation Agent"){
    const a=await api("/api/documentary/agent").catch(e=>({error:String(e)}));
    const jobData=await api("/api/jobs").catch(()=>({jobs:[]}));
    if(a.error){c.innerHTML=`<div class="card">⚠ ${esc(a.error)}</div>`}
    else{const d=a.documentary||{}, st=a.settings||{};
    const chk=(id,label,on)=>`<label style="display:flex;gap:8px;align-items:center">
      <input type="checkbox" id="${id}" ${on?"checked":""} style="width:auto;margin:0"> ${label}</label>`;
    c.innerHTML=`<div class="hero"><div class="hero-badge"><span class="pulse-dot ${d.enabled?"on":"off"}"></span>
      Automation Agent ${d.enabled?"ON":"OFF"}</div>
      <h2 class="hero-title">🤖 Automation Agent</h2>
      <p class="muted">${esc(d.hosting_note||"")} Slots IST: ${(d.slots_ist||[]).map(esc).join(" · ")}</p></div>
    <div class="card"><h3>🎛️ Controls</h3>
      ${chk("agOn","Automation ON (pause karne ke liye OFF karo)",d.enabled)}
      ${chk("agManual","Manual approval mode (preview bane, publish tumhare haath)",st.manual_approval==="1")}
      ${chk("agZero","ZERO WEBSITE TOKEN MODE (Gemini band, sab free)",st.zero_token_mode==="1")}
      <label>Daily production limit (videos/din)</label>
      <input id="agLimit" type="number" min="1" max="12" value="${esc(st.documentary_daily_limit||"4")}">
      <label>YouTube privacy</label>
      <select id="agPriv">${["public","unlisted","private"].map(x=>
        `<option ${st.youtube_privacy===x?"selected":""}>${x}</option>`).join("")}</select>
      <button class="btn" id="agSave">💾 Save karo</button><p id="agMsg" class="muted"></p>
      <p class="muted">📊 Aaj bani: ${(d.usage||{}).today||0} · total ${(d.usage||{}).total||0} ·
      State: ${esc(d.state||"idle")} ${d.topic?"· "+esc(d.topic):""}</p></div>
    <div class="card"><h3>🧩 Sections grouping</h3><p class="muted">${esc(a.grouping_note||"")}</p></div>
    ${jobPanel(jobData)}
    <h2>📋 Task history</h2>
    ${(a.task_history||[]).length?`<div class="card">${a.task_history.map(l=>
      `<p class="muted">[${esc((l.created_at||"").slice(0,16).replace("T"," "))}] <b>${esc(l.task)}</b> (${esc(l.level)}): ${esc(l.message)}</p>`).join("")}</div>`
      :`<div class="card">Abhi koi task history nahi.</div>`}
    <h2>📤 Publishing queue / retry</h2>
    ${(a.queue||[]).length?`<div style="display:flex;flex-direction:column;gap:9px">${a.queue.map(q=>
      `<div class="card"><span class="badge">${esc(q.platform)}</span> <span class="badge">${esc(q.status)}</span>
       <b>${esc(q.title||"")}</b><p class="muted">attempts ${fmtN(q.attempts)}${q.last_error?" · ⚠ "+esc(q.last_error):""}</p></div>`).join("")}</div>`
      :`<div class="card">Queue khaali hai.</div>`}
    <button class="btn" id="agRetry">🔁 Failed uploads retry karo</button><p id="agRetryMsg" class="muted"></p>`;
    $("#agSave").onclick=async()=>{
      const set=(k,v)=>api("/api/settings",{method:"POST",body:JSON.stringify({key:k,value:v})});
      await set("documentary_automation",$("#agOn").checked?"1":"0");
      await set("manual_approval",$("#agManual").checked?"1":"0");
      await set("zero_token_mode",$("#agZero").checked?"1":"0");
      await set("documentary_daily_limit",String(Math.max(1,+$("#agLimit").value||4)));
      await set("youtube_privacy",$("#agPriv").value);
      $("#agMsg").textContent="✅ Save ho gaya.";setTimeout(render,700)};
    bindJobs();
    $("#agRetry").onclick=async()=>{$("#agRetryMsg").textContent="⏳ Retry ho raha hai…";
      const r=await api("/api/publish/run-queue",{method:"POST"});
      $("#agRetryMsg").textContent="Result: "+JSON.stringify(r).slice(0,300)};
    }
  }

  else if(current==="AI Command Center"){
    const h=await api("/api/command-center/history").catch(()=>({history:[],examples:[]}));
    c.innerHTML=`<div class="hero"><h2 class="hero-title">🧠 AI Command Center</h2>
    <p class="muted">Hindi / English / Hinglish command do — asal action hoga, sirf salah nahi.
    Publish ke liye confirm lagega.</p></div>
    <div class="card"><label>⌨ Command</label>
    <input id="ccIn" placeholder="e.g. documentary banao: Dyatlov Pass / cinematic karo / queue dikhao">
    <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px">
    ${(h.examples||[]).map(e=>`<button class="btn ghost ccEx" data-x="${esc(e)}" style="margin:0">${esc(e)}</button>`).join("")}</div>
    <button class="btn" id="ccRun" style="margin-top:10px">▶ Command chalao</button>
    <p id="ccMsg" class="muted"></p><pre id="ccOut" style="white-space:pre-wrap"></pre></div>
    <h2>🕘 Action history</h2><div class="card">${(h.history||[]).slice().reverse().map(x=>
      `<p style="margin:6px 0">${x.ok?"✅":"⚠"} <b>${esc(x.command)}</b><br><span class="muted">${esc(x.reply||"")}</span></p>`).join("")||"Abhi koi command nahi chali."}</div>`;
    document.querySelectorAll(".ccEx").forEach(b=>b.onclick=()=>{$("#ccIn").value=b.dataset.x});
    $("#ccRun").onclick=async()=>{
      const text=$("#ccIn").value.trim(); if(!text)return;
      $("#ccMsg").textContent="⏳ Chal raha hai…";
      let r=await api("/api/command-center",{method:"POST",body:JSON.stringify({text})}).catch(e=>({reply:String(e)}));
      if(r.needs_confirm && confirm("Publish confirm karo?"))
        r=await api("/api/command-center",{method:"POST",body:JSON.stringify({text,confirm:true})});
      $("#ccMsg").textContent=(r.ok?"✅ ":"⚠ ")+(r.reply||"");
      $("#ccOut").textContent=r.queue?JSON.stringify(r.queue,null,1):(r.capacity?JSON.stringify(r.capacity,null,1):"");
      setTimeout(()=>{if(current==="AI Command Center")render()},2500)};
  }
  else if(current==="Motion Plan"){
    const [plan,cap]=await Promise.all([api("/api/documentary/motion-plan").catch(()=>({scenes:[]})),
      api("/api/documentary/capacity").catch(()=>({}))]);
    const cp=cap.capacity||{}, um=cap.unique_metrics||{};
    c.innerHTML=`<div class="hero"><h2 class="hero-title">🎞 Motion Plan</h2>
    <p class="muted">${esc(plan.topic||"")} · style ${esc(plan.style||"")} · engine ${esc(plan.engine||"PIL+FFmpeg")}
    · valid: ${plan.valid?"✅":"—"}</p></div>
    ${(plan.scenes||[]).map(sc=>`<div class="card"><b>${esc(sc.id)}</b> · ${esc(sc.environmentId)}
      · character: ${esc((sc.characters||[])[0]?.state||"")} (${esc((sc.characters||[])[0]?.expression||"")})
      · camera ${esc(sc.camera?.movement||"")} · SFX ${esc((sc.soundEffects||[]).join(","))}
      <p class="muted" style="margin:5px 0">🎙 ${esc(sc.narration)}</p>
      <p class="muted">Objects: ${(sc.objects||[]).map(o=>esc(o.assetId)+"/"+esc(o.action)).join(", ")}
      · ${sc.durationFrames} frames</p></div>`).join("")||`<div class="card">${esc(plan.note||"Pehle documentary banao")}</div>`}
    <h2>⚙ Capacity (asal numbers)</h2><div class="card">
      <p>CPU cores: <b>${cp.cpu_cores??"—"}</b> · RAM: <b>${cp.ram_mb?cp.ram_mb+" MB":"—"}</b> · GPU: <b>${esc(cp.gpu||"none")}</b></p>
      <p>Ek short render average: <b>${cp.avg_render_sec_per_short??"—"} sec</b> (${cp.render_samples||0} samples)
      · 24x7 theoretical: <b>${cp.theoretical_videos_per_day_24x7??"—"}/day</b></p>
      <p>Practical abhi: ${esc(cp.practical_now||"")}</p>
      <p class="muted">🎯 500/day target: ${esc(cp.target_500_per_day||"")}</p>
      <p class="muted">🎯 1000/day target: ${esc(cp.target_1000_per_day||"")}</p>
      <p>Unique generated: <b>${um.unique_generated||0}</b> · unique published: <b>${um.unique_published||0}</b>
      · duplicate/QC rejected: <b>${um.rejected_duplicate_qc||0}</b> · cost/video: ${esc(cp.cost_per_video||"₹0")}</p>
      <p class="muted">🛠 ${esc(cap.tech_note||"")}</p></div>`;
  }
  else if(current==="Timeline Editor"){
    const tl=await api("/api/documentary/timeline").catch(()=>({scenes:[]}));
    let scenes=(tl.scenes||[]).map(x=>({narration:x.narration||"",duration_sec:x.duration_sec||5,
      zoom_start:x.zoom_start||100,zoom_end:x.zoom_end||100,pan_start:x.pan_start||0,pan_end:x.pan_end||0,
      transition:x.transition||"whoosh",overlay:x.overlay||"",subtitle:x.subtitle||""}));
    const draw=()=>{
      c.innerHTML=`<div class="hero"><h2 class="hero-title">🎬 Timeline Editor</h2>
      <p class="muted">${esc(tl.topic||"")} · cut/trim, split, duplicate, delete, reorder,
      zoom/pan keyframes, transition, overlay, subtitle — autosave hota hai.
      Preview regenerate edited scenes se hoga. Lip-sync approximate hai (amplitude proxy).</p></div>
      <div class="card"><b>🎚 Tracks</b>
      ${["🎬 Video","🎙 Voice","🎵 Music","💥 SFX","🇮🇳 Subtitle"].map((tr,i)=>
        `<div style="display:flex;gap:6px;align-items:center;margin:5px 0"><span style="width:86px" class="muted">${tr}</span>
        <div style="flex:1;display:flex;gap:3px">${scenes.map((sc,j)=>
          `<div title="Scene ${j+1}" style="flex:${Math.max(1,sc.duration_sec)};height:20px;border-radius:5px;background:${["#7c3aed","#f97316","#0d9488","#dc2626","#2563eb"][i]};opacity:.85"></div>`).join("")}</div></div>`).join("")}
      <label>🔊 Voice volume</label><input type="range" id="tlVv" min="0" max="1.5" step="0.05" value="1">
      <label>🎵 Music volume / fade</label><input type="range" id="tlVm" min="0" max="1" step="0.05" value="0.55">
      <label>💥 SFX volume</label><input type="range" id="tlVs" min="0" max="1" step="0.05" value="0.35"></div>
      ${scenes.map((sc,i)=>`<div class="card"><b>Scene ${i+1}</b>
        <textarea data-f="narration" data-i="${i}" rows="2">${esc(sc.narration)}</textarea>
        <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px">
        <div><label>✂ Trim duration (sec)</label><input type="number" step="0.5" min="1.5" data-f="duration_sec" data-i="${i}" value="${sc.duration_sec}"></div>
        <div><label>🔍 Zoom start %</label><input type="number" min="100" max="220" data-f="zoom_start" data-i="${i}" value="${sc.zoom_start}"></div>
        <div><label>🔍 Zoom end %</label><input type="number" min="100" max="220" data-f="zoom_end" data-i="${i}" value="${sc.zoom_end}"></div>
        <div><label>↔ Pan start</label><input type="number" min="-100" max="100" data-f="pan_start" data-i="${i}" value="${sc.pan_start}"></div>
        <div><label>↔ Pan end</label><input type="number" min="-100" max="100" data-f="pan_end" data-i="${i}" value="${sc.pan_end}"></div>
        <div><label>🎞 Transition</label><select data-f="transition" data-i="${i}">
          ${["whoosh","fade","flash","none"].map(x=>`<option ${sc.transition===x?"selected":""}>${x}</option>`).join("")}</select></div></div>
        <label>🔤 Text overlay</label><input data-f="overlay" data-i="${i}" value="${esc(sc.overlay)}">
        <label>🇮🇳 Subtitle (khaali = auto)</label><input data-f="subtitle" data-i="${i}" value="${esc(sc.subtitle)}">
        <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:8px">
          <button class="btn ghost tlBtn" data-a="up" data-i="${i}" style="margin:0">⬆</button>
          <button class="btn ghost tlBtn" data-a="down" data-i="${i}" style="margin:0">⬇</button>
          <button class="btn ghost tlBtn" data-a="split" data-i="${i}" style="margin:0">✂ Split</button>
          <button class="btn ghost tlBtn" data-a="dup" data-i="${i}" style="margin:0">⧉ Duplicate</button>
          <button class="btn ghost tlBtn" data-a="del" data-i="${i}" style="margin:0">🗑 Delete</button>
        </div></div>`).join("")}
      <div class="card"><p id="tlMsg" class="muted"></p>
      <button class="btn" id="tlSave">💾 Save (autosave bhi hai)</button>
      <button class="btn ghost" id="tlUndo">↩ Undo</button>
      <button class="btn ghost" id="tlRedo">↪ Redo</button>
      <button class="btn" id="tlRegen">🔁 Edited preview regenerate karo</button></div>`;
      const collect=()=>{document.querySelectorAll("[data-f]").forEach(el=>{
        const i=+el.dataset.i,f=el.dataset.f;
        scenes[i][f]=["duration_sec","zoom_start","zoom_end","pan_start","pan_end"].includes(f)?+el.value:el.value})};
      let saveT=null;
      const autosave=()=>{collect();clearTimeout(saveT);saveT=setTimeout(async()=>{
        await api("/api/documentary/timeline",{method:"POST",
          body:JSON.stringify({scenes,topic:tl.topic||""})}).catch(()=>{});
        const m=$("#tlMsg"); if(m)m.textContent="💾 Autosaved "+new Date().toLocaleTimeString()},900)};
      document.querySelectorAll("[data-f]").forEach(el=>el.oninput=autosave);
      document.querySelectorAll(".tlBtn").forEach(b=>b.onclick=()=>{collect();const i=+b.dataset.i,a=b.dataset.a;
        if(a==="up"&&i>0)[scenes[i-1],scenes[i]]=[scenes[i],scenes[i-1]];
        if(a==="down"&&i<scenes.length-1)[scenes[i+1],scenes[i]]=[scenes[i],scenes[i+1]];
        if(a==="del")scenes.splice(i,1);
        if(a==="dup")scenes.splice(i+1,0,{...scenes[i]});
        if(a==="split"){const w=scenes[i].narration.split(" ");const h=Math.ceil(w.length/2);
          const second={...scenes[i],narration:w.slice(h).join(" ")||scenes[i].narration};
          scenes[i]={...scenes[i],narration:w.slice(0,h).join(" ")};scenes.splice(i+1,0,second)}
        draw();autosave()});
      $("#tlSave").onclick=async()=>{collect();
        for(const [id,key] of [["tlVv","vol_voice"],["tlVm","vol_music"],["tlVs","vol_sfx"]])
          await api("/api/settings",{method:"POST",body:JSON.stringify({key,value:String($("#"+id).value)})});
        await api("/api/documentary/timeline",{method:"POST",body:JSON.stringify({scenes,topic:tl.topic||""})});
        $("#tlMsg").textContent="✅ Save ho gaya"};
      $("#tlUndo").onclick=async()=>{const r=await api("/api/documentary/timeline/undo",{method:"POST"});
        $("#tlMsg").textContent=r.ok?"↩ Undo ho gaya - refresh karo":("⚠ "+(r.error||"")); if(r.ok)setTimeout(render,600)};
      $("#tlRedo").onclick=async()=>{const r=await api("/api/documentary/timeline/redo",{method:"POST"});
        $("#tlMsg").textContent=r.ok?"↪ Redo ho gaya - refresh karo":("⚠ "+(r.error||"")); if(r.ok)setTimeout(render,600)};
      $("#tlRegen").onclick=async()=>{collect();
        await api("/api/documentary/timeline",{method:"POST",body:JSON.stringify({scenes,topic:tl.topic||""})});
        const r=await api("/api/documentary/timeline/regenerate",{method:"POST"}).catch(e=>({note:String(e)}));
        $("#tlMsg").textContent="⏳ "+(r.note||"Preview ban raha hai")};
    };
    draw();
  }

  else if(current==="Telegram Storage"){
    const [d,dash,bk]=await Promise.all([api("/api/telegram/archive").catch(()=>({status:{},items:[]})),
      api("/api/storage/dashboard").catch(()=>({})),api("/api/backup/ledger").catch(()=>({items:[]}))]);
    const st=d.status||{};
    c.innerHTML=`<div class="hero"><h2 class="hero-title">✈️ Telegram Storage</h2>
    <p class="muted">Har documentary render ke baad Telegram channel me archive hogi
    (50MB tak, Bot API limit). Token yahi website me dalo — chat me kabhi mat bhejo.
    Token encrypted save hota hai, wapas kabhi nahi dikhta.</p></div>
    <div class="card"><p>Status: ${st.configured?"✅ <b>Connected</b> (token "+esc(st.token_masked||"")+")":"⚠ <b>Connected nahi hai</b>"}
    ${st.chat_id?" · Chat ID: "+esc(st.chat_id):""}</p>
    <label>🤖 Bot Token (BotFather se)</label>
    <input id="tgToken" type="password" placeholder="${st.token_set?"Save hai — badalna ho to naya dalo":"123456:ABC-DEF..."}">
    <label>📢 Channel / Chat ID (e.g. -1001234567890 ya @channelname)</label>
    <input id="tgChat" value="${esc(st.chat_id||"")}" placeholder="-100...">
    <p class="muted">Bot ko channel me <b>admin</b> banao, warna message nahi jayega.</p>
    <button class="btn" id="tgSave">💾 Save karo</button>
    <button class="btn ghost" id="tgTest">🔌 Test connection</button>
    <button class="btn ghost" id="tgDisc">Disconnect</button>
    <p id="tgMsg" class="muted"></p></div>
    <h2>📊 Storage Dashboard</h2><div class="grid">
      <div class="card"><div class="big">${dash.archived_count||0}</div><div class="muted">✅ Archived (${dash.archived_size_mb||0} MB)</div></div>
      <div class="card"><div class="big">${dash.failed_count||0}</div><div class="muted">⚠ Failed</div></div>
      <div class="card"><div class="big">${dash.temp_size_mb||0} MB</div><div class="muted">🗂 Temp files (${dash.temp_files||0})</div></div>
      <div class="card"><div class="big">${(dash.disk||{}).free_gb??"—"} GB</div><div class="muted">💾 Server disk free</div></div></div>
    <p class="muted">${esc(dash.note||"")}</p>
    <div class="card"><b>☁ S3-compatible storage (50MB se badi file ke liye, optional)</b>
      <p class="muted">Status: ${(dash.s3||{}).configured?"✅ Connected":"⚠ Set nahi hai"} ${(dash.s3||{}).bucket?"· bucket "+esc(dash.s3.bucket):""}</p>
      <label>Endpoint</label><input id="s3Ep" value="${esc((dash.s3||{}).endpoint||"")}" placeholder="https://...">
      <label>Bucket</label><input id="s3Bk" value="${esc((dash.s3||{}).bucket||"")}">
      <label>Access Key</label><input id="s3Ak" type="password" placeholder="••••••••">
      <label>Secret Key</label><input id="s3Sk" type="password" placeholder="••••••••">
      <button class="btn" id="s3Save">💾 S3 save karo</button><p id="s3Msg" class="muted"></p></div>
    <h2>🔐 Per-video Backup (Telegram + Drive alag-alag)</h2>
    <div class="card"><button class="btn ghost" id="bkRetry" style="margin:0">🔁 Failed backups retry karo</button>
    <p id="bkMsg" class="muted"></p></div>
    ${(bk.items||[]).map(x=>`<div class="card"><b>${esc(x.title||"")}</b>
      <p class="muted" style="margin:5px 0">✈️ Telegram: <b>${esc(x.telegram?.status||"")}</b> ${esc(x.telegram?.detail||"")}<br>
      📁 Drive: <b>${esc(x.drive?.status||"")}</b> ${esc(x.drive?.detail||"")}<br>
      ${x.local_retained?"🗂 Local copy rakhi hai (backup pura nahi)":"✅ Dono backup verified"}</p>
      <button class="btn ghost bkRestore" data-id="${esc(x.video_uuid)}" style="margin:0">♻ Restore test</button></div>`).join("")
      ||`<div class="card">Abhi koi backup record nahi — agli documentary se banege.</div>`}
    <h2>🗂 Archived videos</h2>
    ${(d.items||[]).map(x=>`<div class="card"><b>${esc(x.title||"")}</b>
      <p class="muted" style="margin:5px 0">${x.status==="archived"?"✅ Archived":x.status==="deleted"?"🗑 Deleted":"⚠ "+esc(x.status)}
      · ${x.size_bytes?Math.round(x.size_bytes/1048576*10)/10+" MB":""} · ${esc((x.at||"").slice(0,16).replace("T"," "))}
      ${x.message_id?" · message #"+x.message_id:""}<br>${esc((x.log||[]).join(" · "))}</p>
      ${x.status==="archived"?`<button class="btn ghost tgDel" data-id="${esc(x.id)}" style="margin:0">🗑 Telegram se delete karo</button>`:""}
      ${x.status.startsWith("archived")?`<button class="btn ghost tgRestore" data-id="${esc(x.id)}" style="margin:0">♻ Restore link</button>`:""}
      ${x.status==="failed"?`<button class="btn ghost tgRetry" data-id="${esc(x.id)}" style="margin:0">🔁 Retry archive</button>`:""}
      </div>`).join("")||`<div class="card">Abhi koi video archive nahi hui. Token save karke agli documentary ka wait karo.</div>`}`;
    $("#tgSave").onclick=async()=>{
      const r=await api("/api/telegram/config",{method:"POST",body:JSON.stringify(
        {token:$("#tgToken").value.trim(),chat_id:$("#tgChat").value.trim()})});
      $("#tgMsg").textContent=r.configured?"✅ Save ho gaya. Ab Test connection dabao.":"⚠ Token aur Chat ID dono chahiye";
      setTimeout(render,900)};
    $("#tgTest").onclick=async()=>{$("#tgMsg").textContent="⏳ Test ho raha hai…";
      const r=await api("/api/telegram/test",{method:"POST"}).catch(e=>({error:String(e)}));
      $("#tgMsg").textContent=r.ok?`✅ Connected! Bot @${r.bot} · Channel: ${r.chat_title||""}`:("⚠ "+(r.error||"Fail"))};
    $("#tgDisc").onclick=async()=>{if(confirm("Telegram disconnect karo? Archived videos channel me rahenge."))
      {await api("/api/telegram/disconnect",{method:"POST"});render()}};
    $("#s3Save").onclick=async()=>{const r=await api("/api/storage/s3",{method:"POST",
      body:JSON.stringify({endpoint:$("#s3Ep").value.trim(),bucket:$("#s3Bk").value.trim(),
      access_key:$("#s3Ak").value.trim(),secret_key:$("#s3Sk").value.trim()})});
      $("#s3Msg").textContent=r.configured?"✅ S3 save ho gaya":"⚠ Saare fields chahiye";setTimeout(render,900)};
    $("#bkRetry").onclick=async()=>{$("#bkMsg").textContent="⏳ Retry ho raha hai…";
      const r=await api("/api/backup/retry",{method:"POST"});
      $("#bkMsg").textContent="Result: "+JSON.stringify(r).slice(0,300);setTimeout(render,1200)};
    document.querySelectorAll(".bkRestore").forEach(b=>b.onclick=async()=>{
      const r=await api("/api/backup/"+b.dataset.id+"/restore-test");
      alert(JSON.stringify(r,null,1).slice(0,700))});
    document.querySelectorAll(".tgDel").forEach(b=>b.onclick=async()=>{
      if(!confirm("Ye video Telegram channel se delete ho jayegi. Pakka?"))return;
      const r=await api("/api/telegram/archive/"+b.dataset.id+"/delete",{method:"POST"});
      alert(r.ok?"✅ Delete ho gayi":"⚠ "+(r.error||"Fail"));render()});
    document.querySelectorAll(".tgRestore").forEach(b=>b.onclick=async()=>{
      const r=await api("/api/telegram/archive/"+b.dataset.id+"/restore");
      alert(r.ok?("Restore: "+r.url+"\n"+(r.note||"")):("⚠ "+(r.error||"Fail")))});
    document.querySelectorAll(".tgRetry").forEach(b=>b.onclick=async()=>{
      const r=await api("/api/telegram/archive/"+b.dataset.id+"/retry",{method:"POST"});
      alert(r.ok?"✅ Archive ho gayi":"⚠ "+(r.error||"Fail"));render()});
  }
  else if(current==="Google AI Studio"){
    const g=await api("/api/google-ai/status").catch(e=>({error:String(e)}));
    const doc=await api("/api/documentary/status").catch(()=>({}));
    const u=g.usage||{};
    const card=(t,badge,note)=>`<div class="card"><h3>${t} <span class="badge">${esc(badge)}</span></h3><p class="muted">${esc(note||"")}</p></div>`;
    c.innerHTML=`<div class="hero"><h2 class="hero-title">🌐 Google AI Video Studio</h2>
    <p class="muted">Asli status, fake connected nahi. Kharcha abhi <b>₹${g.estimated_cost_inr??0}</b> · ${esc(g.cost_note||"")}</p></div>
    <div class="grid">
      ${card("✨ Gemini",(g.gemini||{}).configured?("Configured · "+((g.gemini||{}).model||"")):"Not configured",(g.gemini||{}).note)}
      ${card("🎥 Veo",(g.veo||{}).available?"Available (paid authorized)":"Band / unavailable",(g.veo||{}).note)}
      ${card("🛠 Antigravity","Dev tool - connected nahi",(g.antigravity||{}).note)}
      ${card("👑 Google AI Pro","Verify nahi ho sakta",(g.google_ai_pro||{}).note)}
    </div>
    <h2>📊 Quota / Usage</h2><div class="card">
      <p>🎬 Aaj documentary: <b>${fmtN(u.count)}</b> · Total: <b>${fmtN(u.total)}</b></p>
      <p class="muted">${esc(g.quota_note||"")}<br>Subtitle: ${esc(g.subtitles_default||"")}</p></div>
    <h2>🧭 Provider Router (fallback ke saath)</h2><div class="card">
      ${Object.entries((g.providers||{}).active||{}).map(([k,v])=>`<p style="margin:6px 0"><b>${esc(k)}</b> → ${esc(v)}</p>`).join("")}
      <p class="muted">Paid provider (Veo) bina explicit permission kabhi select nahi hota. Fail ho to agla free provider chalta hai.</p></div>
    <h2>🔌 Providers</h2><div class="card">
      ${Object.entries(g.providers_detail||{}).map(([k,v])=>`<p style="margin:6px 0"><b>${esc(k)}</b>
        <span class="badge">${v.available?"Available":(v.configured?"Configured, band":"Not connected")}</span>
        <span class="muted">${esc(v.note||"")}</span></p>`).join("")}</div>
    <h2>🔐 Secure API Keys</h2><div class="card">
      <p class="muted">Key yahan dalo, encrypted save hogi, wapas kabhi nahi dikhegi. Chat me kabhi mat bhejna.
      Paid provider permission (veo_enabled waghera) ke bina kabhi call nahi hogi.</p>
      ${[["meta_video","Meta Muse Video key"],["veo","Veo key"],["gemini","Gemini key"],["gemini_omni","Gemini Omni key"]]
        .map(([f,l])=>`<label>${l} ${(g.keys||{})[f]?.configured?"✅ saved":""}</label>
        <input type="password" id="key_${f}" placeholder="••••••••" autocomplete="off">`).join("")}
      <button class="btn" id="saveKeys">🔐 Keys save karo</button><p id="keyMsg" class="muted"></p></div>
    <h2>📜 Provider Logs</h2><div class="card">
      ${(g.logs||[]).length?(g.logs||[]).map(l=>`<p class="muted" style="margin:4px 0">${esc((l.at||"").slice(0,16))} · ${esc(l.msg)}</p>`).join(""):'<p class="muted">Abhi koi provider log nahi.</p>'}</div>
    <h2>🧪 Preview</h2><div class="card">
      ${doc.preview?`<video controls playsinline style="width:100%;max-width:360px;border-radius:14px" poster="${esc(doc.preview.thumb||"")}?v=${encodeURIComponent(doc.preview.at||"")}" src="${esc(doc.preview.url)}?v=${encodeURIComponent(doc.preview.at||"")}"></video>
      <p class="muted">${esc(doc.preview.topic||"")}</p>
      <a class="btn" href="${esc(doc.preview.url)}" download>⬇ Download preview</a>`
      :`<p class="muted">Abhi preview nahi hai - Documentary Studio se test video banao.</p>`}
      ${doc.last_error?`<p class="muted">⚠ Last error: ${esc(doc.last_error)}</p>`:""}</div>`;
    const sk=document.querySelector("#saveKeys");
    if(sk)sk.onclick=async()=>{const body={};["meta_video","veo","gemini","gemini_omni"].forEach(f=>{
      const el=document.querySelector("#key_"+f);if(el&&el.value)body[f]=el.value;});
      const r=await api("/api/google-ai/keys",{method:"POST",body:JSON.stringify(body)}).catch(e=>({note:String(e)}));
      document.querySelector("#keyMsg").textContent=r.note||"Save ho gayi";};
  }
  else if(current==="Usage Monitor"){
    const doc=await api("/api/documentary/status").catch(()=>({}));
    const u=doc.usage||{};
    c.innerHTML=`<div class="hero"><h2 class="hero-title">💸 Usage & Cost Monitor</h2>
    <p class="muted">ZERO WEBSITE TOKEN MODE: ${doc.zero_token_mode?"<b>ON</b> — Gemini band, sab free":"OFF — script/Hindi ke liye Gemini free-tier key"}</p></div>
    <div class="grid">
      <div class="card"><div class="big">${fmtN(u.today)}</div><div class="muted">🎬 Aaj documentary bani</div></div>
      <div class="card"><div class="big">${fmtN(u.total)}</div><div class="muted">🗂 Total documentary</div></div>
      <div class="card"><div class="big">₹0</div><div class="muted">💸 Estimated cost</div></div>
      <div class="card"><div class="big">${fmtN(doc.daily_limit||4)}</div><div class="muted">📅 Daily limit</div></div>
    </div>
    <h2>🧾 Kaunsa kaam kaun karta hai</h2>
    <div class="card">${(doc.service_table||[]).map(x=>
      `<p style="margin:6px 0"><b>${esc(x.task)}</b> — ${esc(x.service)} · <b>${esc(x.cost)}</b></p>`).join("")}
    <p class="muted">${esc(u.cost_note||"")}<br>${esc(doc.claude_note||"")}</p>
    <button class="btn" id="zeroToggle">${doc.zero_token_mode?"ZERO TOKEN MODE band karo":"💸 ZERO TOKEN MODE chalu karo"}</button></div>`;
    $("#zeroToggle").onclick=async()=>{
      await api("/api/settings",{method:"POST",body:JSON.stringify(
        {key:"zero_token_mode",value:doc.zero_token_mode?"0":"1"})});render()};
  }
  else if(current==="Overall Report"){
    c.innerHTML=`<div class="card">⏳ Overall report bana raha hoon…</div>`;
    const r=await api("/api/report/overall").catch(e=>({error:String(e)}));
    if(r.error){c.innerHTML=`<div class="card">⚠ Report nahi bani: ${esc(r.error)}</div>`;}
    else{
    const yt=r.youtube||{}, ig=r.instagram||{}, st=r.autopilot||{};
    const sm=yt.summary||{}, pr=ig.profile||{};
    const nowIST=new Date(new Date().toLocaleString("en-US",{timeZone:"Asia/Kolkata"}));
    const slots=(st.times_ist||[]).slice().sort();
    const mins=nowIST.getHours()*60+nowIST.getMinutes();
    const upcoming=slots.filter(t=>{const[a,b]=t.split(":").map(Number);return a*60+b>mins});
    const nextLabel=upcoming.length?`Aaj ${upcoming[0]} IST`:(slots.length?`Kal ${slots[0]} IST`:"—");
    const acct=p=>(r.accounts||[]).find(a=>a.platform===p)||{};
    const statCard=(label,val,sub)=>`<div class="card"><div class="big count" data-n="${Number(val)||0}">0</div>
      <div class="muted">${label}${sub?`<br>${sub}`:""}</div></div>`;
    const vidRow=(v,tag)=>v?`<div class="card" style="display:flex;gap:13px;align-items:center">
      ${v.thumbnail?`<img src="${esc(v.thumbnail)}" style="width:104px;border-radius:12px;flex-shrink:0">`:""}
      <div style="min-width:0"><b>${tag} ${esc(v.title)}</b>
      <p class="muted" style="margin:4px 0">👁 ${fmtN(v.views)} views · 👍 ${fmtN(v.likes)} · 💬 ${fmtN(v.comments)}
      ${v.privacy?` · ${esc(v.privacy)}`:""}<br><a href="${esc(v.url)}" target="_blank">Video kholo ↗</a></p></div></div>`:"";
    const fails=r.failures||[];
    const pub=r.published||[];
    c.innerHTML=`
    <div class="hero">
      <div class="hero-badge"><span class="pulse-dot ${st.enabled?"on":"off"}"></span>
        Automation ${st.enabled?"ON":"OFF"} · agla slot ${esc(nextLabel)}</div>
      <h2 class="hero-title">📊 Overall Report</h2>
      <p class="muted">Channel ki poori tasveer ek jagah — views, followers,
      published, failures aur automation. ${esc((r.generated_at||"").slice(0,16).replace("T"," "))} UTC par bani.</p>
    </div>
    <div class="grid">
      ${statCard("👁 YouTube total views",sm.total_views)}
      ${statCard("👥 YouTube subscribers",sm.subscribers)}
      ${statCard("📸 Instagram followers",pr.followers_count,pr.username?"@"+esc(pr.username):"")}
      ${statCard("🎬 Published aaj",r.published_today)}
      ${statCard("🗂 Published total (app se)",r.published_total)}
      ${statCard("❌ Upload failures",fails.length)}
    </div>
    ${yt.error?`<div class="card">⚠ YouTube data nahi mila: ${esc(yt.error)}</div>`
      :!yt.connected?`<div class="card">▶️ YouTube connected nahi hai.</div>`
      :`<h2>🏆 Best video</h2>${vidRow(sm.best,"🏆")||'<div class="card">Abhi koi video nahi.</div>'}
        <h2>📉 Worst video</h2>${vidRow(sm.worst,"📉")||'<div class="card">Abhi koi video nahi.</div>'}`}
    ${ig.error?`<div class="card">⚠ Instagram data nahi mila: ${esc(ig.error)}</div>`
      :!ig.connected?`<div class="card">📸 Instagram connected nahi hai.</div>`
      :`<h2>📸 Instagram top posts</h2>
        ${(ig.posts||[]).length?`<div style="display:flex;flex-direction:column;gap:11px">${ig.posts.slice(0,5).map((x,i)=>
          `<div class="card"><b>#${i+1} ${esc((x.caption||x.media_type||"Post").slice(0,90))}</b>
           <p class="muted">❤️ ${fmtN(x.like_count)} likes · 💬 ${fmtN(x.comments_count)} comments · ${esc((x.timestamp||"").slice(0,10))}<br>
           <a href="${esc(x.permalink||"#")}" target="_blank">Post kholo ↗</a></p></div>`).join("")}</div>`
          :`<div class="card">Abhi koi post nahi hai.</div>`}`}
    <h2>❌ Upload failures</h2>
    ${fails.length?`<div style="display:flex;flex-direction:column;gap:11px">${fails.map(q=>
      `<div class="card"><span class="badge">${esc(q.platform)}</span> <b>${esc(q.title||"")}</b>
       <p class="muted">Status: ${esc(q.status||"")} · attempts: ${fmtN(q.attempts)}<br>
       Wajah: ${esc(q.last_error||"wajah record nahi hui")}<br>
       🔧 Auto-fix: ${q.status==="failed"||q.status==="error"
         ?"Muse subah ki review me wajah dekh kar sahi karke dobara upload karega."
         :"Queue dobara try karegi; phir bhi na ho to Muse subah review me fix karega."}</p></div>`).join("")}</div>`
      :`<div class="card">✅ Koi upload failure nahi hai.</div>`}
    <h2>🤖 Automation status</h2>
    <div class="card">
      <p><span class="pulse-dot ${st.enabled?"on":"off"}"></span>
      <b>${st.enabled?"ON":"OFF"}</b> · ${fmtN(st.videos_per_day)} videos/din ·
      slots IST: ${slots.map(esc).join(" · ")||"—"} · agla: ${esc(nextLabel)}</p>
      <p class="muted">Niche: ${esc(st.niche||"—")} · Language: ${st.language==="en"?"English":"Hindi"} ·
      YouTube privacy: ${esc(st.youtube_privacy||"—")} · Comment reply: ${st.comment_reply?"ON":"OFF"} ·
      Database: ${esc(r.persistence||st.persistence||"—")}</p>
      <p class="muted">Queue: ${(r.queue_by_status||[]).map(x=>`${esc(x.status)} ${fmtN(x.c)}`).join(" · ")||"khaali"}</p>
    </div>
    ${jobPanel(jobData)}
    <h2>🔗 Accounts</h2>
    <div class="grid">
      ${["youtube","instagram","drive"].map(p=>{const a=acct(p);return `<div class="card">
        <h3>${p==="youtube"?"▶️ YouTube":p==="instagram"?"📸 Instagram":"📁 Drive"}</h3>
        <p><span class="pulse-dot ${a.status==="connected"?"on":"off"}"></span>
        <b>${esc(a.account_name||"Not connected")}</b> · ${esc(a.status||"")}</p></div>`}).join("")}
    </div>
    <h2>🆕 Latest published</h2>
    ${pub.length?`<div style="display:flex;flex-direction:column;gap:11px">${pub.slice(0,8).map(x=>
      `<div class="card"><span class="badge">${esc(x.platform)}</span>
       <p style="margin:6px 0"><a href="${esc(x.url)}" target="_blank">${esc(x.url)}</a></p>
       <p class="muted">${esc((x.published_at||"").slice(0,16).replace("T"," "))}</p></div>`).join("")}</div>`
      :`<div class="card">Abhi kuch publish nahi hua.</div>`}
    <p class="muted">Note: private YouTube videos par views lagbhag nahi aate; Google verification ke baad public hongi to asal numbers dikhenge.</p>`;
    document.querySelectorAll(".count").forEach(el=>{
      const target=+el.dataset.n||0;let v=0;const step=Math.max(1,Math.ceil(target/24));
      const tick=()=>{v=Math.min(target,v+step);el.textContent=fmtN(v);if(v<target)requestAnimationFrame(tick)};
      requestAnimationFrame(tick)});
    }
  }
  else if(current==="Viral Lab"){
    const [vi,ref]=await Promise.all([api("/api/viral/ideas").catch(e=>({ideas:[],error:String(e)})),
      api("/api/reference/style").catch(()=>({saved:false}))]);
    const tips=[
      ["🎣 Hook pehle 3 second","Pehli line me ajeeb contradiction ya bada sawal: 'The lamp was still burning... but the keepers were gone.' Intro/'did you know' kabhi nahi. Bada bold text scene ke upar, chhota aur saaf."],
      ["✂️ Retention = har 2-3 second cut","Har scene me motion: camera push-in, stamp, slide, draw-in. Ek bhi static photo nahi. Beech me twist beat (galat raasta), aakhir me hard quotable line, CTA/end-card nahi."],
      ["🏷️ Title curiosity wala","Sawal ya adhoora sach: 'Billionaire's Son Vanished — Never Found'. Ek emoji, #Shorts. Admit-card/result type trend topic kabhi nahi."],
      ["🖼️ Thumbnail ek nazar me","Ek bada chehra/object, 3-4 shabd bold text, laal accent, high contrast. Chhote size me padhna aana chahiye."],
      ["🎙️ Voice + music","Engaging female documentary voice, key shabd par zor, dramatic pause. Peeche halka slow song voice ke neeche — feel ho, sunai na de. Sound effects har cut par."],
      ["⏰ Timing aur consistency","Roz 4 shorts best time par (9, 1, 5, 9 IST) + 1 lambi documentary shaam ko. Ek din miss = algorithm thanda. Quality hamesha 1080p."],
      ["📈 Views na aaye to pivot","Subah report me views check: hook/topic/thumbnail me se jo kamzor, wahi badlo. Jo format viral chal raha hai, usi taraf jao — purani style par atke mat raho."]];
    const styleCard=st=>st?`<div class="card"><h3>🎞️ Saved reference style</h3>
      <p class="muted">${esc(st.filename||"reference")} · ${fmtN(st.duration_sec)}s · ${fmtN(st.width)}×${fmtN(st.height)}
      ${st.vertical?"(vertical)":"(horizontal)"} · cuts: ${fmtN(st.cuts)} · avg shot: ${fmtN(st.avg_shot_sec)}s
      · audio: ${st.has_audio?"haan":"nahi"}</p>
      <p>${(st.colors||[]).map(x=>`<span class="badge" style="background:${esc(x)};color:#fff">${esc(x)}</span>`).join(" ")}</p>
      <p class="muted">${esc(st.note||"Sirf style follow hogi, content copy nahi.")}</p></div>`:"";
    c.innerHTML=`
    <div class="hero">
      <div class="hero-badge"><span class="pulse-dot on"></span> Viral Lab</div>
      <h2 class="hero-title">🔥 Video viral kaise karein</h2>
      <p class="muted">Documentary shorts ke practical rules, agle viral topic ideas,
      aur reference video ki style analysis — sab yahin.</p>
    </div>
    <h2>📌 Viral karne ka tarika</h2>
    <div class="grid">${tips.map(([t,d])=>`<div class="card"><h3>${t}</h3><p class="muted">${d}</p></div>`).join("")}</div>
    <h2>🚀 Kaunsi video ab viral ho sakti hai</h2>
    ${vi.error?`<div class="card">⚠ Ideas nahi mile: ${esc(vi.error)}</div>`
      :(vi.ideas||[]).length?`<div style="display:flex;flex-direction:column;gap:11px">${vi.ideas.slice(0,10).map((x,i)=>
        `<div class="card"><b>#${i+1} ${esc(x.title)}</b> <span class="badge">score ${fmtN(x.viral_score)}</span>
         <span class="badge">${esc(x.category||"")}</span>
         <p class="muted">${esc((x.summary||"").slice(0,180))}</p>
         ${x.source_url?`<a href="${esc(x.source_url)}" target="_blank">Source: ${esc(x.source_name||"")}</a>`:""}</div>`).join("")}</div>`
      :`<div class="card">Abhi research ideas khaali hain. Automation ki agli research ke baad yahan ranked viral topics dikhenge.</div>`}
    <h2>🎞️ Reference video upload karo</h2>
    <div class="card">
      <p class="muted">Jo video jaisi documentary chahiye, wo yahan upload karo. Main uski
      <b>editing style</b> analyze karunga — duration, cuts, pace, colors — aur aage ki videos
      usi style me banengi. Content copy nahi hota, sirf style.</p>
      <input type="file" id="refFile" accept="video/*" style="margin:8px 0">
      <button class="btn" id="refBtn">Style analyze karo</button>
      <p id="refMsg" class="muted"></p><div id="refOut">${ref.saved?styleCard(ref.style):""}</div>
    </div>`;
    const rb=$("#refBtn");
    if(rb)rb.onclick=async()=>{const f=$("#refFile").files[0];
      if(!f){$("#refMsg").textContent="Pehle ek video file chuno.";return}
      rb.disabled=true;$("#refMsg").textContent="⏳ Style analyze ho rahi hai…";
      try{const fd=new FormData();fd.append("file",f);
        const r=await fetch("/api/reference/upload",{method:"POST",body:fd});
        const d=await r.json();if(!r.ok)throw new Error(d.detail||r.status);
        $("#refMsg").textContent="✅ Style save ho gayi. Aage ki videos isi style ko follow karengi.";
        $("#refOut").innerHTML=styleCard(d);}
      catch(e){$("#refMsg").textContent="⚠ "+e.message}
      rb.disabled=false};
  }
  else if(current==="AI Assistant"){
    c.innerHTML=`<div class="card"><h3>🤖 AutoCreator Assistant</h3>
    <p class="muted">Mujhse bolo, main kaam karunga - video banana, research, status, comments.
    Koi token/API key nahi chahiye, main app ke andar hi hoon.</p>
    <div id="chatBox" style="max-height:46vh;overflow:auto;display:flex;flex-direction:column;gap:9px;margin-bottom:12px"></div>
    <div>
      <button class="btn ghost" data-q="Video banao">🎬 Video banao</button>
      <button class="btn ghost" data-q="Research karo">🔍 Research karo</button>
      <button class="btn ghost" data-q="Status batao">📊 Status batao</button>
      <button class="btn ghost" data-q="Analytics">📈 Analytics</button>
      <button class="btn ghost" data-q="Drive se video uthao">📁 Drive se video uthao</button>
    </div>
    <div style="display:flex;gap:8px;margin-top:10px">
      <input id="chatIn" placeholder="Likho: Video banao: space ke facts" style="margin:0">
      <button class="btn" id="chatSend" style="margin:0">Bhejo</button>
    </div></div>`;
    const box=$("#chatBox");
    const bubble=(t,me)=>{const d=document.createElement("div");
      d.style.cssText=`max-width:86%;padding:11px 14px;border-radius:16px;white-space:pre-wrap;line-height:1.5;${me?"align-self:flex-end;background:linear-gradient(135deg,#7c3aed,#ec4899);color:#fff":"align-self:flex-start;background:var(--card);border:1px solid var(--line)"}`;
      d.textContent=t;box.appendChild(d);box.scrollTop=box.scrollHeight;return d};
    bubble("Namaste partner! 🙏 Bolo kya karna hai - \"Video banao\" likho, main trending topic par video bana kar publish kar dunga.",false);
    const send=async txt=>{const q=(txt||$("#chatIn").value).trim();if(!q)return;
      $("#chatIn").value="";bubble(q,true);
      const wait=bubble("Kaam kar raha hoon… video banne me 1-2 minute lag sakte hain ⏳",false);
      try{const r=await api("/api/assistant/chat",{method:"POST",body:JSON.stringify({message:q})});
        wait.textContent=r.reply}
      catch(e){wait.textContent="Error: "+e.message}
      box.scrollTop=box.scrollHeight};
    $("#chatSend").onclick=()=>send();
    $("#chatIn").onkeydown=e=>{if(e.key==="Enter")send()};
    c.querySelectorAll("[data-q]").forEach(b=>b.onclick=()=>send(b.dataset.q));
  }
  else if(current==="YouTube Dashboard"){
    c.innerHTML=`<div class="card">⏳ YouTube data la raha hoon…</div>`;
    const [y,cm]=await Promise.all([api("/api/analytics/youtube").catch(e=>({error:String(e)})),
                                   api("/api/youtube/comments").catch(e=>({comments:[],error:String(e)}))]);
    const comments=(cm.comments||[]).map(x=>`<div class="card">
      <b>${esc(x.author)}</b> <span class="muted">· 👍 ${fmtN(x.likes)} · ${esc((x.published_at||"").slice(0,10))}</span>
      <p style="margin:6px 0">${esc(x.text)}</p>
      ${x.assistant_replied?`<p class="muted">🤖 Assistant ka reply: ${esc(x.assistant_reply||"(reply bhej diya gaya)")}</p>`
        :`<p class="muted">⏳ Reply pending - assistant har 30 minute me jawab deta hai</p>`}
      ${x.video_id?`<a href="https://youtu.be/${esc(x.video_id)}" target="_blank">Video kholo ↗</a>`:""}</div>`).join("");
    c.innerHTML=ytPanel(y)+`<h2>💬 Comments ${cm.replied_total?`(assistant ne ab tak ${cm.replied_total} reply kiye)`:""}</h2>`
      +(cm.error?`<div class="card">⚠ ${esc(cm.error)}</div>`:"")
      +(comments?`<div style="display:flex;flex-direction:column;gap:11px">${comments}</div>`
                 :`<div class="card">Abhi koi comment nahi aaya. Videos public hone par comments yahan dikhenge, aur assistant ke reply bhi.</div>`);
  }
  else if(current==="Instagram Dashboard"){
    const d=await api("/api/instagram/analytics").catch(e=>({error:String(e)}));
    if(!d.connected){c.innerHTML=`<div class="card"><h3>📸 Instagram abhi connected nahi hai</h3>
      <p class="muted">Connect hote hi yahan professional dashboard dikhega - followers, posts ki ranking, likes, comments.</p>
      <button class="btn" onclick="current='Account Connections';render()">Account Connections kholo</button></div>`;}
    else if(d.error){c.innerHTML=`<div class="card">⚠ ${esc(d.error)}</div>`;}
    else{const pr=d.profile||{};
      c.innerHTML=`<div class="grid">${[["👥 Followers",fmtN(pr.followers_count)],
        ["🎬 Posts",fmtN(pr.media_count)],["➕ Following",fmtN(pr.follows_count)],
        ["📸 Account","@"+esc(pr.username||"")]].map(([k,v])=>
        `<div class="card"><div class="big">${v}</div><div class="muted">${k}</div></div>`).join("")}</div>
        <h2>🏆 Posts - likes ke hisaab se ranking</h2>
        ${(d.posts||[]).length?`<div style="display:flex;flex-direction:column;gap:11px">${d.posts.map((x,i)=>
          `<div class="card"><b>#${i+1} ${esc((x.caption||x.media_type||"Post").slice(0,90))}</b>
           <p class="muted">❤️ ${fmtN(x.like_count)} likes · 💬 ${fmtN(x.comments_count)} comments · ${esc((x.timestamp||"").slice(0,10))}<br>
           <a href="${esc(x.permalink||"#")}" target="_blank">Post kholo ↗</a></p></div>`).join("")}</div>`
          :`<div class="card">Abhi koi post nahi hai.</div>`}`;}
  }
  else if(current==="Gemini AI"){
    const st=await api("/api/gemini/status").catch(()=>({configured:false}));
    c.innerHTML=`<div class="card"><h3>✨ Gemini AI</h3>
    ${st.configured?`<p class="muted">Gemini connected hai (${esc(st.model||"")}). Ideas, script, SEO, caption - kuch bhi poochho.</p>`
      :`<p class="muted">Gemini abhi connected nahi hai. Ek baar ye karo:<br>
        1. <a href="https://aistudio.google.com/apikey" target="_blank">aistudio.google.com/apikey</a> kholo (Gemini subscription wale account se)<br>
        2. <b>Create API key</b> dabao, key copy karo<br>
        3. Render → autocreator-ai → Environment me <b>GEMINI_API_KEY</b> naam se paste karke Save, rebuild and deploy<br>
        Key chat me kabhi mat bhejna. Uske baad yahan Gemini se seedha baat hogi.</p>`}
    <div id="gemBox" style="max-height:46vh;overflow:auto;display:flex;flex-direction:column;gap:9px;margin-bottom:12px"></div>
    <div style="display:flex;gap:8px">
      <input id="gemIn" placeholder="Gemini se poochho…" style="margin:0">
      <button class="btn" id="gemSend" style="margin:0">Bhejo</button>
    </div></div>`;
    const box=$("#gemBox");
    const bubble=(t,me)=>{const d=document.createElement("div");
      d.style.cssText=`max-width:86%;padding:11px 14px;border-radius:16px;white-space:pre-wrap;line-height:1.5;${me?"align-self:flex-end;background:linear-gradient(135deg,#2563eb,#7c3aed);color:#fff":"align-self:flex-start;background:var(--card);border:1px solid var(--line)"}`;
      d.textContent=t;box.appendChild(d);box.scrollTop=box.scrollHeight;return d};
    bubble("Namaste! Main Gemini hoon ✨ Video ideas, script ya SEO me kya madad karoon?",false);
    const send=async()=>{const q=$("#gemIn").value.trim();if(!q)return;
      $("#gemIn").value="";bubble(q,true);const wait=bubble("Soch raha hoon… ⏳",false);
      try{const r=await api("/api/gemini/chat",{method:"POST",body:JSON.stringify({message:q})});
        wait.textContent=r.reply}
      catch(e){wait.textContent="Error: "+e.message}
      box.scrollTop=box.scrollHeight};
    $("#gemSend").onclick=send;
    $("#gemIn").onkeydown=e=>{if(e.key==="Enter")send()};
  }
  else if(current==="Muse Admin"){
    const d=await api("/api/admin/requests").catch(()=>({requests:[],updates:[]}));
    const st=await api("/api/settings").catch(()=>({}));
    const voices=await api("/api/voice/choices").catch(()=>[]);
    const sel=(id,opts,val)=>`<select id="${id}">`+opts.map(o=>
      `<option value="${o[0]}" ${o[0]===val?"selected":""}>${o[1]}</option>`).join("")+"</select>";
    const control=`<div class="card"><h3>🎛️ Admin Control (pura control tumhare haath me)</h3>
    <label>Autopilot</label>${sel("ctlAuto",[["1","ON - roz auto upload"],["0","OFF"]],st.autopilot_enabled)}
    <label>Publish times IST (comma se, jitne time utni videos)</label>
    <input id="ctlTimes" value="${esc(st.autopilot_times||"09:00,13:00,17:00,21:00")}">
    <label>Language</label>${sel("ctlLang",[["en","English"],["hi","Hindi"]],st.autopilot_language)}
    <label>YouTube privacy</label>${sel("ctlPriv",[["public","Public"],["unlisted","Unlisted"],["private","Private"]],st.youtube_privacy)}
    <label>Niche / topic type</label><input id="ctlNiche" value="${esc(st.autopilot_niche||"")}">
    <label>Daily documentary (YouTube long)</label>${sel("ctlDoc",[["1","ON - roz 1 documentary"],["0","OFF"]],st.daily_documentary||"1")}
    <label>Comment auto-reply</label>${sel("ctlReply",[["1","ON"],["0","OFF"]],st.comment_reply_enabled)}
    <label>Voice (sun kar chuno)</label>
    <select id="ctlVoice">${voices.map(v=>`<option value="${v.voice}" ${v.voice===st.voice_name?"selected":""}>${esc(v.label)}</option>`).join("")}</select>
    <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px">
      <button class="btn" id="ctlPreview">▶ Voice suno</button>
      <button class="btn" id="ctlSave">💾 Settings save karo</button>
      <button class="btn" id="ctlRun">🎬 Abhi ek video banao + upload</button>
    </div><audio id="ctlAudio" controls style="width:100%;margin-top:8px;display:none"></audio>
    <p id="ctlMsg" class="muted"></p></div>`;
    const reqs=(d.requests||[]).slice().reverse().map(r=>`<div class="card">
      <b>${r.status==="done"?"✅ Ho gaya":"⏳ Pending"}</b> <span class="muted">· ${esc((r.at||"").slice(0,16).replace("T"," "))}</span>
      <p style="margin:6px 0">${esc(r.text)}</p>
      ${r.note?`<p class="muted">Muse: ${esc(r.note)}</p>`:""}</div>`).join("");
    c.innerHTML=control+`<div class="card"><h3>🛠 Muse Admin</h3>
    <p class="muted">Partner, yahan jo fix ya naya feature chahiye wo likh do. Muse use padhkar
    code me fix karke live karega, aur update yahin neeche dikhega. App download kiye hue ho to
    sab kuch yahin se ho jayega.</p>
    <div style="display:flex;gap:8px">
      <input id="admIn" placeholder="Jaise: thumbnail me bada text karo" style="margin:0">
      <button class="btn" id="admSend" style="margin:0">Muse ko bhejo</button>
    </div><p id="admMsg" class="muted"></p></div>
    <h2>📋 Meri requests</h2>
    ${reqs?`<div style="display:flex;flex-direction:column;gap:11px">${reqs}</div>`
          :`<div class="card">Abhi koi request nahi bheji.</div>`}
    <h2>🔔 Muse ke updates</h2>
    <div style="display:flex;flex-direction:column;gap:11px">${(d.updates||[]).map(u=>
      `<div class="card"><span class="muted">${esc(u.date)}</span>${u.title?`<p style="margin:5px 0"><b>${esc(u.title)}</b></p>`:""}<p style="margin:5px 0">${esc(u.detail||u.text||"")}</p></div>`).join("")}</div>`;
    $("#admSend").onclick=async()=>{const q=$("#admIn").value.trim();if(!q)return;
      try{const r=await api("/api/admin/requests",{method:"POST",body:JSON.stringify({message:q})});
        $("#admMsg").textContent=r.reply;setTimeout(render,900)}
      catch(e){$("#admMsg").textContent="Error: "+e.message}};
    $("#admIn").onkeydown=e=>{if(e.key==="Enter")$("#admSend").click()};
    const saveSet=async(k,v)=>api("/api/settings",{method:"POST",body:JSON.stringify({key:k,value:v})});
    $("#ctlSave").onclick=async()=>{
      await saveSet("autopilot_enabled",$("#ctlAuto").value);
      await saveSet("autopilot_times",$("#ctlTimes").value);
      await saveSet("autopilot_language",$("#ctlLang").value);
      await saveSet("youtube_privacy",$("#ctlPriv").value);
      await saveSet("autopilot_niche",$("#ctlNiche").value);
      await saveSet("daily_documentary",$("#ctlDoc").value);
      await saveSet("comment_reply_enabled",$("#ctlReply").value);
      await saveSet("voice_name",$("#ctlVoice").value);
      $("#ctlMsg").textContent="✅ Settings save ho gayi. Ab app tumhare control me hai."};
    $("#ctlPreview").onclick=async()=>{$("#ctlMsg").textContent="Voice bana raha hoon…";
      const r=await api("/api/voice/preview",{method:"POST",body:JSON.stringify({text:"",language:$("#ctlVoice").value})});
      const a=$("#ctlAudio");a.src=r.file+"?t="+Date.now();a.style.display="block";a.play();
      $("#ctlMsg").textContent=r.ok?"▶ Suno, pasand aaye to Save dabao":"Voice nahi bani, dusri try karo"};
    $("#ctlRun").onclick=async()=>{$("#ctlMsg").textContent="🎬 Video ban rahi hai, 2-3 minute lagenge…";
      try{const r=await api("/api/autopilot/run",{method:"POST"});
      $("#ctlMsg").textContent="✅ Ho gaya: "+JSON.stringify(r.publish||r)}catch(e){$("#ctlMsg").textContent="Error: "+e.message}};
  }
  else if(current==="AI Research"){
    c.innerHTML=`<div class="card"><p>Free sources: Google Trends RSS + Wikipedia. No API key.
      Duplicates are skipped automatically. Every idea keeps its source link for fact-checking.</p>
      <button class="btn" id="run">▶ Run research now</button><pre id="out"></pre></div>
      <h2>Latest ideas</h2><div id="list"></div>`;
    $("#list").innerHTML=ideaCards(await api("/api/ideas"));
    $("#run").onclick=async()=>{$("#out").textContent="Researching…";
      $("#out").textContent=JSON.stringify(await api("/api/research/run",{method:"POST"}),null,2);
      $("#list").innerHTML=ideaCards(await api("/api/ideas"))}}
  else if(current==="Trending Topics") c.innerHTML=ideaCards(await api("/api/trending"));
  else if(current==="YouTube Ideas") c.innerHTML=ideaCards(await api("/api/ideas?platform=youtube"));
  else if(current==="Instagram Ideas") c.innerHTML=ideaCards(await api("/api/ideas?platform=instagram"));
  else if(current==="Script Generator"){
    c.innerHTML=`<div class="card"><label>Topic / title</label><input id="t" value="${esc(prefill)}">
    <label>Language</label><select id="lang"><option value="hi">Hindi</option><option value="en">English</option></select>
    <label>Format</label><select id="fmt"><option value="short">Short / Reel 9:16</option>
    <option value="long">Long documentary 16:9</option></select>
    <button class="btn" id="go">Generate script</button><pre id="out"></pre>
    <button class="btn" id="vid" style="display:none">🎬 Render video from this script</button></div>`;
    let sid=null;
    $("#go").onclick=async()=>{const d=await api("/api/scripts/generate",{method:"POST",
      body:JSON.stringify({title:$("#t").value,language:$("#lang").value,format:$("#fmt").value})});
      sid=d.id;$("#out").textContent=d.scenes.map(s=>`Scene ${s.n} (${s.duration_sec}s)\nVisual: ${s.visual}\nNarration: ${s.narration}`).join("\n\n");
      $("#vid").style.display="inline-block"};
    $("#vid").onclick=async()=>{$("#out").textContent="Rendering with FFmpeg… (can take a minute)";
      const d=await api("/api/videos/generate",{method:"POST",body:JSON.stringify({script_id:sid,
        language:$("#lang").value,format:$("#fmt").value})});
      $("#out").innerHTML=`Done: ${d.duration_sec.toFixed(1)}s, voice_ok=${d.voice_ok}\n<a href="/output/video${d.id}.mp4" target="_blank">Open video</a>`}}
  else if(current==="AI Video Generator"||current==="Video Editor"){
    const vids=await api("/api/videos");
    c.innerHTML=`<div class="card"><label>New video topic</label><input id="t" placeholder="e.g. Why is the sky blue?">
    <label>Format</label><select id="fmt"><option value="short">YouTube Short 9:16</option>
    <option value="reel">Instagram Reel 9:16</option><option value="long">YouTube long 16:9</option></select>
    <label>Language</label><select id="lang"><option value="hi">Hindi voice</option><option value="en">English voice</option></select>
    <label><input type="checkbox" id="subs" checked style="width:auto"> Burn subtitles into video</label><br>
    <button class="btn" id="go">🎬 Generate + render video</button><pre id="out"></pre></div>
    <div class="card"><h3>Reference video style</h3><p class="muted">Upload a reference to extract
    duration/resolution/fps/colors only — content is never copied.</p>
    <input type="file" id="ref" accept="video/*"><button class="btn ghost" id="refBtn">Analyse style</button>
    <pre id="refOut"></pre></div>
    <h2>Your videos</h2><div class="grid">${vids.map(v=>`<div class="card"><h3>${esc(v.title)}</h3>
      <p class="muted">${v.format} · ${v.status} ${v.duration_sec?"· "+v.duration_sec.toFixed(1)+"s":""}</p>
      ${v.url&&v.status==="ready"?`<video controls src="${v.url}"></video>
      <button class="btn" onclick="scheduleVideo(${v.id},'${esc(v.title).replace(/'/g,"\\'")}')">Schedule publish</button>`:""}
      ${v.error?`<p class="muted">${esc(v.error)}</p>`:""}</div>`).join("")||"No videos yet"}</div>`;
    $("#go").onclick=async()=>{$("#out").textContent="Script → voice → scenes → FFmpeg render…";
      try{const d=await api("/api/videos/generate",{method:"POST",body:JSON.stringify({title:$("#t").value,
        format:$("#fmt").value,language:$("#lang").value,burn_subtitles:$("#subs").checked})});
        $("#out").textContent=`Ready! ${d.width}x${d.height}, ${d.duration_sec.toFixed(1)}s, voice_ok=${d.voice_ok}`;render()}
      catch(e){$("#out").textContent="Failed: "+e.message}};
    $("#refBtn").onclick=async()=>{const f=$("#ref").files[0];if(!f)return alert("Choose a file");
      const fd=new FormData();fd.append("file",f);
      const r=await fetch("/api/reference/upload",{method:"POST",body:fd});
      $("#refOut").textContent=JSON.stringify(await r.json(),null,2)}}
  else if(current==="AI Voice Generator"){
    c.innerHTML=`<div class="card"><label>Text</label><textarea id="t" rows="4">Namaste doston, aaj ki video mein kuch khaas hai!</textarea>
    <label>Voice</label><select id="lang"><option value="hi">Hindi female</option><option value="hi-male">Hindi male</option>
    <option value="en">English (Indian) female</option><option value="en-male">English (Indian) male</option></select>
    <button class="btn" id="go">Generate voice (free edge-tts)</button><div id="out"></div></div>`;
    $("#go").onclick=async()=>{const d=await api("/api/voice/generate",{method:"POST",
      body:JSON.stringify({text:$("#t").value,language:$("#lang").value})});
      $("#out").innerHTML=`<p>${esc(d.note)}</p><audio controls src="${d.file}"></audio>`}}
  else if(current==="Subtitle Generator"){
    c.innerHTML=`<div class="card"><label>Topic</label><input id="t">
    <label>Language</label><select id="lang"><option value="hi">Hindi</option><option value="en">English</option></select>
    <button class="btn" id="go">Generate .srt subtitles</button><pre id="out"></pre></div>`;
    $("#go").onclick=async()=>{const d=await api("/api/subtitles/generate",{method:"POST",
      body:JSON.stringify({title:$("#t").value,language:$("#lang").value})});
      $("#out").innerHTML=esc(d.content)+`\n<a href="${d.file}" download>Download .srt</a>`}}
  else if(current==="Thumbnail Generator"){
    c.innerHTML=`<div class="card"><label>Title text</label><input id="t">
    <label>Size</label><select id="fmt"><option value="long">YouTube 1280×720</option>
    <option value="short">Short/Reel 1080×1920</option></select>
    <button class="btn" id="go">Generate thumbnail</button><div id="out"></div></div>`;
    $("#go").onclick=async()=>{const d=await api("/api/thumbnails/generate",{method:"POST",
      body:JSON.stringify({title:$("#t").value,format:$("#fmt").value})});
      $("#out").innerHTML=`<img class="thumb" src="${d.file}"><a class="btn" href="${d.file}" download>Download</a>`}}
  else if(current==="Content Calendar"||current==="Scheduled Posts"){
    const posts=await api("/api/schedule");
    c.innerHTML=`<div class="card"><button class="btn" id="runq">▶ Run publishing queue now</button>
    <pre id="out"></pre></div><div class="grid">${posts.map(p=>`<div class="card">
    <span class="badge">${p.platform}</span> <span class="badge">${p.status}</span>
    <h3>${esc(p.title)}</h3><p class="muted">📅 ${esc(p.scheduled_at)} · attempts ${p.attempts}</p>
    ${p.last_error?`<p class="muted">⚠ ${esc(p.last_error)}</p>`:""}
    <button class="btn ghost" onclick="delPost(${p.id})">Delete</button></div>`).join("")||"Nothing scheduled"}</div>`;
    $("#runq").onclick=async()=>{$("#out").textContent=JSON.stringify(
      await api("/api/publish/run-queue",{method:"POST"}),null,2);setTimeout(render,800)}}
  else if(current==="Published Videos"){const d=await api("/api/published");
    c.innerHTML=`<div class="grid">${d.map(p=>`<div class="card"><span class="badge">${p.platform}</span>
    <p><a href="${esc(p.url)}" target="_blank">${esc(p.url)}</a></p>
    <p class="muted">${esc(p.published_at)}</p></div>`).join("")||'<div class="card">Nothing published yet.</div>'}</div>`}
  else if(current==="Analytics"){const d=await api("/api/analytics");
    const y=await api("/api/analytics/youtube").catch(e=>({error:e.message}));
    c.innerHTML=ytPanel(y)+`<h2>System counts</h2><div class="card"><pre>${esc(JSON.stringify(d,null,2))}</pre></div>`}
  else if(current==="Google Drive"){
    const st=await api("/api/drive/status");
    if(!st.connected){
      c.innerHTML=`<div class="card"><h3>📁 Google Drive connect karo</h3>
      <p class="muted">Drive ki videos aur PDF yahan dikhengi. Ek click me main unhe
      analyze karke edit karunga - vertical Short, subtitles, thumbnail, SEO
      title/description/tags - aur YouTube par post kar dunga.</p>
      <p class="muted">Pehle Google Cloud me <b>Google Drive API</b> enable karo aur
      OAuth client me ye redirect URI add karo:<br>
      <code>${location.origin}/api/oauth/drive/callback</code></p>
      <a class="btn" href="/api/oauth/drive/start">📁 Connect Google Drive</a></div>`;
    } else {
      const d=await api("/api/drive/files");
      const files=d.files||[];
      c.innerHTML=`<div class="card"><h3>📁 Google Drive - ${esc(st.account_name||"")}</h3>
      <p class="muted">${files.length} videos/PDF mili. "Edit + Post" dabao - main vertical
      edit, subtitles, thumbnail aur SEO karke YouTube par post kar dunga.
      PDF se text nikaal kar Hindi voice video banegi.</p>
      <label><input type="checkbox" id="driveAuto" style="width:auto" ${st.auto?"checked":""}>
      Auto mode: nayi Drive file khud process + post karo (har ghante check)</label>
      ${d.error?`<p>⚠ ${esc(d.error)}</p>`:""}</div>
      <div style="display:flex;flex-direction:column;gap:11px;margin-top:14px">
      ${files.map(f=>`<div class="card" style="display:flex;gap:13px;align-items:center">
        ${f.thumbnailLink?`<img src="${esc(f.thumbnailLink)}" style="width:92px;border-radius:12px;flex-shrink:0">`
          :`<div style="font-size:34px">${f.kind==="pdf"?"📄":"🎬"}</div>`}
        <div style="min-width:0;flex:1"><b>${esc(f.name)}</b>
        <p class="muted" style="margin:4px 0">${f.kind.toUpperCase()} · ${f.size_mb} MB
        ${f.processed?"· ✅ processed":""}</p>
        <button class="btn" data-drive="${esc(f.id)}" data-name="${esc(f.name)}" data-mime="${esc(f.mimeType)}">
        ✨ Edit + SEO + Post</button><span class="muted" id="msg-${esc(f.id)}"></span></div></div>`).join("")
        ||`<div class="card">Drive me koi video/PDF nahi mili.</div>`}
      </div>`;
      $("#driveAuto").onchange=async e=>{
        await api("/api/settings",{method:"POST",body:JSON.stringify(
          {key:"drive_autopilot",value:e.target.checked?"1":"0"})})};
      c.querySelectorAll("[data-drive]").forEach(b=>b.onclick=async()=>{
        const msg=$("#msg-"+b.dataset.drive);msg.textContent=" Processing… 1-3 minute ⏳";
        b.disabled=true;
        try{const r=await api("/api/drive/process",{method:"POST",body:JSON.stringify(
          {file_id:b.dataset.drive,name:b.dataset.name,mime:b.dataset.mime,publish:true})});
          const pub=(r.publish||[]).find(x=>x.result==="published");
          msg.innerHTML=pub?` ✅ Publish ho gayi: <a href="${esc(pub.url)}" target="_blank">${esc(r.seo_title)}</a>`
                           :` ✅ Video taiyaar: ${esc(r.seo_title)} (publish queue me hai)`}
        catch(e){msg.textContent=" ⚠ "+e.message;b.disabled=false}});
    }
  }
  else if(current==="Account Connections"){const d=await api("/api/accounts");
    c.innerHTML=`<p class="muted">Connect BRAND-NEW accounts only. The login screen always asks you to
    pick an account — old accounts/tokens are never reused. Disconnect deletes stored tokens.</p>
    <div class="grid">${d.map(a=>`<div class="card"><h2>${a.platform==="youtube"?"▶️ YouTube":"📸 Instagram"}</h2>
    <p>Status: <b>${a.status}</b>${a.account_name?" · "+esc(a.account_name):""}</p>
    ${a.oauth_app_configured===false?`<p class="muted">⚠ Your OAuth app keys are not set yet — see README setup steps.</p>`:""}
    <a class="btn" href="/api/oauth/${a.platform}/start">Connect new account</a>
    <button class="btn ghost" onclick="disconnectAcc('${a.platform}')">Disconnect</button></div>`).join("")}</div>
    <div class="card"><h3>⚙️ Configuration — manual API setup (do this once)</h3>
    <p class="muted">Everything else works without keys. For publishing, create your OWN free apps
    and set these environment variables (full click-by-click steps in README):</p>
    <pre>FERNET_KEY=            (generate, see README)
APP_BASE_URL=https://your-site
GOOGLE_CLIENT_ID=      (Google Cloud → YouTube Data API v3 → OAuth client)
GOOGLE_CLIENT_SECRET=
INSTAGRAM_CLIENT_ID=   (Meta for Developers → Instagram API with Instagram login)
INSTAGRAM_CLIENT_SECRET=
PUBLIC_VIDEO_BASE_URL=https://your-site
MONGODB_URI=           (free MongoDB Atlas - keeps accounts connected across restarts)</pre>
    <p class="muted">Locally: copy .env.example to .env and fill it. On hosting/GitHub: use
    Environment Variables / Secrets. Never commit real keys.</p></div>
    <div class="card"><h3>Instagram note</h3><p class="muted">Publishing needs an Instagram
    Professional (Business/Creator) account and your own Meta app. Public use needs Meta App Review —
    see README. Nothing is faked: until connected, posts stay queued.</p></div>`}
  else if(current==="Automation Settings"){const s=await api("/api/settings");
    const st=await api("/api/autopilot/status");
    const logs=await api("/api/logs");
    const chk=(k,label)=>`<label><input type="checkbox" id="${k}" style="width:auto" ${(s[k]??"1")==="1"?"checked":""}> ${label}</label><br>`;
    c.innerHTML=`<div class="card"><h3>🤖 Autopilot — AI social media manager</h3>
    <p class="muted">Daily: research → script → Hindi voice video → SEO title/description/tags → publish.
    Comment replies run every 30 minutes. Persistence: <b>${esc(st.persistence)}</b>
    ${st.persistence!=="mongodb"?"(set MONGODB_URI so the connection survives restarts)":"✓"}</p>
    ${chk("automation_enabled","Automation on (scheduler + publishing queue)")}
    ${chk("daily_research","Daily research while server runs")}
    ${chk("autopilot_enabled","Daily autopilot video + publish")}
    ${chk("comment_reply_enabled","Auto-reply to YouTube comments")}
    <label>Daily publish times (IST, comma se alag - jitne time utni videos)</label><input id="autopilot_times" value="${esc(s.autopilot_times||"09:00,13:00,17:00,21:00")}">
    <label>Niche / topic style</label><input id="autopilot_niche" value="${esc(s.autopilot_niche||"")}">
    <label>Language</label><select id="autopilot_language">
      <option value="hi" ${s.autopilot_language==="hi"?"selected":""}>Hindi</option>
      <option value="en" ${s.autopilot_language==="en"?"selected":""}>English</option></select>
    <label>YouTube privacy</label><select id="youtube_privacy">
      ${["private","unlisted","public"].map(v=>`<option value="${v}" ${s.youtube_privacy===v?"selected":""}>${v}</option>`).join("")}</select>
    <p class="muted">Public uploads stay private until Google verifies your app (YouTube API audit).</p>
    <button class="btn" id="save">Save settings</button><span id="msg"></span>
    <button class="btn" id="runauto">▶ Run autopilot now</button>
    <button class="btn ghost" id="runcomments">💬 Reply to comments now</button>
    <pre id="out">${esc(JSON.stringify(st,null,2))}</pre>
    <p class="muted">When your phone/laptop is OFF, automation only continues on a hosted server or
    GitHub Actions (see README). Free hosting sleeps when idle — the daily run happens when it wakes.</p></div>
    <h2>Automation logs</h2>${logList(logs)}`;
    $("#save").onclick=async()=>{
      for(const k of["automation_enabled","daily_research","autopilot_enabled","comment_reply_enabled"])
        await api("/api/settings",{method:"POST",body:JSON.stringify({key:k,value:$("#"+k).checked?"1":"0"})});
      for(const k of["autopilot_times","autopilot_niche","autopilot_language","youtube_privacy"])
        await api("/api/settings",{method:"POST",body:JSON.stringify({key:k,value:$("#"+k).value})});
      $("#msg").textContent=" Saved ✓"};
    $("#runauto").onclick=async()=>{$("#out").textContent="Autopilot running (render takes ~2 min)…";
      $("#out").textContent=JSON.stringify(await api("/api/autopilot/run",{method:"POST"}),null,2)};
    $("#runcomments").onclick=async()=>{$("#out").textContent="Checking comments…";
      $("#out").textContent=JSON.stringify(await api("/api/comments/run",{method:"POST"}),null,2)}}
  }catch(e){c.innerHTML=`<div class="card">⚠ ${esc(e.message)}</div>`}
}
function logList(logs){return `<div class="card">${logs.map(l=>
  `<p class="muted">[${esc(l.created_at)}] <b>${esc(l.task)}</b> (${esc(l.level)}): ${esc(l.message)}</p>`).join("")||"No logs yet"}</div>`}
window.delPost=async id=>{await api("/api/schedule/"+id,{method:"DELETE"});render()};
window.disconnectAcc=async p=>{if(confirm("Disconnect "+p+"? Stored tokens will be deleted."))
  {await api(`/api/oauth/${p}/disconnect`,{method:"POST"});render()}};
window.scheduleVideo=async(id,title)=>{
  const platform=prompt("Platform: youtube or instagram","youtube"); if(!platform)return;
  const when=prompt("Publish date-time (ISO, e.g. 2026-12-25T10:00:00+00:00)",
    new Date(Date.now()+3600e3).toISOString());
  const d=await api("/api/schedule",{method:"POST",body:JSON.stringify(
    {video_id:id,platform,title,description:"Made with AutoCreator AI",scheduled_at:when})});
  alert(d.duplicate_prevented?"Already scheduled (duplicate prevented)":"Scheduled ✓ id "+d.id)};
render();

// PWA: installable app + offline shell
if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => navigator.serviceWorker.register("/sw.js?v=5",{updateViaCache:"none"}).then(r=>r.update()).catch(() => {}));
}
let deferredInstall = null;
window.addEventListener("beforeinstallprompt", e => {
  e.preventDefault();
  deferredInstall = e;
  const b = document.querySelector("#installBtn");
  if (b) b.style.display = "block";
});
document.addEventListener("DOMContentLoaded", () => {
  const b = document.querySelector("#installBtn");
  if (b) b.onclick = async () => {
    if (!deferredInstall) return;
    deferredInstall.prompt();
    await deferredInstall.userChoice;
    deferredInstall = null;
    b.style.display = "none";
  };
});
