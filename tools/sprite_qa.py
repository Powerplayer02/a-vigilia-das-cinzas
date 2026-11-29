"""Prepare/run the phase7.1 batch sequentially against verified phase6."""
import argparse
import json
from pathlib import Path
import shutil
import sys
from polish_qa import verify_reference,run,HARNESS
from check_sprite_performance import validate

ROOT=Path(__file__).resolve().parents[1]
PHASE6='2efb7a5d92445b4a91a4562aa33f82a17d54ae71'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline-root',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--run',action='store_true')
    args=p.parse_args();baseline=args.baseline_root.resolve();output=args.output.resolve()
    if baseline==ROOT or output.exists():p.error('Use a frozen reference and a new output directory')
    reference=verify_reference(baseline,ref=PHASE6)
    common=['--window-type','onscreen','--warmup-seconds','5','--final-boss','--particles','500',
        '--procedural-music','--procedural-sfx','--seed','37','--animation-timing']
    cases=[]
    for scene in ('gameplay','gallery'):
        for prefix,root in (('baseline',baseline),('candidate',ROOT)):
            name=prefix+'_'+scene
            extra=['--sprite-gallery'] if scene=='gallery' else []
            cases.append(dict(name=name,command=[sys.executable,'-X','utf8',str(root/'tools/benchmark.py'),*common,'--seconds','60',*extra,'--output',str(output/(name+'.json'))]))
    for scene in ('gameplay','gallery'):
        name='candidate_'+scene+'_capped'
        extra=['--sprite-gallery'] if scene=='gallery' else []
        cases.append(dict(name=name,command=[sys.executable,'-X','utf8',str(ROOT/'tools/benchmark.py'),*common,
            '--seconds','60','--fps-cap','60',*extra,'--output',str(output/(name+'.json'))]))
    stress=[*common];stress[stress.index('--particles')+1]='2000'
    cases.append(dict(name='coverage',command=[sys.executable,'-X','utf8',str(ROOT/'tools/benchmark.py'),*stress,
        '--seconds','120','--animation-coverage','--all-enemy-profiles','--ui-feedback-coverage','--output',str(output/'coverage.json')]))
    print(json.dumps(dict(reference=reference,cases=cases),indent=2),flush=True)
    if not args.run:return
    for name in (*HARNESS,'sprite_workload.py'):shutil.copyfile(ROOT/'tools'/name,baseline/'tools'/name)
    run(cases,output,reference)
    reports={c['name']:json.loads((output/(c['name']+'.json')).read_text(encoding='utf8')) for c in cases}
    result=validate(reports);(output/'gate.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps(result,indent=2));raise SystemExit(0 if result['passed'] else 1)


if __name__=='__main__':main()
