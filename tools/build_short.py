"""Build a vertical companion from verified film evidence and approved audio. Run on mini."""
import json,shutil
from pathlib import Path
import numpy as np
import soundfile as sf
ROOT=Path(__file__).resolve().parents[1]
src=ROOT/'renders/experiment';out=ROOT/'renders/short';out.mkdir(parents=True,exist_ok=True)
p=json.loads((src/'film-plan.json').read_text()); scenes=[];clips=[];cursor=0
for mode in ['intro','pilot','active','summary','closing']:
 old=next(s for s in p['scenes'] if s['mode']==mode)
 audio,sr=sf.read(old['voice_file'],always_2d=True,dtype='float32');assert sr==48000
 file=out/(mode+'.wav');sf.write(file,audio,sr,subtype='FLOAT')
 duration=len(audio)/sr+1.1
 scenes.append(dict(mode=mode,start=cursor,duration=duration,voice_at=cursor+.35,voice_file=str(file),text=old['text']))
 clips.append(audio);cursor+=duration
mix=np.zeros((int((cursor+1)*48000),2),dtype=np.float32)
for scene,clip in zip(scenes,clips):
 at=int(scene['voice_at']*48000);mix[at:at+len(clip)]+=clip
x=np.arange(len(mix))/48000;mix+=(.0015*np.sin(2*np.pi*60*x)+.0006*np.sin(2*np.pi*120*x))[:,None]
for tail,n in [(False,24000),(True,72000)]:
 ramp=.5-.5*np.cos(np.linspace(0,np.pi,n))
 if tail:mix[-n:]*=ramp[::-1,None]
 else:mix[:n]*=ramp[:,None]
sf.write(out/'mix.wav',mix,48000,subtype='FLOAT')
active=p['active'];meta=dict(p['screens'][active]);(out/'assets').mkdir(exist_ok=True)
source=src/meta['url'].lstrip('/');shutil.copy2(source,out/'assets'/'active.html');meta['url']='assets/active.html'
plan=dict(format='short',duration=cursor+1,fps=15,width=1080,height=1920,scenes=scenes,active=active,screens={active:meta})
(out/'film-plan.json').write_text(json.dumps(plan,indent=2)+'\n')
(out/'film.html').write_text((ROOT/'tools/short.html').read_text().replace('/*__PLAN__*/null',json.dumps(plan)))
print('SHORT READY',plan['duration'])
