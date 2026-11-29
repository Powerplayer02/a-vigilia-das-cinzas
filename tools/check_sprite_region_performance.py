"""300s x3 paired menu gate; primary delta is median(p95 candidate) minus median(p95 phase6)."""
import argparse
import json
import math
from pathlib import Path
import statistics
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from sprite_workload import region_catalog

EXPECTED={f'{kind}_{i:02d}' for i in (1,2,3) for kind in ('baseline','candidate')}


def validate(reports):
    problems=[]
    if set(reports)!=EXPECTED:
        return dict(passed=False,problems=['Exactly three baseline and three candidate captures are required'],release_acceptance=False)
    catalog={':'.join(row) for row in region_catalog()}
    for name,r in reports.items():
        if (not r.get('eligible_fps_baseline') or not r.get('valid_sample') or r.get('window_type')!='onscreen'
            or r.get('unfocused_frames',0)!=0 or r.get('minimized_frames')!=0
            or r.get('pstats_connected') or r.get('gl_finish') or r.get('qa_diagnostics')
            or any(k in r for k in ('profile','tail_diagnostics','diagnostic_effects'))):
            problems.append(name+': invalid window or intrusive diagnostics')
        if (r.get('seconds',0)<300 or r.get('warmup_seconds',0)<5 or r.get('fps_cap')!=0 or r.get('vsync') is not False
            or r.get('presentation_scene')!='sprite_regions' or r.get('scenario')!='final_boss_20'
            or r.get('resolution')!=[1280,720] or r.get('particles_min_max')!=[500,500]
            or r.get('enemies')!=20 or r.get('audio_enabled') is not True or r.get('gc_mode')!='normal'
            or r.get('agile_movement_enabled') is not False or type(r.get('benchmark_seed')) is not int):
            problems.append(name+': wrong duration, cap or workload')
        w=r.get('sprite_workload',{})
        if (w.get('kind')!='all247-v1' or w.get('regions_requested')!=247 or w.get('regions_visible')!=247
            or len(w.get('requested_region_keys',()))!=247 or len(w.get('visible_region_keys',()))!=247
            or set(w.get('requested_region_keys',()))!=catalog or set(w.get('visible_region_keys',()))!=catalog
            or w.get('outside_viewport') or w.get('atlas_textures_bound')!=1 or w.get('same_meshes_at_end') is not True
            or w.get('actor_commands_sent')!=0):problems.append(name+': not all247 regions visible in one atlas')
        if name.startswith('candidate') and w.get('resolved_unique_uvs')!=247:
            problems.append(name+': candidate does not bind every distinct region')
        values=r.get('frame_times_ms',[])
        if (not values or r.get('frames')!=len(values)
            or any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in values)):
            problems.append(name+': raw frame samples missing or invalid');continue
        ordered=sorted(values);median=statistics.median(ordered);p95=ordered[math.ceil(.95*len(ordered))-1]
        for key,actual in (('median_frame_ms',median),('p95_frame_ms',p95)):
            value=r.get(key)
            if type(value) not in (int,float) or not math.isfinite(value) or abs(value-actual)>.0001:
                problems.append(name+': summary does not match raw '+key)
        if abs(sum(values)/1000-r.get('seconds',0))>.002:problems.append(name+': raw sample duration mismatch')
    signatures={json.dumps([r.get(k) for k in ('renderer','resolution','benchmark_seed','contact_shadow_quality','audio_enabled')]) for r in reports.values()}
    if len(signatures)!=1:problems.append('Hardware/workload settings differ')
    for kind in ('baseline','candidate'):
        ids={reports[f'{kind}_{i:02d}'].get('source_build_id') for i in (1,2,3)}
        if len(ids)!=1 or not next(iter(ids)):problems.append(kind+': source changed or identity missing across repetitions')
    if problems:return dict(passed=False,problems=problems,release_acceptance=False)
    groups={kind:[reports[f'{kind}_{i:02d}']['p95_frame_ms'] for i in (1,2,3)] for kind in ('baseline','candidate')}
    medians={kind:statistics.median(values) for kind,values in groups.items()}
    delta=medians['candidate']-medians['baseline']
    if delta>1.5:problems.append('Candidate median of three p95 values exceeds phase6 by more than1.5ms; stop before7.2')
    pairs=[dict(repetition=i,baseline_p95_ms=groups['baseline'][i-1],candidate_p95_ms=groups['candidate'][i-1],
        delta_p95_ms=round(groups['candidate'][i-1]-groups['baseline'][i-1],6)) for i in (1,2,3)]
    return dict(passed=not problems,problems=problems,primary_method=__doc__,p95_by_condition=groups,
        median_p95_ms=medians,primary_delta_p95_ms=round(delta,6),pairs=pairs,
        observed_p95_range_ms={kind:round(max(v)-min(v),6) for kind,v in groups.items()},
        scope='Phase7.1 all247 menu gate against phase6; not final release',release_acceptance=False,
        statistical_equivalence_claim=False,noise_floor_assumed_ms=None)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--directories',type=Path,nargs='+',required=True)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args();reports={}
    for directory in args.directories:
        for name in EXPECTED:
            path=directory/(name+'.json')
            if not path.exists():continue
            if name in reports:raise ValueError('Duplicate capture: '+name)
            reports[name]=json.loads(path.read_text(encoding='utf8'))
    result=validate(reports);args.output.write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps(result,indent=2));raise SystemExit(0 if result['passed'] else 1)
