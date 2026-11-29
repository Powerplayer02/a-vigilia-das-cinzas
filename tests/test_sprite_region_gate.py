"""The long menu gate requires all regions, three real-duration captures and raw quantiles."""
import importlib.util
import math
from pathlib import Path
import sys
import pytest

TOOLS=Path(__file__).parents[1]/'tools';sys.path.insert(0,str(TOOLS))
spec=importlib.util.spec_from_file_location('region_gate',TOOLS/'check_sprite_region_performance.py')
gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
spec=importlib.util.spec_from_file_location('region_qa',TOOLS/'sprite_region_qa.py')
qa=importlib.util.module_from_spec(spec);spec.loader.exec_module(qa);sys.path.remove(str(TOOLS))


def reports(delta=.7):
    keys=[':'.join(row) for row in gate.region_catalog()];result={}
    for kind in ('baseline','candidate'):
        for i,offset in enumerate((0,.2,.1),1):
            value=10+offset+(delta if kind=='candidate' else 0)
            frames=math.ceil(300000/value)
            result[f'{kind}_{i:02d}']=dict(eligible_fps_baseline=True,valid_sample=True,window_type='onscreen',
                unfocused_frames=0,minimized_frames=0,seconds=round(frames*value/1000,3),warmup_seconds=5,
                fps_cap=0,vsync=False,presentation_scene='sprite_regions',scenario='final_boss_20',
                resolution=[1280,720],particles_min_max=[500,500],enemies=20,audio_enabled=True,gc_mode='normal',
                agile_movement_enabled=False,benchmark_seed=37,renderer='GPU',contact_shadow_quality='medium',
                source_build_id=kind,frames=frames,frame_times_ms=[value]*frames,median_frame_ms=value,p95_frame_ms=value,
                sprite_workload=dict(kind='all247-v1',regions_requested=247,regions_visible=247,
                    requested_region_keys=keys.copy(),visible_region_keys=keys.copy(),outside_viewport=[],
                    atlas_textures_bound=1,same_meshes_at_end=True,actor_commands_sent=0,
                    resolved_unique_uvs=247 if kind=='candidate' else 36))
    return result


def test_primary_is_declared_difference_of_three_run_medians_not_release_certification():
    result=gate.validate(reports())
    assert result['passed'] and result['primary_delta_p95_ms']==.7
    assert len(result['pairs'])==3 and result['release_acceptance'] is False
    assert result['noise_floor_assumed_ms'] is None and result['statistical_equivalence_claim'] is False


def test_more_than_one_point_five_ms_blocks_next_stage():
    assert not gate.validate(reports(1.6))['passed']


@pytest.mark.parametrize('field,value',(('seconds',299),('fps_cap',60),('vsync',True),('unfocused_frames',1),('tail_diagnostics',{})))
def test_short_capped_unfocused_or_intrusive_capture_cannot_pass(field,value):
    data=reports();data['candidate_01'][field]=value
    assert not gate.validate(data)['passed']


def test_missing_repetition_or_region_and_fabricated_summary_fail():
    data=reports();data.pop('baseline_03');assert not gate.validate(data)['passed']
    data=reports();data['candidate_02']['sprite_workload']['visible_region_keys'].pop()
    assert not gate.validate(data)['passed']
    data=reports();data['candidate_03']['p95_frame_ms']-=2
    assert not gate.validate(data)['passed']
    data=reports();data['candidate_03']['source_build_id']='changed'
    assert not gate.validate(data)['passed']


def test_plan_has_six_300s_captures_and_counterbalanced_order(tmp_path):
    cases=qa.plan(tmp_path/'baseline',tmp_path/'output')
    assert [c['name'] for c in cases]==['baseline_01','candidate_01','candidate_02','baseline_02','baseline_03','candidate_03']
    for case in cases:
        args=case['command']
        assert args[args.index('--seconds')+1]=='300' and '--sprite-regions' in args
        assert '--abort-on-focus-loss' in args and args[args.index('--warmup-seconds')+1]=='15'
        assert args[args.index('--capture-title')+1]==case['name']
        assert not any(flag in args for flag in ('--tail-diagnostics','--pstats-port','--profile','--animation-timing'))
    assert len(qa.plan(tmp_path/'baseline',tmp_path/'output',2))==2
