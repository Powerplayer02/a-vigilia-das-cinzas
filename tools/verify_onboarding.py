"""Native accessibility/hint layout fixtures with isolated preferences/save."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from panda3d.core import Filename
from vigilia.core.config import Config
from vigilia.core.onboarding import TIP_IDS
from vigilia.core.types import AppState
from vigilia.core.settings import SettingsStore
from vigilia.engine.app import ArenaApp
from vigilia.game import Game


def verify(output,width=1280,height=720):
    output.mkdir(parents=True,exist_ok=True)
    app=ArenaApp(Config(width=width,height=height,vsync=False),window_type='offscreen')
    rows=[]
    try:
        with tempfile.TemporaryDirectory(prefix='vigilia-accessibility-') as temp:
            config=Config(width=width,height=height,vsync=False)
            game=Game(app,config,ROOT/'assets',save_path=Path(temp)/'save.sqlite3',
                settings_path=Path(temp)/'settings.toml',front_end=True,enemy_count=0)
            app.start(game);app.taskMgr.remove('vigilia-update')
            game._has_session=True;game.flow.transition(AppState.PLAYING)
            for _ in range(45):game.frame(1/60,(0,0),(0,0))
            b=game.ui_backend

            def option(key,delta=1):game._set_option(json.dumps(dict(key=key,delta=delta)))

            def capture(name,keys):
                b.root.set_alpha_scale(1)
                for _ in range(12):b.tick(1/60)
                for _ in range(3):app.graphicsEngine.render_frame()
                path=output/(name+'.png')
                assert app.win.save_screenshot(Filename.from_os_specific(str(path.resolve())))
                overflow=[]
                for key in keys:
                    label=b.label_paths[key];bounds=label.get_tight_bounds(b.nodes[key])
                    if bounds is None:continue
                    low,high=bounds;w,h=b.rects[key][2:]
                    if low.x < -2 or high.x>w+3 or -low.z>h+4:overflow.append(dict(key=key,box=[w,h],bounds=[low.x,high.x,-low.z]))
                rows.append(dict(screen=name,image=path.name,overflows=overflow))

            option('large_text');option('subtitle_size');option('subtitle_size')
            game.settings.set('hud_scale',1.5)
            from vigilia.core.events import SettingsChangedEvent
            game._on_settings_changed(SettingsChangedEvent(game.settings.options,('native_fixture',)))
            snapshot=game.build_snapshot()
            for language in ('pt_BR','en_US'):
                if language!=game.localizer.language:option('language')
                for tip in TIP_IDS:
                    game._onboarding.reset();game._trigger_hint(tip)
                    game._update_hints(.016,game._transform.position,visible=True)
                    capture(language+'-'+tip,('hud.tip.title','hud.tip.text'))
                    assert game.build_snapshot()==snapshot
                game._hint_panel.hide()
                game.flow.push(AppState.PAUSED)
                game.flow.push(AppState.OPTIONS)
                game.front.screen.select_category(4)
                capture(language+'-options-1',[key for key in b.labels if key.startswith('front.')])
                game.front.screen.turn_page(1)
                capture(language+'-options-2',[key for key in b.labels if key.startswith('front.')])
                game.flow.back()
                game.flow.back()
            game._hint_panel.hide()
            for scale in (.75,1.,1.25,1.5):
                game.settings.set('hud_scale',scale)
                game._on_settings_changed(SettingsChangedEvent(game.settings.options,('native_fixture',)))
                capture('hud-'+str(scale),('hud.hp_text','hud.stamina_text','hud.weapon'))
            for mode in ('protanopia','deuteranopia','tritanopia'):
                game.settings.set('vision_mode',mode)
                game._on_settings_changed(SettingsChangedEvent(game.settings.options,('native_fixture',)))
                capture('palette-'+mode,('hud.hp_text','hud.stamina_text'))
            keys=[slot[0] for slot in b._damage_slots]
            identities=[b.nodes[key].this for key in keys]
            for amount in range(10,26):b.damage_number(amount,game._transform.position)
            assert b._damage_active and len(keys)==8
            capture('floating-damage',keys)
            b.tick(1)
            assert identities==[b.nodes[key].this for key in keys] and not b._damage_active
            option('show_tips')
            game._update_hints(.016,game._transform.position,visible=True)
            assert not game._hint_panel.visible
            game._flush_hint_settings()
            loaded=SettingsStore(Path(temp)/'settings.toml',config)
            assert loaded.options.large_text and loaded.options.subtitle_size==3 and not loaded.options.show_tips
            result=dict(resolution=[width,height],rows=rows,snapshot_preserved=True,preferences_reloaded=True,
                scope='Native layout and persistence fixtures; hint triggers scripted, not human onboarding evaluation')
            (output/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
            problems=[x for x in rows if x['overflows']]
            print(json.dumps(dict(checks=len(rows),overflows=problems),ensure_ascii=False))
            if problems:raise AssertionError('Accessibility text overflow')
    finally:app.destroy()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--width',type=int,default=1280);p.add_argument('--height',type=int,default=720)
    args=p.parse_args();verify(args.output,args.width,args.height)
