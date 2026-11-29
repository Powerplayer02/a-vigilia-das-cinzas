"""Prepare or run sequential native phase7.0 controls; never closes other apps."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

from check_render_performance import validate as compare
from check_animation_performance import validate as coverage_gate

ROOT=Path(__file__).resolve().parents[1]
PHASE5='97ac4ae09cd0939484a9ba6bf361331c488a08b6'
HARNESS=('benchmark.py','tail_diagnostics.py','animation_timing.py','animation_workload.py')


def verify_reference(root,ref=PHASE5):
    """Compare normalized production sources/data with the accepted Git checkpoint."""
    payload=subprocess.check_output(['git','archive',ref,'src','data','main.py'],cwd=ROOT)
    digest=hashlib.sha256();paths=set()
    with tarfile.open(fileobj=io.BytesIO(payload)) as archive:
        for member in archive:
            if not member.isfile():continue
            paths.add(member.name)
            expected=archive.extractfile(member).read().replace(b'\r\n',b'\n')
            path=root/member.name
            if not path.is_file() or path.read_bytes().replace(b'\r\n',b'\n')!=expected:
                raise ValueError('Phase5 reference differs: '+member.name)
            digest.update(member.name.encode()+b'\0'+expected+b'\0')
    extra={str(p.relative_to(root)).replace('\\','/') for p in (root/'src').rglob('*.py')}-paths
    if extra:raise ValueError('Unexpected reference modules: '+', '.join(sorted(extra)))
    return dict(commit=ref,normalized_source_data_sha256=digest.hexdigest(),files=len(paths),
        scope='Tracked src/data/main.py; generated assets and harness are not included')


def plan(baseline,output,suite):
    common=['--window-type','onscreen','--warmup-seconds','5','--final-boss',
        '--particles','500','--procedural-music','--procedural-sfx','--seed','37']
    cases=[]
    if suite=='diagnostic':
        specs=[('phase5-tail',baseline,None),('phase6-tail',ROOT,'full'),
            *[('phase6-'+effect,ROOT,effect) for effect in ('no-flash','no-shake','no-hints','no-feedback')]]
        for name,root,effect in specs:
            args=[*common,'--seconds','30','--tail-diagnostics']
            if effect:args+=['--diagnostic-effects',effect]
            cases.append((name,root,args))
    else:
        for kind,cap in (('capped',60),('uncapped',0)):
            for prefix,root in (('baseline',baseline),('candidate',ROOT)):
                cases.append((prefix+'_'+kind,root,[*common,'--seconds','60',
                    '--fps-cap',str(cap),'--animation-timing']))
        coverage=[*common,'--seconds','120','--animation-timing','--animation-coverage',
            '--all-enemy-profiles','--ui-feedback-coverage']
        coverage[coverage.index('--particles')+1]='2000'
        cases.append(('candidate_coverage',ROOT,coverage))
    return [dict(name=name,command=[sys.executable,'-X','utf8',str(root/'tools/benchmark.py'),
        *args,'--output',str(output/(name+'.json'))]) for name,root,args in cases]


def run(cases,output,reference=None):
    # A new directory preserves failed/interrupted runs instead of overwriting evidence.
    output.mkdir(parents=True,exist_ok=False)
    manifest=dict(status='running',cases=cases,reference=reference)
    if reference is not None:
        (output/'reference.json').write_text(json.dumps(reference,indent=2),encoding='utf8')
    path=output/'run.json'
    def save():path.write_text(json.dumps(manifest,indent=2),encoding='utf8')
    save()
    try:
        for case in cases:
            manifest['current']=case['name'];save()
            print('Starting '+case['name'],flush=True)
            with (output/(case['name']+'.log')).open('w',encoding='utf8') as log:
                subprocess.run(case['command'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
            report=json.loads((output/(case['name']+'.json')).read_text(encoding='utf8'))
            diagnostic='tail_diagnostics' in report
            if (not report.get('valid_sample') or report.get('minimized_frames')!=0
                or report.get('unfocused_frames',0)!=0
                or (not diagnostic and not report.get('eligible_fps_baseline'))):
                raise RuntimeError('Invalid window/sample: '+case['name'])
            case['completed']=True;save()
        manifest['status']='completed';save()
    except BaseException as error:
        manifest.update(status='interrupted_or_failed',error=str(error));save()
        raise


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline-root',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True,help='New directory for this run')
    parser.add_argument('--suite',choices=('diagnostic','acceptance'),required=True)
    parser.add_argument('--run',action='store_true',help='Without this flag, only verify reference and print the plan')
    args=parser.parse_args()
    baseline=args.baseline_root.resolve();output=args.output.resolve()
    if baseline==ROOT:parser.error('Reference must be a separate frozen phase5 directory')
    reference=verify_reference(baseline)
    if output.exists():parser.error('Output already exists; select a fresh directory to preserve evidence')
    cases=plan(baseline,output,args.suite)
    print(json.dumps(dict(suite=args.suite,reference=reference,cases=cases),indent=2),flush=True)
    if not args.run:return
    for name in HARNESS:shutil.copyfile(ROOT/'tools'/name,baseline/'tools'/name)
    run(cases,output,reference)
    if args.suite=='acceptance':
        reports={case['name']:json.loads((output/(case['name']+'.json')).read_text(encoding='utf8')) for case in cases}
        controlled=compare({key:value for key,value in reports.items() if key!='candidate_coverage'},polish=True)
        coverage=coverage_gate(reports['candidate_capped'],reports['candidate_uncapped'],reports['candidate_coverage'],
            ui_layer=True,include_historical_target=False)
        historical=coverage_gate(reports['candidate_capped'],reports['candidate_uncapped'],reports['candidate_coverage'],ui_layer=True)
        result=dict(passed=controlled['passed'] and coverage['passed'],controlled=controlled,
            coverage=coverage,historical_separate=historical)
        (output/'gate.json').write_text(json.dumps(result,indent=2),encoding='utf8')
        print(json.dumps(result,indent=2))
        raise SystemExit(0 if result['passed'] else 1)


if __name__=='__main__':main()
