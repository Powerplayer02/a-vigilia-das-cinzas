"""A fixed UI-only gallery fixture shared by phase6 and the sprite candidate."""
from vigilia.ui.widgets import Panel,Label,Sprite,Button
from vigilia.engine.sprite_atlas import NAMES
from vigilia.core.types import AppState

CATALOG=('panel','button','ember','sword','axe','katana','staff','mace','shield','helm','armor','ring',
    'flask','shard','heart','stamina','soul','bleed','poison','frost','curse','healing','spell','map',
    'bonfire','player','settings','volume','controls','save','exit','back','confirm','chevron','levels',
    'credits','area_patio','area_forge','area_marsh','area_cathedral','area_ossuary','bar')
STATES=('normal','hover','pressed','disabled','focus','gamepad')


def prepare_gallery(game):
    if game.flow.current not in (AppState.PLAYING,AppState.PAUSED):
        game._has_session=True
        game.flow.transition(AppState.PLAYING)
    game.open_menu('inventory')
    content=game.menus.content
    content.root.destroy()
    # Retain a no-op presentation object so the router cannot tick destroyed widgets.
    from types import SimpleNamespace
    game.menus.content=SimpleNamespace(tick=lambda:None,root=Panel(game.ui_backend,'qa.sprites',
        (410,138,672,466),parent='menu',color=(.035,.047,.055,1)))
    b=game.ui_backend;parent='qa.sprites'
    Label(b,'qa.sprites.title','ATLAS / 24 + 42 px',(14,6,640,32),parent=parent,size=20)
    for i,name in enumerate(CATALOG):
        x,y=14+(i%7)*92,46+(i//7)*58
        Sprite(b,f'qa.sprites.small.{i}',name,(x,y+12,24,24),parent=parent)
        Sprite(b,f'qa.sprites.large.{i}',name,(x+34,y,42,42),parent=parent)
        Label(b,f'qa.sprites.label.{i}',name,(x,y+42,90,16),parent=parent,size=10)
    buttons=[]
    for i,state in enumerate(STATES):
        key='qa.sprites.state.'+state
        button=Button(b,key,state,(14+i*106,410,100,36),lambda:None,parent=parent,size=12,icon='')
        if state=='disabled':button.enable(False)
        if hasattr(b,'button_state'):
            b.button_state(key,hover=state=='hover',pressed=state=='pressed',
                focus=state in ('focus','gamepad'),gamepad=state=='gamepad')
        elif state in ('focus','gamepad'):button.focus(True)
        buttons.append(button)
    return dict(kind='Fixed UI-only catalog over paused production arena',icons=len(CATALOG),
        icon_sizes=[24,42],buttons=len(buttons),states=list(STATES),
        baseline_placeholder_icons=len(set(CATALOG)-set(NAMES)),actor_commands_sent=0)
