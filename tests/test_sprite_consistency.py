"""Refined atlas contracts: packed states, deterministic art and reusable geometry."""
from pathlib import Path
import hashlib
import ast
import numpy as np
import pytest
from panda3d.core import NodePath,TextureStage
from vigilia.engine.sprite_atlas import (SpriteAtlas,regions,build_rgba,PROFILES,
    BUTTON_STATES,NAMES,SIZE,GUTTER,profile_for_height)
from vigilia.core.palette import THEMES,THEME_DEFAULTS,load_themes
from vigilia.ui.map_view import AREA_ICONS


def test_every_sprite_has_three_states_and_buttons_have_six_without_overlapping_gutters():
    rects=regions()
    for name in NAMES:
        states={key.split(':')[2] for key in rects if key.startswith(name+':')}
        assert len(states)>=3
    assert {key.split(':')[2] for key in rects if key.startswith('button:')}==set(BUTTON_STATES)
    padded=[(x-GUTTER,y-GUTTER,w+2*GUTTER,h+2*GUTTER) for x,y,w,h in rects.values()]
    for i,(x,y,w,h) in enumerate(padded):
        assert 0<=x<x+w<=SIZE and 0<=y<y+h<=SIZE
        assert not any(x<xx+ww and x+w>xx and y<yy+hh and y+h>yy for xx,yy,ww,hh in padded[i+1:])


def test_profiles_share_uvs_but_have_distinct_seeded_detail_and_cached_item_sizes():
    hashes=[]
    for profile in PROFILES:
        pixels=build_rgba(profile=profile)
        hashes.append(hashlib.sha256(pixels.tobytes()).hexdigest())
        for name in NAMES:
            if name in ('panel','button','bar'):continue
            small=regions()[name+':small:normal'];large=regions()[name+':large:normal']
            assert small[2:]==(72,72) and large[2:]==(144,144)
    assert len(set(hashes))==3
    assert hashes[0]==hashlib.sha256(build_rgba(profile='1080p').tobytes()).hexdigest()
    assert hashes[0]!=hashlib.sha256(build_rgba(profile='1080p',seed=19).tobytes()).hexdigest()


def test_state_and_item_changes_keep_native_mesh_and_shared_texture():
    atlas=SpriteAtlas(Path(__file__).parents[1]/'assets/ui_atlas')
    path=atlas.attach(NodePath('root'),'button',(0,0,180,40),frame=True)
    geom=path.node().get_geom(0);data=geom.get_vertex_data();texture=atlas.texture.this
    offsets=[]
    for state in BUTTON_STATES:
        atlas.configure(path,'button',180,state=state)
        assert path.node().get_geom(0).this==geom.this and path.node().get_geom(0).get_vertex_data().this==data.this
        assert path.get_texture().this==texture
        offsets.append(tuple(path.get_tex_offset(TextureStage.get_default())))
    assert len(set(offsets))==6
    second=atlas.attach(NodePath('other'),'button',(12,30,180,40),frame=True)
    assert second.node().get_geom(0).this==geom.this
    assert tuple(second.get_pos())==(12,0,-30)


def test_committed_resolution_switches_and_state_changes_do_not_generate_pixels(monkeypatch):
    import vigilia.engine.sprite_atlas as module
    atlas=SpriteAtlas(Path(__file__).parents[1]/'assets/ui_atlas')
    identity=atlas.texture.this
    def forbidden(*args,**kwargs):raise AssertionError('Runtime sprite generation')
    monkeypatch.setattr(module,'build_rgba',forbidden)
    path=atlas.attach(NodePath('root'),'sword',(0,0,24,24))
    for height in (1080,1440,2160,1080):
        atlas.select_profile(height)
        for name in ('sword','axe','ring'):atlas.configure(path,name,24)
        assert atlas.source=='atlas' and atlas.texture.this==identity


def test_empty_assets_generate_only_at_boot_and_keep_the_placeholder_on_resize(tmp_path,monkeypatch):
    import vigilia.engine.sprite_atlas as module
    atlas=SpriteAtlas(tmp_path)
    original=bytes(atlas.texture.get_ram_image_as('RGBA'))
    def forbidden(*args,**kwargs):raise AssertionError('Atlas regenerated after boot')
    monkeypatch.setattr(module,'build_rgba',forbidden)
    for height in (1440,2160,720):atlas.select_profile(height)
    assert atlas.art_profile=='1080p' and atlas.source=='retained'
    assert bytes(atlas.texture.get_ram_image_as('RGBA'))==original


def test_button_press_returns_to_focus_and_disabled_state_wins():
    from vigilia.engine.ui import PandaUIBackend
    backend=PandaUIBackend.__new__(PandaUIBackend)
    backend.atlas=SpriteAtlas(Path(__file__).parents[1]/'assets/ui_atlas')
    path=backend.atlas.attach(NodePath('root'),'button',(0,0,180,40),frame=True)
    backend.rects={'button':(0,0,180,40)};backend._button_surfaces={'button':path};backend._button_icons={}
    backend._button_states={'button':dict(enabled=True,hover=False,pressed=False,focus=False,gamepad=False,state='normal')}
    backend._button_pulses={};backend._damage_active=False;backend._bar_active=set()
    backend._transition_age=.15;backend._panel_fades={};backend._closing_panels=[]
    backend.button_state('button',focus=True);backend.press_button('button')
    assert path.get_tag('sprite-state')=='pressed'
    backend.tick(.1)
    assert path.get_tag('sprite-state')=='focus' and not backend._button_pulses
    backend.button_state('button',enabled=False,hover=True);backend.press_button('button')
    assert path.get_tag('sprite-state')=='disabled' and not backend._button_pulses


@pytest.mark.parametrize('height,profile',((720,'1080p'),(1080,'1080p'),(1440,'1440p'),(2160,'4k')))
def test_profile_selection_is_based_on_window_resolution(height,profile):
    assert profile_for_height(height)==profile


def test_themes_validate_without_native_dependencies_and_all_five_areas_have_distinct_icons(tmp_path):
    assert {k:dict(v) for k,v in load_themes(tmp_path/'missing').items()}==THEME_DEFAULTS
    assert len(THEMES)==5 and all(5<=len(theme)<=7 for theme in THEMES.values())
    assert len(AREA_ICONS)==len(set(AREA_ICONS.values()))==5
    for text in ('[themes.magic]\nbase=[nan,0,0,1]','[themes.magic]\nbase=[true,0,0,1]','[themes.unknown]\nbase=[0,0,0,1]'):
        path=tmp_path/'bad.toml';path.write_text('version=1\n'+text)
        with pytest.raises(ValueError):load_themes(path)
    source=Path(__file__).parents[1]/'src/vigilia/core/palette.py'
    names=[alias.name for node in ast.walk(ast.parse(source.read_text())) if isinstance(node,ast.Import) for alias in node.names]
    assert not any(name.startswith(('panda3d','numpy','PIL')) for name in names)
