"""Phase7.1 batch guard against frozen phase6; not a release acceptance claim."""
import math
import json
from check_animation_performance import validate as coverage_gate


def validate(reports):
    problems=[];invalid=False
    for name,r in reports.items():
        if (not r.get('eligible_fps_baseline') or not r.get('valid_sample') or r.get('window_type')!='onscreen'
            or r.get('unfocused_frames',0)!=0 or r.get('minimized_frames')!=0
            or r.get('qa_diagnostics') or r.get('pstats_connected') or r.get('gl_finish')
            or any(key in r for key in ('profile','tail_diagnostics','diagnostic_effects'))):
            problems.append(name+': invalid window or diagnostic sample')
        expected_scene='sprite_gallery' if 'gallery' in name else 'gameplay'
        cap=60 if name.endswith('_capped') else 0
        count=2000 if name=='coverage' else 500
        if (r.get('presentation_scene')!=expected_scene or r.get('fps_cap')!=cap or r.get('seconds',0)<(120 if name=='coverage' else 60)
            or r.get('warmup_seconds',0)<5 or r.get('particles_min_max')!=[count,count]
            or r.get('scenario')!='final_boss_20' or r.get('enemies')!=20 or r.get('audio_enabled') is not True
            or r.get('agile_movement_enabled') is not False or r.get('hud')!='full' or r.get('gc_mode')!='normal'
            or r.get('resolution')!=[1280,720] or type(r.get('benchmark_seed')) is not int):
            problems.append(name+': workload or duration mismatch')
        if expected_scene=='sprite_gallery':
            w=r.get('sprite_workload',{})
            if w.get('icons')!=42 or w.get('buttons')!=6 or w.get('actor_commands_sent')!=0:
                problems.append(name+': incomplete gallery')
        for field in ('median_frame_ms','p95_frame_ms','fps','max_frame_ms'):
            value=r.get(field)
            if type(value) not in (int,float) or not math.isfinite(value) or value<=0:
                problems.append(name+': invalid '+field);invalid=True
    if invalid:return dict(passed=False,problems=problems)
    signatures={json.dumps([r.get(k) for k in ('renderer','resolution','contact_shadow_quality','benchmark_seed','audio_enabled')]) for r in reports.values()}
    if len(signatures)!=1:problems.append('Hardware/workload settings differ')
    deltas={}
    for scene in ('gameplay','gallery'):
        base,candidate=reports['baseline_'+scene],reports['candidate_'+scene]
        deltas[scene]=dict(median_ms=round(candidate['median_frame_ms']-base['median_frame_ms'],4),
            p95_ms=round(candidate['p95_frame_ms']-base['p95_frame_ms'],4))
        if deltas[scene]['p95_ms']>1.5:problems.append(scene+': batch exceeds phase6 p95 +1.5ms; stop before next subphase')
        capped=reports['candidate_'+scene+'_capped']
        if capped['median_frame_ms']>16.7 or capped['fps']<59.5:problems.append(scene+': capped60 budget failed')
    if reports['candidate_gallery']['p95_frame_ms']>reports['candidate_gameplay']['p95_frame_ms']:
        problems.append('Gallery p95 exceeds gameplay p95')
    coverage=coverage_gate(reports['candidate_gameplay_capped'],reports['candidate_gameplay'],reports['coverage'],ui_layer=True,include_historical_target=False)
    problems.extend('coverage: '+p for p in coverage['problems'])
    return dict(passed=not problems,problems=problems,deltas=deltas,coverage=coverage,
        scope='Phase7.1 batch versus frozen phase6 only',release_acceptance=False,
        note='Final phase7.4 needs 300s x3 per condition; no statistical equivalence is established by this batch.')
