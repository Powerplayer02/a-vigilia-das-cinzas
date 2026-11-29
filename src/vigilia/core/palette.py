"""One presentation palette, also available when data/assets are absent."""

from pathlib import Path
from types import MappingProxyType
import math
import tomllib

DEFAULTS = {
    "ink": (.94, .90, .79, 1.), "muted": (.64, .68, .68, 1.),
    "gold": (.91, .69, .32, 1.), "border": (.50, .40, .25, 1.),
    "panel": (.035, .047, .055, .96), "surface": (.075, .09, .10, .98),
    "focus": (.24, .19, .105, 1.), "veil": (.012, .018, .025, .85),
    "hp": (.72, .19, .13, 1.), "stamina": (.38, .66, .44, 1.),
    "mana": (.34, .66, .83, 1.), "danger": (.34, .055, .04, 1.),
    "danger_focus": (.56, .10, .065, 1.),
}

THEME_DEFAULTS = {
    'bonfire': {'shadow':(.12,.045,.025,1.),'base':(.78,.27,.075,1.),'light':(1.,.76,.28,1.),'rim':(1.,.92,.66,1.),'metal':(.43,.30,.18,1.)},
    'combat': {'shadow':(.10,.075,.08,1.),'base':(.63,.21,.16,1.),'light':(.96,.61,.40,1.),'rim':(1.,.86,.65,1.),'metal':(.55,.60,.62,1.)},
    'magic': {'shadow':(.055,.08,.18,1.),'base':(.24,.46,.76,1.),'light':(.48,.85,.94,1.),'rim':(.86,.98,1.,1.),'metal':(.52,.48,.68,1.)},
    'enemy': {'shadow':(.055,.10,.095,1.),'base':(.36,.51,.37,1.),'light':(.73,.79,.44,1.),'rim':(.91,.90,.67,1.),'metal':(.43,.48,.45,1.)},
    'boss': {'shadow':(.13,.055,.075,1.),'base':(.57,.27,.37,1.),'light':(.86,.60,.41,1.),'rim':(1.,.90,.70,1.),'metal':(.60,.46,.38,1.)},
}


def load_palette(path: Path):
    if not path.is_file():
        return MappingProxyType(DEFAULTS.copy())
    document = tomllib.loads(path.read_text(encoding="utf8"))
    if document.get("version") != 1:
        raise ValueError("Unsupported UI palette version")
    colors = DEFAULTS.copy()
    for key, value in document.get("colors", {}).items():
        if key not in colors or not isinstance(value, list) or len(value) != 4 or any(
            isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not 0 <= v <= 1 for v in value
        ):
            raise ValueError(f"Invalid palette color: {key}")
        colors[key] = tuple(float(v) for v in value)
    return MappingProxyType(colors)


PALETTE = load_palette(Path(__file__).resolve().parents[3] / "data/palette.toml")


def load_themes(path: Path):
    document=tomllib.loads(path.read_text(encoding='utf8')) if path.is_file() else {}
    themes={}
    for name,defaults in THEME_DEFAULTS.items():
        colors=defaults.copy()
        for key,value in document.get('themes',{}).get(name,{}).items():
            if key not in colors or not isinstance(value,list) or len(value)!=4 or any(
                isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<=v<=1 for v in value):
                raise ValueError(f'Invalid theme color: {name}.{key}')
            colors[key]=tuple(float(v) for v in value)
        themes[name]=MappingProxyType(colors)
    unknown=set(document.get('themes',{}))-set(THEME_DEFAULTS)
    if unknown:raise ValueError('Unknown palette themes: '+', '.join(sorted(unknown)))
    return MappingProxyType(themes)


THEMES=load_themes(Path(__file__).resolve().parents[3]/'data/palette.toml')
