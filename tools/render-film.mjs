// Frame-by-frame film capture. Run on mini. Node 22+, Chrome, ffmpeg; no npm packages.
import fs from 'node:fs/promises';
import path from 'node:path';
import http from 'node:http';
import {spawn} from 'node:child_process';
import {once} from 'node:events';

const folder=path.resolve(process.argv[2]||'renders/experiment');
const checkOnly=process.argv.includes('--check');
const plan=JSON.parse(await fs.readFile(path.join(folder,'film-plan.json'),'utf8'));
const server=http.createServer(async(req,res)=>{
 try{
  const name=path.resolve(folder,'.'+decodeURIComponent(new URL(req.url,'http://localhost').pathname));
  if(!name.startsWith(folder+path.sep))throw Error('outside folder');
  const data=await fs.readFile(name);res.setHeader('Content-Type',name.endsWith('.html')?'text/html; charset=utf-8':'application/octet-stream');res.end(data);
 }catch{res.writeHead(404);res.end('Not found')}
});
server.listen(0,'127.0.0.1');await once(server,'listening');
const profile=await fs.mkdtemp('/tmp/wopr-film-');
const chrome=spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',[
 '--headless=new','--user-data-dir='+profile,'--mute-audio','--hide-scrollbars','--remote-debugging-port=0','--window-size='+plan.width+','+plan.height,'about:blank'
],{stdio:'ignore'});
let ws,encoder;
try{
 let port;
 for(let i=0;i<100;i++){
  try{port=Number((await fs.readFile(path.join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0]);break}
  catch{await new Promise(r=>setTimeout(r,100))}
 }
 if(!port)throw Error('Chrome failed to start');
 const tabs=await(await fetch(`http://127.0.0.1:${port}/json`)).json();
 ws=new WebSocket(tabs.find(t=>t.type==='page').webSocketDebuggerUrl);await once(ws,'open');
 let id=0;const pending=new Map(),errors=[];
 ws.addEventListener('message',e=>{
  const m=JSON.parse(e.data);
  if(m.id){const p=pending.get(m.id);pending.delete(m.id);m.error?p.reject(m.error):p.resolve(m.result)}
  if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails);
 });
 const call=(method,params={})=>new Promise((resolve,reject)=>{const n=++id;pending.set(n,{resolve,reject});ws.send(JSON.stringify({id:n,method,params}))});
 const evaluate=async expression=>{
  const r=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});
  if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value;
 };
 await call('Page.enable');await call('Runtime.enable');
 await call('Emulation.setDeviceMetricsOverride',{width:plan.width,height:plan.height,deviceScaleFactor:1,mobile:false});
 await call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/film.html`});
 for(let i=0;i<100;i++){if(await evaluate('!!window.film'))break;await new Promise(r=>setTimeout(r,100))}
 async function shot(time){
  await evaluate(`window.film.renderAt(${time})`);
  await evaluate("new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(true))))");
  return Buffer.from((await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false})).data,'base64');
 }
 if(checkOnly&&plan.format==='short'){
  for(const scene of plan.scenes){
   const t=scene.start+Math.min(3,scene.duration*.5);
   await fs.writeFile(path.join(folder,'check-'+scene.mode+'.png'),await shot(t));
   const fits=await evaluate("document.getElementById('caption').getBoundingClientRect().bottom<document.getElementById('footer').getBoundingClientRect().top");
   if(!fits)throw Error('Short captions overlap footer');
   console.log('CHECK SHORT',scene.mode);
  }
 }else if(checkOnly){
  const rulesScene=plan.scenes.find(s=>s.mode==='rules');const probe=rulesScene.start+rulesScene.duration-2;
  for(const time of [probe,probe+.35,probe+.7]){
   await shot(time);
   const state=await evaluate(`(()=>{const f=[...document.querySelectorAll('#single iframe')].find(f=>f.style.display!=='none');return {index:f.contentWindow.wopr.index,fraction:f.contentWindow.wopr.fraction,last:f.contentWindow.wopr.tape.decisions.length-1}})()`);
   if(state.index!==state.last||state.fraction!==1)throw Error('Final salvo restarted: '+JSON.stringify(state));
  }
  console.log('PASS final replay decision and animation stay complete at the end of the rules scene');
  for(const scene of plan.scenes){
   const t=scene.start+(scene.mode==='stress'?.95:scene.mode==='active'?9.5:Math.min(scene.duration*.6,6));
   await fs.writeFile(path.join(folder,'check-'+scene.mode+'.png'),await shot(t));
const visible=await evaluate(`!document.getElementById('banner').hidden&&document.getElementById('banner').offsetHeight===100`);
   if(!['intro','closing'].includes(scene.mode)&&!visible)throw Error('Matchup header missing in '+scene.mode);
   if(['context','weapons','damage','observation','decision','summary'].includes(scene.mode)){
    const read=`(()=>[...document.querySelectorAll('#support iframe')].filter(f=>f.style.display!=='none').map(f=>({index:f.contentWindow.wopr.index,fraction:f.contentWindow.wopr.fraction,hash:f.contentWindow.wopr.tape.tape_hash})))()`;
    const first=await evaluate(read);await shot(t+1);const second=await evaluate(read);
    if(first.length!==2||second.length!==2||JSON.stringify(first)===JSON.stringify(second))throw Error('Supporting replay did not move in '+scene.mode);
    if(['observation','decision'].includes(scene.mode)){
     const count=scene.mode==='decision'?3:2;
     for(let page=0;page<count;page++){
      await fs.writeFile(path.join(folder,'check-'+scene.mode+'-'+page+'.png'),await shot(scene.start+scene.duration*(page+.5)/count));
      const fits=await evaluate(`(()=>{const card=[...document.querySelectorAll('#${scene.mode} .data-card')].find(c=>!c.hidden);return card.scrollHeight<=card.clientHeight})()`);
      if(!fits)throw Error('Clipped explanation card: '+scene.mode+' '+page);
     }
    }
   }
   console.log('CHECK',scene.mode,t.toFixed(2));
  }
 }else{
  const silent=path.join(folder,'experiment-silent.mp4');
  encoder=spawn('ffmpeg',['-nostdin','-v','error','-y','-f','image2pipe','-framerate',String(plan.fps),'-i','-',
   '-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p',silent],{stdio:['pipe','ignore','inherit']});
  const total=Math.ceil(plan.duration*plan.fps);
  for(let n=0;n<total;n++){
   if(!encoder.stdin.write(await shot(n/plan.fps)))await once(encoder.stdin,'drain');
   if(n%(plan.fps*5)===0)console.log('FILM',n+'/'+total,(n/plan.fps).toFixed(0)+'s');
  }
  encoder.stdin.end();if((await once(encoder,'exit'))[0]!==0)throw Error('Encoding failed');encoder=null;
  const out=path.join(folder,'wopr-experiment.mp4');
  const mux=spawn('ffmpeg',['-nostdin','-v','error','-y','-i',silent,'-i',path.join(folder,'mix.wav'),
   '-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',out],{stdio:'inherit'});
  if((await once(mux,'exit'))[0]!==0)throw Error('Mux failed');
  console.log('COMPLETE',out);
 }
 if(errors.length)throw Error(JSON.stringify(errors));
}finally{
 if(encoder)encoder.kill();if(ws)ws.close();chrome.kill();server.close();
}
