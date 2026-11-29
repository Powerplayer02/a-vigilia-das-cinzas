from pathlib import Path
from dataclasses import replace
from types import SimpleNamespace

import pytest
from vigilia.core.onboarding import Onboarding,TIP_IDS
from vigilia.core.config import Config
from vigilia.core.settings import SettingsStore
from vigilia.core.locale import Localizer
from vigilia.core.types import Action
from vigilia.game import Game
from vigilia.ui.onboarding import HintPanel
from ui_fakes import BackendFake


@pytest.mark.parametrize('tip',TIP_IDS)
def test_each_hint_is_shown_once_and_queued_duplicates_do_not_repeat(tip):
    seen=[];hints=Onboarding(on_seen=seen.append,duration=.2)
    for _ in range(4):hints.trigger(tip)
    assert not seen
    assert hints.update(0)==tip and seen==[tip]
    assert hints.update(100,visible=False) is None
    assert hints.current==tip and hints.remaining==.2
    assert hints.update(.2) is None
    hints.trigger(tip)
    assert hints.update(.1) is None and seen==[tip]


def test_hints_do_not_run_while_disabled_and_pausing_preserves_queue():
    hints=Onboarding();hints.configure(False)
    for tip in TIP_IDS:hints.trigger(tip)
    assert not hints.pending and not hints.seen
    hints.configure(True)
    for tip in TIP_IDS:hints.trigger(tip)
    for tip in ('parry','boss','combat','bonfire','item','level'):
        assert hints.update(0)==tip
        assert hints.update(100,visible=False) is None
        for _ in range(24):hints.update(.25)
    assert hints.seen==set(TIP_IDS)


def test_seen_flags_do_not_write_during_gameplay_and_survive_explicit_flush(tmp_path):
    path=tmp_path/'settings.toml';store=SettingsStore(path,Config())
    hints=Onboarding(on_seen=store.remember_tip)
    hints.trigger('bonfire');hints.update(.01)
    assert not path.exists()
    store.flush_tips()
    loaded=SettingsStore(path,Config())
    assert loaded.options.seen_tips==('bonfire',)
    restored=Onboarding(loaded.options.seen_tips);restored.trigger('bonfire')
    assert restored.update(1) is None


def test_failed_hint_flush_keeps_pending_state_for_retry(tmp_path,monkeypatch):
    store=SettingsStore(tmp_path/'settings.toml',Config());store.remember_tip('parry')
    original=store.save
    with monkeypatch.context() as patch:
        patch.setattr(store,'save',lambda value: (_ for _ in ()).throw(OSError('disk')))
        with pytest.raises(OSError):store.flush_tips()
    assert store._tips_dirty and store.options.seen_tips==('parry',)
    store.flush_tips()
    assert SettingsStore(store.path,Config()).options.seen_tips==('parry',)


def test_rendered_hint_uses_actual_binding_and_hides_immediately(tmp_path):
    b=BackendFake();b.create('hud','panel',(0,0,1280,720))
    game=Game.__new__(Game);game._hint_panel=HintPanel(b)
    game._onboarding=Onboarding();game._shown_tip=None;game._tip_message=''
    game._bonfires=SimpleNamespace(nearby=lambda position:None)
    game.localizer=b.localizer;game._bindings=Config().bindings|{Action.ROLL:'alt-r'}
    game._onboarding.trigger('combat')
    game._update_hints(.01,None,visible=True)
    assert 'ALT+R' in b.nodes['hud.tip.text']['text']
    game._onboarding.configure(False)
    game._update_hints(.01,None,visible=True)
    assert not b.nodes['hud.tip']['visible']


def test_bonfire_advice_states_the_current_souls_rule():
    locale=Localizer(Path(__file__).resolve().parents[1]/'data/locale')
    message=locale.t('tips.bonfire',interact='F')
    assert 'preservadas' in message and 'salvar' in message


def test_parry_advice_interrupts_less_urgent_hint_in_the_next_render_and_resumes_it():
    displayed=[];hints=Onboarding(on_seen=displayed.append,duration=.5)
    hints.trigger('bonfire');assert hints.update(0)=='bonfire'
    hints.update(.1)
    hints.trigger('parry');assert hints.update(0)=='parry'
    hints.update(.25);assert hints.update(.25)=='bonfire'
    assert hints.remaining==pytest.approx(.4)
    assert displayed==['bonfire','parry']
