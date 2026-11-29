"""Batch acceptance cannot reuse instrumented captures or hide a +1.5ms regression."""
import copy
import importlib.util
from pathlib import Path
import sys
import pytest
from vigilia.engine.animation import WARMUP_CLIPS
from vigilia.model.enemies import ENEMIES
from vigilia.core.onboarding import TIP_IDS

TOOLS=Path(__file__).parents[1]/'tools';sys.path.insert(0,str(TOOLS))
spec=importlib.util.spec_from_file_location('sprite_gate',TOOLS/'check_sprite_performance.py')
gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate);sys.path.remove(str(TOOLS))


def reports():
    common=dict(eligible_fps_baseline=True,valid_sample=True,window_type='onscreen',unfocused_frames=0,
        minimized_frames=0,warmup_seconds=5,seconds=60,fps_cap=0,particles_min_max=[500,500],
        scenario='final_boss_20',enemies=20,audio_enabled=True,agile_movement_enabled=False,hud='full',
        gc_mode='normal',resolution=[1280,720],benchmark_seed=37,renderer='GPU',contact_shadow_quality='medium',
        median_frame_ms=6.5,p95_frame_ms=12.,max_frame_ms=30,fps=140,frames=2000)
    result={}
    for prefix in ('baseline','candidate'):
        for scene in ('gameplay','gallery'):
            r=dict(common,presentation_scene='sprite_gallery' if scene=='gallery' else 'gameplay')
            if scene=='gallery':r.update(p95_frame_ms=5.,sprite_workload=dict(icons=42,buttons=6,actor_commands_sent=0))
            result[prefix+'_'+scene]=r
    for scene in ('gameplay','gallery'):
        result['candidate_'+scene+'_capped']=dict(result['candidate_'+scene],fps_cap=60,median_frame_ms=16.666,fps=60)
    coverage=dict(common,presentation_scene='gameplay',seconds=120,particles_min_max=[2000,2000],
        particle_pool_capacity=2000,particle_admission_limit=2000,animation_direct_timing=True,
        enemy_profile_ids=list(ENEMIES),animation_workload=dict(seen={name:list(WARMUP_CLIPS) for name in ('player',*ENEMIES)}),
        animation_timing=dict(render_frames=2000,animation_total_median_ms_per_render=2.4,animation_total_p95_ms_per_render=3.2,
            direct_scopes={'particles':{'calls':2000}}),ui_feedback_workload=dict(floating_labels_capacity=8,peak_active_labels=8,
                shown_hints=list(TIP_IDS),numbers_emitted=1920,actor_commands_sent=0))
    coverage['animation_workload']['seen']['boss:fixture']=[f'{phase}:{clip}' for phase in (1,2,3) for clip in WARMUP_CLIPS]
    result['coverage']=coverage
    return result


def test_valid_batch_is_explicitly_not_final_release_acceptance():
    result=gate.validate(reports())
    assert result['passed'] and result['release_acceptance'] is False


@pytest.mark.parametrize('scene',('gameplay','gallery'))
def test_more_than_one_point_five_ms_stops_the_next_subphase(scene):
    data=reports();data['candidate_'+scene]['p95_frame_ms']+=1.5001
    assert not gate.validate(data)['passed']


@pytest.mark.parametrize('field,value',(('tail_diagnostics',{}),('unfocused_frames',1),('seconds',30),('presentation_scene','gameplay'),('p95_frame_ms',float('nan'))))
def test_invalid_or_diagnostic_menu_cannot_pass(field,value):
    data=reports();data['candidate_gallery'][field]=value
    assert not gate.validate(data)['passed']


def test_incomplete_catalog_or_a_51ms_stress_frame_cannot_pass():
    for field,value in (('max_frame_ms',51),('particles_min_max',[1500,2000])):
        data=reports();data['coverage'][field]=value
        assert not gate.validate(data)['passed']
    data=reports();data['candidate_gallery']['sprite_workload']['icons']=41
    assert not gate.validate(data)['passed']
