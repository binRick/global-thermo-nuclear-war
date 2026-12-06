// Deterministic WOPR frames over CDP, encoded on the mini. Node 22+; no npm modules.
import fs from 'node:fs/promises';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {pathToFileURL} from 'node:url';
import path from 'node:path';

const [planPath, gamePath, peacePath, output] = process.argv.slice(2);
if (!output) throw Error('Usage: node tools/render-video.mjs PLAN GAME.html PEACE.html OUTPUT.mp4');
const plan = JSON.parse(await fs.readFile(planPath, 'utf8'));
const profile = await fs.mkdtemp('/tmp/wopr-video-');
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', [
  '--headless=new', '--user-data-dir='+profile, '--mute-audio', '--hide-scrollbars',
  '--remote-debugging-port=0', '--window-size=1920,1080', 'about:blank'
], {stdio:'ignore'});
let ws, encoder;
try {
  let port;
  for (let attempt=0; attempt<100; attempt++) {
    try { port = Number((await fs.readFile(path.join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0]); break; }
    catch { await new Promise(r=>setTimeout(r,100)); }
  }
  if (!port) throw Error('Chrome did not start');
  const tabs=await (await fetch(`http://127.0.0.1:${port}/json`)).json();
  ws=new WebSocket(tabs.find(t=>t.type==='page').webSocketDebuggerUrl);
  await once(ws, 'open');
  let id=0; const pending=new Map(), errors=[];
  ws.addEventListener('message',event=>{
    const msg=JSON.parse(event.data);
    if(msg.id){const p=pending.get(msg.id);pending.delete(msg.id);msg.error?p.reject(msg.error):p.resolve(msg.result)}
    if(msg.method==='Runtime.exceptionThrown')errors.push(msg.params.exceptionDetails);
  });
  const call=(method,params={})=>new Promise((resolve,reject)=>{
    const n=++id;pending.set(n,{resolve,reject});ws.send(JSON.stringify({id:n,method,params}));
  });
  const evaluate=async expression=>{
    const result=await call('Runtime.evaluate',{expression,returnByValue:true});
    if(result.exceptionDetails)throw Error(JSON.stringify(result.exceptionDetails));
    return result.result.value;
  };
  await call('Page.enable');await call('Runtime.enable');
  await call('Emulation.setDeviceMetricsOverride',{width:plan.width,height:plan.height,deviceScaleFactor:1,mobile:false});
  async function load(file, expectedHash){
    await call('Page.navigate',{url:pathToFileURL(path.resolve(file)).href});
    for(let n=0;n<100;n++){
      if(await evaluate('!!window.wopr'))break;
      await new Promise(r=>setTimeout(r,50));
    }
    if(await evaluate('window.wopr.tape.tape_hash')!==expectedHash)throw Error('Rendered tape hash mismatch');
    await evaluate(`(function(){const s=document.createElement('style');s.textContent='*{animation:none!important;transition:none!important}';document.head.appendChild(s);return true})()`);
  }
  await load(gamePath,plan.tape_hash);
  const encoded=path.join(path.dirname(output),'silent.mp4');
  encoder=spawn('ffmpeg',['-nostdin','-v','error','-y','-f','image2pipe','-framerate',String(plan.fps),'-i','-',
    '-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p',encoded],{stdio:['pipe','ignore','inherit']});
  let comparison=false;
  const total=Math.round(plan.duration*plan.fps);
  for(let frame=0;frame<total;frame++){
    const t=frame/plan.fps;
    if(t>=plan.peace_start&&!comparison){await load(peacePath,plan.peace_hash);comparison=true}
    let decision=-1,fraction=1,intro=t<plan.game_start;
    if(comparison){decision=await evaluate('window.wopr.tape.decisions.length-1');intro=false}
    else if(!intro){
      decision=Math.floor((t-plan.game_start)/plan.decision_seconds);
      fraction=((t-plan.game_start)%plan.decision_seconds)/plan.decision_seconds;
      const last=await evaluate('window.wopr.tape.decisions.length-1');
      if(decision>last){decision=last;fraction=1}
    }
    await evaluate(`window.wopr.renderAt(${decision},${fraction},${intro})`);
    if(comparison)await evaluate(`document.querySelector('.subhead span').textContent='WOPR CONTROL / PEACEFUL RUN'`);
    const screenshot=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
    if(!encoder.stdin.write(Buffer.from(screenshot.data,'base64')))await once(encoder.stdin,'drain');
    if(frame%plan.fps===0)console.log(`FRAME ${frame}/${total} / ${t.toFixed(0)}s`);
  }
  encoder.stdin.end();
  if((await once(encoder,'exit'))[0]!==0)throw Error('Video encoder failed');
  encoder=null;
  if(errors.length)throw Error(JSON.stringify(errors));
  const mux=spawn('ffmpeg',['-nostdin','-v','error','-y','-i',encoded,'-i',path.join(path.dirname(planPath),'mix.wav'),
    '-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',output],{stdio:'inherit'});
  if((await once(mux,'exit'))[0]!==0)throw Error('Audio mux failed');
  console.log('COMPLETE '+output);
} finally {
  if(encoder)encoder.kill();
  if(ws)ws.close();
  chrome.kill();
}
