"""Generate the original UI atlas; no downloaded assets or new dependencies."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from vigilia.engine.sprite_atlas import write_atlas,PROFILES

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'assets/ui_atlas')
    parser.add_argument('--profile',choices=(*PROFILES,'all'),default='all')
    parser.add_argument('--seed',type=int,default=17)
    args=parser.parse_args()
    profiles=PROFILES if args.profile=='all' else (args.profile,)
    reports=[write_atlas(args.output,profile=profile,seed=args.seed) for profile in profiles]
    print(json.dumps([dict(profile=r['profile'],size=r['size'],regions=len(r['regions']),sha256=r['png_sha256']) for r in reports],indent=2))
