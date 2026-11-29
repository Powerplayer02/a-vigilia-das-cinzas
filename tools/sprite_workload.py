"""A fixed UI-only gallery fixture shared by phase6 and the sprite candidate."""
from vigilia.ui.widgets import Panel,Label,Sprite,Button
from vigilia.engine.sprite_atlas import NAMES
from vigilia.core.types import AppState
import hashlib
import json

CATALOG=('panel','button','ember','sword','axe','katana','staff','mace','shield','helm','armor','ring',
    'flask','shard','heart','stamina','soul','bleed','poison','frost','curse','healing','spell','map',
    'bonfire','player','settings','volume','controls','save','exit','back','confirm','chevron','levels',
    'credits','area_patio','area_forge','area_marsh','area_cathedral','area_ossuary','bar')
STATES=('normal','hover','pressed','disabled','focus','gamepad')


def region_catalog():
    """The same requested 247 variants on legacy and current production code."""
    result=[]
    for name in CATALOG:
        states=STATES if name=='button' else ('normal','focus','disabled')
        details=('large',) if name in ('panel','button','bar') else ('small','large')
        result.extend((name,detail,state) for detail in details for state in states)
    result.append(('ember','crest','normal'))
    return tuple(sorted(result))


def _open_gallery(game,key,rect):
    if game.flow.current not in (AppState.PLAYING,AppState.PAUSED):
        game._has_session=True;game.flow.transition(AppState.PLAYING)
    game.open_menu('inventory')
    game.menus.content.root.destroy()
    from types import SimpleNamespace
    root=Panel(game.ui_backend,key,rect,parent=None,color=(.035,.047,.055,1))
    game.menus.content=SimpleNamespace(tick=lambda:None,root=root)
    return root


def prepare_region_gallery(game):
    """All variants simultaneously; no per-frame cycling or texture generation."""
    from panda3d.core import TextureStage
    b=game.ui_backend;root=_open_gallery(game,'qa.regions',(16,16,1248,688))
    Label(b,'qa.regions.title','ATLAS / 247 REGIONS',(20,8,1208,32),parent=root.key,size=20)
    stage=TextureStage.get_default();resolved=[];mesh_ids=[]
    for i,(name,detail,state) in enumerate(region_catalog()):
        x,y=20+(i%19)*63,50+(i//19)*42
        width,height=(32,32*24/144) if name=='bar' else (32,32)
        key=f'qa.regions.icon.{i}'
        Sprite(b,key,name,(x,y,width,height),parent=root.key)
        path=b.sprites[key]
        if hasattr(b.atlas,'configure'):
            uv=b.atlas.uv(name,detail,state)
            left,right,bottom,top=uv
            path.set_tex_scale(stage,right-left,top-bottom);path.set_tex_offset(stage,left,bottom)
            path.set_tag('sprite-detail',detail);path.set_tag('sprite-state',state)
        else:uv=b.atlas.uv(name)
        resolved.append(tuple(uv));mesh_ids.append(int(path.node().get_geom(0).this))
        Label(b,f'qa.regions.caption.{i}',f'{i:03d} {name[:10]}',(x,y+32,61,10),parent=root.key,size=7)
    for i,state in enumerate(STATES):
        key='qa.regions.state.'+state
        button=Button(b,key,state,(20+i*201,630,190,40),lambda:None,parent=root.key,size=16,icon='')
        if state=='disabled':button.enable(False)
        if hasattr(b,'button_state'):
            b.button_state(key,hover=state=='hover',pressed=state=='pressed',focus=state in ('focus','gamepad'),gamepad=state=='gamepad')
        elif state in ('focus','gamepad'):button.focus(True)
    keys=[':'.join(row) for row in region_catalog()]
    return dict(kind='all247-v1',requested_region_keys=keys,regions_requested=len(keys),
        region_catalog_sha256=hashlib.sha256(json.dumps(keys,separators=(',',':')).encode()).hexdigest(),
        resolved_unique_uvs=len(set(resolved)),icons=len(CATALOG),buttons=6,states=list(STATES),
        actor_commands_sent=0,baseline_placeholder_icons=len(set(CATALOG)-set(NAMES)),
        _initial_mesh_ids=mesh_ids)


def gallery_report(game,descriptor):
    if descriptor.get('kind')!='all247-v1':return descriptor
    from panda3d.core import ColorScaleAttrib
    b=game.ui_backend;report={k:v for k,v in descriptor.items() if not k.startswith('_')}
    paths=[b.sprites[f'qa.regions.icon.{i}'] for i in range(descriptor['regions_requested'])]
    visible=[];outside=[]
    for key,path in zip(descriptor['requested_region_keys'],paths):
        bounds=path.get_tight_bounds(b.root)
        scale=path.get_net_state().get_attrib(ColorScaleAttrib)
        if not path.is_hidden() and (scale is None or scale.get_scale().w>0) and bounds is not None:
            low,high=bounds
            if low.x>=0 and high.x<=1280 and low.z>=-720 and high.z<=0:visible.append(key)
            else:outside.append(key)
    report.update(regions_visible=len(visible),visible_region_keys=visible,outside_viewport=outside,
        atlas_textures_bound=len({int(path.get_texture().this) for path in paths}),
        atlas_profile=getattr(b.atlas,'art_profile','legacy'),
        atlas_base_ram_bytes=len(b.atlas.texture.get_ram_image()),atlas_mip_levels=b.atlas.texture.get_num_ram_mipmap_images(),
        unique_geometry_buffers=len({int(path.node().get_geom(0).get_vertex_data().this) for path in paths}),
        same_meshes_at_end=descriptor['_initial_mesh_ids']==[int(path.node().get_geom(0).this) for path in paths])
    return report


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
