"""Native all247 coverage proof; screenshots are correctness QA, never FPS acceptance."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from panda3d.core import Filename
from vigilia.core.config import Config
from vigilia.engine.app import ArenaApp
from vigilia.game import Game
from sprite_workload import prepare_region_gallery,gallery_report


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory(prefix='vigilia-regions-') as temp:
        app=ArenaApp(Config(vsync=False),window_type='offscreen')
        try:
            game=Game(app,Config(vsync=False),ROOT/'assets',save_path=Path(temp)/'save.sqlite3',settings_path=Path(temp)/'settings.toml',enemy_count=0)
            app.start(game);app.taskMgr.remove('vigilia-update')
            workload=prepare_region_gallery(game)
            for _ in range(20):game.frame(1/60,(0,0),(0,0))
            for _ in range(3):app.graphicsEngine.render_frame()
            report=gallery_report(game,workload)
            assert report['regions_requested']==report['regions_visible']==247 and not report['outside_viewport']
            assert report['atlas_textures_bound']==1 and report['same_meshes_at_end']
            image=args.output/'all-regions.png';assert app.win.save_screenshot(Filename.from_os_specific(str(image.resolve())))
            (args.output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
            print(json.dumps({k:v for k,v in report.items() if not k.endswith('_keys')},indent=2))
        finally:app.destroy()


if __name__=='__main__':main()
