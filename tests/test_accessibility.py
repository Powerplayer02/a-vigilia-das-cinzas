from types import SimpleNamespace
from dataclasses import replace
from pathlib import Path

import pytest
from panda3d.core import NodePath
from vigilia.core.config import Config,load_config
from vigilia.core.settings import SettingsStore
from vigilia.core.types import Action,HeldState
from vigilia.engine.input import InputManager,InputMode
from vigilia.engine.polish import PresentationPolish
from vigilia.core.mathx import Vec3
from vigilia.ui.hud import HUD,VISION_VITALS
from ui_fakes import BackendFake,QueryFake


@pytest.mark.parametrize('key,value',(('hud_scale',.75),('hud_scale',1.25),('shake_strength',0),
    ('shake_strength',.5),('show_tips',False),('reduce_flashes',True),('large_text',True),
    ('vision_mode','protanopia'),('vision_mode','deuteranopia'),('vision_mode','tritanopia'),
    ('run_mode','toggle'),('block_mode','toggle'),('lock_mode','hold'),('subtitle_size',3)))
def test_accessibility_options_roundtrip_atomically(key,value,tmp_path):
    p=tmp_path/'settings.toml';store=SettingsStore(p,Config());store.set(key,value)
    assert getattr(SettingsStore(p,Config()).options,key)==value


@pytest.mark.parametrize('key,value',(('hud_scale',.74),('hud_scale',1.51),('show_tips',1),
    ('reduce_flashes','yes'),('vision_mode','other'),('run_mode','auto'),('subtitle_size',True),('subtitle_size',4)))
def test_invalid_accessibility_value_does_not_replace_preferences(key,value,tmp_path):
    p=tmp_path/'settings.toml';store=SettingsStore(p,Config());store.set('show_tips',False);before=p.read_bytes()
    with pytest.raises(ValueError):store.set(key,value)
    assert before==p.read_bytes()


@pytest.mark.parametrize('action,key',((Action.RUN,'shift'),(Action.BLOCK,'control')))
def test_toggle_handles_repeat_release_second_press_and_focus_loss(action,key):
    manager=InputManager();manager.configure_modes(run='toggle',block='toggle')
    manager.key(key,True);manager.key(key,True);manager.key(key,False)
    assert action in manager.held().actions
    manager.key(key,True);manager.key(key,False)
    assert action not in manager.held().actions
    manager.key(key,True);manager.key(key,False);manager.reset()
    assert action not in manager.held().actions


def test_pause_clears_toggle_and_suppresses_a_still_held_key():
    manager=InputManager();manager.configure_modes(block='toggle');manager.key('control',True)
    manager.set_mode(InputMode.MENU);manager.set_mode(InputMode.GAMEPLAY)
    assert Action.BLOCK not in manager.held().actions
    manager.key('control',False);manager.key('control',True)
    assert Action.BLOCK in manager.held().actions


def test_hold_defaults_and_rebound_toggle_remain_distinct():
    manager=InputManager();manager.key('shift',True);manager.key('shift',False)
    assert Action.RUN not in manager.held().actions
    manager.configure_modes(run='toggle');manager.rebind(Action.RUN,'t')
    manager.key('shift',True)
    assert Action.RUN not in manager.held().actions
    manager.key('t',True);manager.key('t',False)
    assert Action.RUN in manager.held().actions


@pytest.mark.parametrize('mode',VISION_VITALS)
def test_accessible_vital_colors_keep_distinct_icons_and_labels(mode):
    backend=BackendFake();hud=HUD(backend,QueryFake());hud.accessibility(.75,False,mode);hud.tick()
    assert backend.nodes['hud.hp.fill']['color']!=backend.nodes['hud.stamina.fill']['color']
    assert backend.nodes['hud.hp_icon']['sprite']=='heart'
    assert backend.nodes['hud.stamina_icon']['sprite']=='stamina'
    assert 'HP' in backend.nodes['hud.hp_text']['text'] or 'VITALIDADE' in backend.nodes['hud.hp_text']['text']


def test_zero_shake_and_reduced_flashes_leave_camera_unchanged():
    app=SimpleNamespace(render2d=NodePath('screen'),win=SimpleNamespace(get_x_size=lambda:1280))
    polish=PresentationPolish(app);polish.set_strength(0);polish.set_flash_reduction(True)
    polish.damage_feedback()
    pose=SimpleNamespace(position=Vec3(0,-6,3),look_at=Vec3(0,0,1))
    assert polish.update(pose,.016) is pose
    assert polish.damage_overlay.is_hidden() and polish.shake_frames==0


def test_config_exposes_real_accessibility_defaults():
    config=load_config(Path(__file__).resolve().parents[1]/'data/config.toml')
    assert config.accessibility_defaults['show_tips'] is True
    assert config.accessibility_defaults['lock_mode']=='toggle'


@pytest.mark.parametrize('hold,pressed,cleared',((True,False,True),(True,True,False),(False,False,False)))
def test_lock_hold_releases_on_key_up_without_changing_toggle_default(hold,pressed,cleared):
    from vigilia.game import Game
    g=Game.__new__(Game);g._target=object();g._hold_lock=hold;calls=[]
    g._camera=SimpleNamespace(set_target=calls.append)
    g.input=SimpleNamespace(held=lambda:HeldState(frozenset({Action.LOCK_ON}) if pressed else frozenset()))
    g._sync_hold_lock()
    assert (g._target is None)==cleared
    assert calls==([None] if cleared else [])
