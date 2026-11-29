import importlib.util
from pathlib import Path
from types import SimpleNamespace
import random
import pytest
from vigilia.core.onboarding import Onboarding,TIP_IDS

spec=importlib.util.spec_from_file_location('ui_workload',Path(__file__).resolve().parents[1]/'tools/onboarding_workload.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def fixture():
    game=SimpleNamespace(_onboarding=Onboarding(),_transform=SimpleNamespace(position=None),hp=100,steps=0)
    ui=SimpleNamespace(_damage_slots=[['number'+str(i),0,0] for i in range(8)],cursor=0)
    def emit(amount,position):
        ui._damage_slots[ui.cursor][1]=.6;ui.cursor=(ui.cursor+1)%8
    ui.damage_number=emit;game.ui_backend=ui
    def frame(dt):
        game.steps+=1;game._onboarding.update(dt)
        for slot in ui._damage_slots:slot[1]=max(0,slot[1]-dt)
        return 'frame'
    game.frame=frame
    return game


def test_ui_stress_keeps_pool_bounded_and_forwards_one_frame_without_actor_commands():
    game=fixture();work=module.UIFeedbackWorkload(game);work.begin()
    for _ in range(7200):assert game.frame(1/60)=='frame'
    r=work.report()
    assert game.hp==100 and game.steps==7200 and r['actor_commands_sent']==0
    assert r['peak_active_labels']==8 and 1800<=r['numbers_emitted']<=1920
    assert r['shown_hints']==sorted(TIP_IDS)


def test_fixture_is_inert_until_measurement_starts():
    game=fixture();work=module.UIFeedbackWorkload(game)
    for _ in range(20):game.frame(.1)
    assert not work.shown and work.emitted==0 and game.steps==20


def test_fixture_cannot_claim_ui_coverage_on_an_older_backend():
    game=fixture();game.ui_backend._damage_slots=[]
    with pytest.raises(ValueError):module.UIFeedbackWorkload(game)
