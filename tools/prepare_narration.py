"""Prepare provider speech text while preserving correct on-screen terminology."""
import argparse
import json
from pathlib import Path
import re

root=Path(__file__).resolve().parent
ap=argparse.ArgumentParser()
ap.add_argument('--out',type=Path,default=Path('renders/experiment'))
a=ap.parse_args()
job=json.loads((root/'experiment_narration.json').read_text())
fixes=json.loads((root/'pronunciations.json').read_text())
for line in job['lines']:
    line[0]=str((a.out/line[0]).resolve())
    display=line[1]
    for word,spoken in fixes.items():
        line[1]=re.sub(r'\b'+re.escape(word)+r'\b',spoken,line[1])
    if len(line)<3:line.append({})
    line[2]['display_text']=display
a.out.mkdir(parents=True,exist_ok=True)
(a.out/'narration-job.json').write_text(json.dumps(job,indent=2)+'\n')
print(a.out/'narration-job.json')
