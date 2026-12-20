// AutoCreator PC Render Worker (Windows). No external deps for server itself.
// Queue + progress + retry + logs + health. Render endpoint compatible with
// website RENDER_WORKER_URL delegation: POST /render {topic,style,...}
// Actual Remotion render runs only if compositions are added in src/ and
// REMOTION_ENTRY is set; otherwise job fails honestly with reason (no fake).
const http=require('http'),fs=require('fs'),path=require('path'),crypto=require('crypto');
try{for(const l of fs.readFileSync(path.join(__dirname,'.env'),'utf8').split(/\r?\n/)){const m=l.match(/^([^#=]+)=(.*)$/);if(m)process.env[m[1].trim()]=m[2].trim();}}catch(e){}
const PORT=process.env.PORT||8790, jobs=new Map(), logs=[];
const log=m=>{logs.unshift({at:new Date().toISOString(),msg:String(m).slice(0,300)});logs.splice(100);console.log(m);};
function send(res,code,obj){res.writeHead(code,{'Content-Type':'application/json'});res.end(JSON.stringify(obj));}
async function runJob(job){
  job.status='running';job.progress=10;job.started_at=new Date().toISOString();
  try{
    const entry=process.env.REMOTION_ENTRY;
    if(!entry) throw new Error('REMOTION_ENTRY .env me set nahi hai - src/ me composition bana kar entry path do. Fake render nahi hoga.');
    const {bundle}=require('@remotion/bundler'); // optional, install if needed
    job.progress=40;
    const {renderMedia,selectComposition}=require('@remotion/renderer');
    const serveUrl=await bundle({entryPoint:path.resolve(__dirname,entry)});
    const comp=await selectComposition({serveUrl,id:process.env.REMOTION_COMP||'Documentary',inputProps:job.params});
    const out=path.join(__dirname,'renders',job.id+'.mp4');fs.mkdirSync(path.dirname(out),{recursive:true});
    await renderMedia({composition:comp,serveUrl,codec:'h264',outputLocation:out,inputProps:job.params,
      onProgress:({progress})=>{job.progress=40+Math.round(progress*55);}});
    job.status='done';job.progress=100;job.output=out;log('done '+job.id);
  }catch(e){job.status='failed';job.error=String(e.message||e);log('failed '+job.id+': '+job.error);
    if(job.attempts<2){job.attempts++;job.status='queued';log('retry queued '+job.id);setTimeout(()=>runJob(job),3000);}}
  job.finished_at=new Date().toISOString();
}
http.createServer((req,res)=>{
  const u=new URL(req.url,'http://x');
  if(u.pathname==='/health')return send(res,200,{ok:true,engine:'pc-worker',jobs:jobs.size,
    remotion_entry:!!process.env.REMOTION_ENTRY,node:process.version});
  if(u.pathname==='/logs')return send(res,200,{logs});
  if(u.pathname==='/jobs')return send(res,200,{jobs:[...jobs.values()]});
  if(req.method==='POST'&&u.pathname==='/render'){let b='';req.on('data',c=>b+=c);req.on('end',()=>{
    let params={};try{params=JSON.parse(b||'{}');}catch(e){}
    const job={id:crypto.randomUUID().slice(0,12),status:'queued',progress:0,attempts:1,params,
      created_at:new Date().toISOString(),error:null,output:null};
    jobs.set(job.id,job);log('queued '+job.id+' '+(params.topic||''));runJob(job);
    send(res,200,{ok:true,job_id:job.id,status:'queued'});});return;}
  const m=u.pathname.match(/^\/jobs\/([\w-]+)$/);
  if(m){const j=jobs.get(m[1]);return j?send(res,200,j):send(res,404,{error:'job nahi mila'});}
  send(res,404,{error:'not found'});
}).listen(PORT,()=>log('PC worker http://localhost:'+PORT+' health /health render POST /render'));
