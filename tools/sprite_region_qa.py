"""Six 300s uncapped all-region captures, AB/BA/AB, with identical measurement harness."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
from polish_qa import verify_reference,run,HARNESS
from check_sprite_region_performance import validate

ROOT=Path(__file__).resolve().parents[1]
PHASE6='2efb7a5d92445b4a91a4562aa33f82a17d54ae71'
CANDIDATE='627cedc0a805c584c08451a8ffeee5a6d72e53dc'


def plan(baseline,output,pair_index=None):
    cases=[]
    for i in (1,2,3):
        if pair_index is not None and pair_index!=i:continue
        order=('candidate','baseline') if i==2 else ('baseline','candidate')
        for kind in order:
            root=baseline if kind=='baseline' else ROOT;name=f'{kind}_{i:02d}'
            args=['--window-type','onscreen','--seconds','300','--warmup-seconds','15','--fps-cap','0','--abort-on-focus-loss',
                '--final-boss','--particles','500','--procedural-music','--procedural-sfx','--seed','37','--sprite-regions',
                '--capture-title',name,'--ready-file',str(output/(name+'.ready.json')),'--output',str(output/(name+'.json'))]
            cases.append(dict(name=name,command=[sys.executable,'-X','utf8',str(root/'tools/benchmark.py'),*args]))
    return cases


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline-root',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--pair-index',type=int,choices=(1,2,3),help='One10-minute block; aggregate all three blocks before gating')
    p.add_argument('--run',action='store_true');args=p.parse_args()
    baseline=args.baseline_root.resolve();output=args.output.resolve()
    if baseline==ROOT or output.exists():p.error('Use a separate frozen reference and a fresh output directory')
    reference=dict(baseline=verify_reference(baseline,ref=PHASE6),candidate=verify_reference(ROOT,ref=CANDIDATE),
        harness_sha256={name:hashlib.sha256((ROOT/'tools'/name).read_bytes()).hexdigest() for name in ('benchmark.py','sprite_workload.py','focus_probe.py')},
        pre_registered_primary='median(candidate three p95) minus median(baseline three p95)',budget_ms=1.5,
        instrumentation='perf_counter frame intervals only; no tail/PStats/cProfile/direct animation wrappers')
    cases=plan(baseline,output,args.pair_index)
    print(json.dumps(dict(reference=reference,cases=cases,minimum_capture_seconds=300*len(cases)),indent=2),flush=True)
    if not args.run:return
    for name in (*HARNESS,'sprite_workload.py','focus_probe.py'):shutil.copyfile(ROOT/'tools'/name,baseline/'tools'/name)
    run(cases,output,reference)
    reports={case['name']:json.loads((output/(case['name']+'.json')).read_text(encoding='utf8')) for case in cases}
    result=validate(reports) if args.pair_index is None else dict(passed=False,status='partial_three_blocks_required',release_acceptance=False)
    (output/'gate.json').write_text(json.dumps(result,indent=2),encoding='utf8');print(json.dumps(result,indent=2))
    if args.pair_index is None:raise SystemExit(0 if result['passed'] else 1)


if __name__=='__main__':main()
