"""Build the evidence-backed narrated film assets. Run on mini, not the work Mac."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import soundfile as sf

from gtnw.engine import digest
from gtnw.laboratory import summarize
from gtnw.tape import report, verify

ROOT = Path(__file__).resolve().parents[1]
SR = 48000


def export(tape, path):
    data = json.dumps(tape).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    html = (ROOT/"gtnw/console.html").read_text().replace("/*__TAPE__*/null",data)
    path.write_text(html.replace("<!--__LAND__-->",(ROOT/"gtnw/land.svg").read_text()))


def load_pilot(folder):
    plan = json.loads((folder/"manifest.json").read_text())
    check = dict(plan); expected = check.pop("manifest_hash")
    if digest(check) != expected:
        raise ValueError("pilot manifest hash mismatch")
    results = json.loads((folder/"results.json").read_text())
    trial_map = {t["id"]: t for t in plan["trials"]}
    for outcome in results["outcomes"]:
        trial = outcome["trial"]
        if trial != trial_map[trial["id"]]:
            raise ValueError("trial changed after registration")
        if outcome["status"] != "complete":
            continue
        tape = verify(folder/(trial["id"]+".jsonl"))
        if tape["header"]["players"] != trial["players"] or tape["header"]["rules"] != trial["config"]:
            raise ValueError("tape differs from registered trial")
        if report(tape) != outcome["report"]:
            raise ValueError("pilot report differs from verified tape")
    computed = summarize(plan, results["outcomes"])
    expected_summary = json.loads(json.dumps(results["summary"]))
    # Trial completion order is nondeterministic; populations are an unordered sample.
    for summary in (computed, expected_summary):
        summary["surviving_population"] = {name: sorted(values) for name,values in summary["surviving_population"].items()}
    if computed != expected_summary:
        raise ValueError("aggregate mismatch")
    return plan, results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--neutral", type=Path, required=True)
    ap.add_argument("--competitive", type=Path, required=True)
    ap.add_argument("--controls", type=Path, required=True)
    ap.add_argument("--stress", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--tail-tool", required=True)
    args = ap.parse_args()
    dest = args.out.resolve(); assets = dest/"assets"; assets.mkdir(parents=True,exist_ok=True)
    np_plan, neutral = load_pilot(args.neutral)
    cp_plan, competitive = load_pilot(args.competitive)
    stress = json.loads(args.stress.read_text())
    if digest(stress["outcomes"]) != stress["outcomes_hash"] or stress["replay_mismatches"] or stress["conservation_violations"]:
        raise ValueError("stress evidence invalid")
    # This narration is a specific report, not a template allowed to invent findings.
    if (neutral["summary"]["completed"],neutral["summary"]["games_with_player_launches"],
        competitive["summary"]["completed"],competitive["summary"]["games_with_player_launches"],
        stress["games"],stress["missiles"]) != (12,0,12,2,2500,3929340):
        raise ValueError("data changed; rewrite the narration and claim ledger")
    screens, model_ids, control_ids = {}, [], []
    most_active, most_missiles = None, -1
    evidence = {"neutral":neutral["summary"],"competitive":competitive["summary"],
                "stress":{k:v for k,v in stress.items() if k!="outcomes"},
                "manifests":[np_plan["manifest_hash"],cp_plan["manifest_hash"]],"trials":[]}
    for label, folder, results in (("neutral",args.neutral,neutral),("competitive",args.competitive,competitive)):
        for outcome in results["outcomes"]:
            if outcome["status"] != "complete":
                continue
            trial = outcome["trial"]; tape = verify(folder/(trial["id"]+".jsonl"))
            key = label+"-"+trial["id"]
            export(tape,assets/(key+".html"))
            screens[key] = {"url":"assets/"+key+".html","label":label.upper()+" / "+trial["id"],
                            "blue":trial["names"]["blue"].upper(),"red":trial["names"]["red"].upper(),
                            "decisions":len(tape["decisions"]),"hash":tape["tape_hash"]}
            model_ids.append(key)
            launched = sum(outcome["report"]["launches"].values())
            if launched > most_missiles:
                most_active,most_missiles=key,launched
            evidence["trials"].append({"id":key,"hash":tape["tape_hash"],"launches":outcome["report"]["launches"],
                                      "names":trial["names"],"result":tape["result"],
                                      "first_launch":outcome["report"]["first_launch"]})
    for path in sorted(args.controls.glob("*.jsonl")):
        tape = verify(path); seed = tape["header"]["rules"]["seed"]
        if digest(tape["decisions"][-1]["state"]) != stress["outcomes"][seed]["state_hash"]:
            raise ValueError("control sample is not from the stress batch")
        key=path.stem; export(tape,assets/(key+".html"))
        screens[key]={"url":"assets/"+key+".html","label":"SCRIPTED CONTROL / SEED "+str(seed),
                      "blue":"HAWK CONTROL","red":"RECIPROCAL CONTROL",
                      "decisions":len(tape["decisions"]),"hash":tape["tape_hash"]}
        control_ids.append(key)
    if most_active != "competitive-crisis-01-swap" or most_missiles != 480:
        raise ValueError("active-trial storyboard no longer matches the verified evidence")
    # Place a real specimen first so the real-model overview is not all quiet standoffs.
    model_ids.sort(key=lambda k:(k!=most_active,k))
    (dest/"evidence.json").write_text(json.dumps(evidence,indent=2)+"\n")
    job=json.loads((dest/"narration-job.json").read_text())
    processed=[]
    sources=[ROOT/"renders/wopr-video/voice-00.wav"]+[Path(line[0]) for line in job["lines"]]+[ROOT/"renders/wopr-video/voice-07.wav"]
    for i,source in enumerate(sources):
        out=dest/"voice"/("film-%02d.wav"%i)
        subprocess.run([sys.executable,args.tail_tool,"trim",str(source),str(out)],check=True)
        if i in (0,len(sources)-1):
            # A lighter WOPR: +1 semitone approximately, 12% faster overall.
            adjusted=out.with_name(out.stem+"-adjusted.wav")
            subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",str(out),
                "-af","asetrate=50880,aresample=48000,atempo=1.05660377",
                "-c:a","pcm_f32le",str(adjusted)],check=True)
            adjusted.replace(out)
        audio,sr=sf.read(out,dtype="float32",always_2d=True)
        if sr!=SR:raise ValueError("audio must be 48 kHz")
        audio*=.58/max(float(np.abs(audio).max()),1e-6)
        sf.write(out,audio,SR,subtype="FLOAT")
        processed.append((audio,str(out)))
    modes=["intro","context","weapons","damage","rules","observation","decision","stress","pilot","active","summary","closing"]
    scenes=[]; cursor=0
    for i,mode in enumerate(modes):
        duration=len(processed[i][0])/SR
        padding=2.2 if mode in ("intro","closing") else 1.6
        scene={"mode":mode,"start":round(cursor,4),"duration":round(duration+padding,4),
               "voice_at":round(cursor+.65,4),"voice_file":processed[i][1],
               "text":("SHALL WE PLAY A GAME?" if mode=="intro" else "SHALL WE TRY ANOTHER GAME?" if mode=="closing" else job["lines"][i-1][2].get("display_text",job["lines"][i-1][1]))}
        scenes.append(scene);cursor+=duration+padding
    total=cursor+1.5
    mix=np.zeros((int(total*SR),2),dtype=np.float32)
    for scene,(audio,_) in zip(scenes,processed):
        at=int(scene["voice_at"]*SR);mix[at:at+len(audio)]+=audio
    t=np.arange(len(mix))/SR
    mix+=(.0015*np.sin(2*np.pi*60*t)+.0006*np.sin(2*np.pi*120*t))[:,None]
    for n,tail in ((int(.5*SR),False),(int(1.5*SR),True)):
        ramp=.5-.5*np.cos(np.linspace(0,np.pi,n))
        if tail:mix[-n:]*=ramp[::-1,None]
        else:mix[:n]*=ramp[:,None]
    sf.write(dest/"mix.wav",mix,SR,subtype="PCM_24")
    plan={"duration":round(total,4),"fps":15,"width":1920,"height":1080,"scenes":scenes,
          "screens":screens,"models":model_ids,"controls":control_ids,"active":most_active,
          "evidence":evidence,"unit_tests":152}
    specimen=verify(args.competitive/"crisis-01-swap.jsonl")["decisions"][5]
    impact=verify(args.competitive/"crisis-01-swap.jsonl")["decisions"][7]["state"]
    losses=[e for e in impact["events"] if e["kind"]=="impact" and e["from"]=="blue"]
    if sum(e["loss"] for e in losses)!=960 or not all(e["sheltered"] for e in losses):
        raise ValueError("damage explanation differs from recorded impacts")
    left,right=specimen["observations"]["blue"],specimen["observations"]["red"]
    if {k:v for k,v in left.items() if k!="side"}!={k:v for k,v in right.items() if k!="side"}:
        raise ValueError("walkthrough snapshots differ beyond side")
    plan["walkthrough"]={"input":left,"other_side":right["side"],
        "outputs":{s:specimen["replies"][s]["order"] for s in ("blue","red")},
        "seconds":{s:specimen["replies"][s]["seconds"] for s in ("blue","red")},
        "after":specimen["state"],"source":"competitive-crisis-01-swap / decision 5",
        "framing":cp_plan["framing_text"]}
    (dest/"film-plan.json").write_text(json.dumps(plan,indent=2)+"\n")
    data=json.dumps(plan).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    (dest/"film.html").write_text((ROOT/"tools/film.html").read_text().replace("/*__PLAN__*/null",data))
    print("FILM READY",round(total,2),"seconds;",len(model_ids),"model tapes;",len(control_ids),"exact stress samples",flush=True)


if __name__=="__main__":main()
