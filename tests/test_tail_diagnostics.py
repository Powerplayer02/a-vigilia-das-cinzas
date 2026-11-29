from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
from types import SimpleNamespace as NS
import gc
import pytest

spec=spec_from_file_location('tail_diagnostics',Path(__file__).parents[1]/'tools/tail_diagnostics.py')
mod=module_from_spec(spec);spec.loader.exec_module(mod)


class Label:
    def __init__(self):self.value='old'
    def get_text(self):return self.value


def make():
    now=[0.];label=Label();tasks={}
    backend=NS(labels={'hud.tip.text':label},_bar_active=set(),_panel_fades={},_closing_panels=[],_transition_age=1,
        _damage_slots=[],text=lambda key,value:setattr(label,'value',value),tick=lambda dt:None)
    def step():now[0]+=.001
    game=NS(_fixed_step=step,_renderer=NS(),ui_backend=backend,_polish=NS(shake_frames=0,flash_remaining=0,duration=0))
    def frame():game._fixed_step();backend.text('hud.tip.text','new');backend.tick(.016)
    game.frame=frame
    app=NS(taskMgr=NS(add=lambda f,name,sort:tasks.update({name:f}),remove=lambda name:tasks.pop(name,None)))
    diag=mod.TailDiagnostics(game,app,1,clock=lambda:now[0])
    return diag,game,now,NS(cont='cont')


def test_context_is_attached_to_the_completed_render_not_the_next_frame():
    d,g,now,task=make()
    try:
        d.begin();d.interval(.100)  # Warmup render is deliberately partial.
        g.frame();d.before_render(task);now[0]+=.002;d.after_render(task)
        d.interval(.010)
        # The next frame does nothing and must not inherit text/step counters.
        d.before_render(task);now[0]+=.001;d.after_render(task);d.interval(.020)
        r=d.report()
        assert r['intervals_ms']==[10.,20.]
        assert r['columns']['fixed_steps']==[1.,0.]
        assert r['columns']['text_changes']==[1.,0.]
        assert r['columns']['render_ms']==pytest.approx([2.,1.])
        assert r['text_changes_by_key']=={'hud.tip.text':1}
        assert r['wall_scopes']['render_ms']['all']['median_ms']==pytest.approx(1.5)
        assert r['eligible_fps_baseline'] is False
    finally:d.close()


def test_second_shake_frame_is_marked_even_when_counter_reaches_zero():
    d,g,now,task=make()
    try:
        g._polish.shake_frames=1
        # Invoke the wrapped frame; its original's UI tick consumes the shake.
        d.backend.tick=lambda dt:setattr(g._polish,'shake_frames',0)
        d.begin();d.interval(.1);g.frame();d.before_render(task);d.after_render(task);d.interval(.01)
        assert d.report()['columns']['shake']==[1.]
    finally:d.close()


def test_close_restores_callbacks_and_same_text_does_not_count_as_a_change():
    callbacks=len(gc.callbacks)
    d,g,now,task=make()
    original=d.originals[0][2]
    d.begin();d.interval(.1)
    d.backend.text('hud.tip.text','old')
    d.before_render(task);d.after_render(task);d.interval(.01)
    r=d.report();d.close()
    assert r['totals']['text_requests']==1 and r['totals']['text_changes']==0
    assert len(gc.callbacks)==callbacks and g.frame is original


def test_per_label_counts_exclude_partial_warmup_and_unrendered_final_updates():
    d,g,now,task=make()
    try:
        d.begin();d.backend.text('hud.tip.text','partial');d.interval(.1)
        g.frame();d.before_render(task);d.after_render(task);d.interval(.01)
        d.backend.text('hud.tip.text','not yet rendered')
        report=d.report()
        assert report['text_changes_by_key']=={'hud.tip.text':1}
        assert sum(report['text_changes_by_key'].values())==report['totals']['text_changes']==1
    finally:d.close()
