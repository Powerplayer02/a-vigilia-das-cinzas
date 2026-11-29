"""Original vector-drawn UI sprites packed in one mipmapped RGBA texture.

No display, font or external art is needed to build the deterministic fallback.
Cells have extruded gutters; nine-slice frames preserve corner proportions.
"""

import hashlib
import json
from pathlib import Path
import struct
import zlib
from functools import lru_cache

import numpy as np
from panda3d.core import (Filename, Texture, Geom, GeomNode, GeomVertexData,
    GeomVertexFormat, GeomVertexWriter, GeomTriangles, TransparencyAttrib, TextureStage)

from vigilia.core.palette import PALETTE, THEMES

REVISION, SIZE, CELL, GUTTER = 2, 2048, 128, 4
PROFILES=('1080p','1440p','4k')
ICON_STATES=('normal','focus','disabled')
BUTTON_STATES=('normal','hover','pressed','disabled','focus','gamepad')
NAMES = ("panel", "button", "ember", "sword", "axe", "katana", "staff", "mace",
    "shield", "helm", "armor", "ring", "flask", "shard", "heart", "stamina",
    "soul", "bleed", "poison", "frost", "curse", "healing", "spell", "map",
    "bonfire", "player", "settings", "volume", "controls", "save", "exit",
    "back", "confirm", "chevron", "levels", "credits",'area_patio','area_forge',
    'area_marsh','area_cathedral','area_ossuary','bar')


class Ink:
    def __init__(self, palette, size=112):
        self.pixels = np.zeros((size*2, size*2, 4), dtype=np.uint8)
        self.y, self.x = (np.mgrid[:size*2, :size*2]+.5)*100/(size*2)
        self.palette = palette

    def paint(self, mask, color="ink"):
        self.pixels[mask] = np.rint(np.array(self.palette[color]) * 255).astype(np.uint8)

    def line(self, points, width=4, color="ink", closed=False):
        if closed:
            points = [*points, points[0]]
        for (a, b), (c, d) in zip(points, points[1:]):
            dx, dy = c-a, d-b
            t = np.clip(((self.x-a)*dx + (self.y-b)*dy) / max(.0001, dx*dx+dy*dy), 0, 1)
            self.paint((self.x-a-t*dx)**2 + (self.y-b-t*dy)**2 <= (width/2)**2, color)

    def polygon(self, points, color="ink"):
        mask = np.zeros(self.x.shape, dtype=bool)
        for (a,b),(c,d) in zip(points, (*points[1:], points[0])):
            if b == d:
                continue
            mask ^= ((b > self.y) != (d > self.y)) & (self.x < (c-a)*(self.y-b)/(d-b)+a)
        self.paint(mask, color)

    def circle(self, x, y, radius, color="ink", width=None):
        distance = np.sqrt((self.x-x)**2+(self.y-y)**2)
        self.paint(distance <= radius if width is None else abs(distance-radius) <= width/2, color)


def draw_icon(name, palette=PALETTE, size=112):
    p = Ink(palette,size)
    if name in ("panel", "button"):
        p.line([(5,20),(5,5),(20,5)], 1.2, "border")
        p.line([(80,5),(95,5),(95,20)], 1.2, "border")
        p.line([(95,80),(95,95),(80,95)], 1.2, "border")
        p.line([(20,95),(5,95),(5,80)], 1.2, "border")
        p.line([(20,5),(80,5)], .6, "border")
        p.line([(20,95),(80,95)], .6, "border")
        p.line([(5,20),(5,80)], .6, "border")
        p.line([(95,20),(95,80)], .6, "border")
        for x,y in ((5,5),(95,5),(5,95),(95,95)):
            p.polygon([(x,y-2),(x+2,y),(x,y+2),(x-2,y)], "gold")
    elif name in ("ember", "bonfire", "soul", "spell"):
        if name == "ember":
            p.circle(50,50,43,"border",1)
            p.line([(50,3),(50,12)],2,"gold")
            p.line([(50,88),(50,97)],2,"gold")
        p.polygon([(48,14),(67,37),(62,48),(77,40),(76,64),(65,78),(47,84),(27,73),(23,58),(33,34),(35,54),(44,45)], "gold")
        p.polygon([(50,44),(60,62),(55,75),(42,72),(38,62)], "ink")
        if name == "bonfire":
            p.line([(23,89),(77,83)],5,"border"); p.line([(23,82),(77,90)],5,"border")
        if name == "spell":
            p.line([(16,23),(10,32),(16,41)],2,"mana"); p.line([(85,53),(91,62),(85,71)],2,"mana")
    elif name in ("sword", "katana", "staff", "mace", "axe"):
        p.line([(27,81),(64,28)],6,"border")
        p.line([(22,87),(34,70)],6,"gold")
        if name == "sword":
            p.polygon([(38,62),(65,18),(78,12),(74,30),(48,69)])
            p.line([(28,55),(59,76)],5,"gold")
        elif name == "katana":
            p.line([(39,64),(52,47),(65,27),(70,10)],7)
            p.line([(32,59),(54,73)],4,"gold")
        elif name == "axe":
            p.polygon([(55,23),(80,19),(85,38),(68,51),(58,44),(43,40)],"ink")
        elif name == "mace":
            p.polygon([(53,16),(71,13),(83,29),(76,45),(57,44),(46,29)])
            p.line([(53,16),(76,45)],3,"gold")
        else:
            p.circle(69,20,14,"gold",3); p.circle(69,20,5,"mana")
    elif name == "shield":
        p.polygon([(20,22),(50,12),(80,22),(76,60),(50,88),(24,60)],"border")
        p.polygon([(28,28),(50,21),(72,28),(67,57),(50,77),(33,57)])
        p.line([(50,27),(50,68)],4,"gold")
    elif name == "helm":
        p.polygon([(26,81),(24,42),(34,21),(50,13),(66,21),(76,42),(74,81),(56,88),(56,57),(44,57),(44,88)])
        p.line([(32,45),(44,49)],5,"panel"); p.line([(56,49),(68,45)],5,"panel")
        p.line([(50,16),(50,39)],3,"gold")
    elif name == "armor":
        p.polygon([(30,19),(42,26),(58,26),(70,19),(85,40),(75,54),(68,45),(71,84),(29,84),(32,45),(25,54),(15,40)])
        p.line([(50,31),(50,76)],3,"gold")
    elif name == "ring":
        p.circle(50,60,24,"gold",7)
        p.polygon([(50,10),(66,28),(50,43),(34,28)])
        p.line([(40,29),(60,29)],2,"border")
    elif name in ("flask", "poison"):
        p.polygon([(40,13),(60,13),(60,36),(77,60),(74,80),(64,88),(36,88),(26,80),(23,60),(40,36)],"gold" if name=="flask" else "stamina")
        p.line([(36,17),(64,17)],5,"border")
        p.polygon([(33,62),(65,55),(69,76),(61,81),(39,81),(31,75)],"panel")
        if name == "poison":
            p.circle(44,66,3); p.circle(56,66,3)
    elif name == "shard":
        p.polygon([(46,10),(72,29),(65,72),(40,91),(23,63),(31,34)],"gold")
        p.line([(46,14),(46,80),(64,33),(46,14),(31,36),(46,80)],2,"panel")
    elif name == "heart":
        p.circle(35,35,18,"hp"); p.circle(65,35,18,"hp")
        p.polygon([(17,37),(83,37),(77,56),(50,84),(23,56)],"hp")
        p.line([(27,47),(40,47),(45,36),(53,61),(60,47),(73,47)],3)
    elif name == "stamina":
        p.polygon([(58,11),(23,57),(47,57),(40,89),(78,41),(54,41)],"stamina")
    elif name == "bleed":
        p.polygon([(50,11),(74,51),(76,67),(65,83),(50,89),(35,83),(24,67),(26,51)],"hp")
        p.line([(35,61),(37,71),(44,76)],3)
    elif name == "frost":
        for a,b in (((50,12),(50,88)),((17,31),(83,69)),((17,69),(83,31))):
            p.line([a,b],4,"mana")
        for x,y in ((50,24),(28,38),(72,38),(28,62),(72,62),(50,76)):
            p.circle(x,y,5,"ink")
    elif name == "curse":
        p.circle(50,43,27,"muted"); p.polygon([(32,50),(68,50),(65,78),(35,78)],"muted")
        p.circle(39,43,7,"panel"); p.circle(61,43,7,"panel")
        p.line([(44,73),(44,86)],3,"panel"); p.line([(56,73),(56,86)],3,"panel")
    elif name == "healing":
        p.circle(50,50,34,"gold",2)
        p.polygon([(43,22),(57,22),(57,43),(78,43),(78,57),(57,57),(57,78),(43,78),(43,57),(22,57),(22,43),(43,43)])
    elif name == "map":
        p.line([(13,24),(37,14),(63,26),(87,16),(87,76),(63,86),(37,74),(13,84)],4,closed=True)
        p.line([(37,14),(37,74)],2,"gold"); p.line([(63,26),(63,86)],2,"gold")
        p.line([(23,52),(47,39),(75,58)],3,"border")
    elif name == "player":
        p.polygon([(50,14),(81,83),(50,68),(19,83)],"gold")
    elif name == "settings":
        p.circle(50,50,25,"gold",8); p.circle(50,50,8)
        for x,y in ((50,15),(50,85),(15,50),(85,50),(25,25),(75,75),(25,75),(75,25)):
            p.line([(50+(x-50)*.65,50+(y-50)*.65),(x,y)],9,"gold")
    elif name == "volume":
        p.polygon([(16,39),(32,39),(50,22),(50,78),(32,61),(16,61)])
        p.line([(62,31),(73,40),(75,50),(73,60),(62,69)],4,"gold")
        p.line([(77,19),(89,38),(91,50),(89,62),(77,81)],3,"border")
    elif name == "controls":
        p.line([(18,28),(82,28),(88,72),(12,72)],4,closed=True)
        for y in (40,52):
            for x in (26,42,58,74): p.line([(x,y),(x+3,y)],4,"gold")
        p.line([(30,63),(70,63)],4,"gold")
    elif name == "save":
        p.line([(21,14),(69,14),(81,26),(81,85),(21,85)],5,closed=True)
        p.line([(34,16),(34,40),(65,40),(65,16)],4,"gold")
        p.line([(34,83),(34,58),(68,58),(68,83)],4)
    elif name == "exit":
        p.line([(52,16),(22,16),(22,84),(52,84)],4)
        p.line([(45,50),(84,50),(69,34)],4,"gold"); p.line([(84,50),(69,66)],4,"gold")
    elif name in ("back", "chevron", "confirm"):
        points={"back":[(72,24),(28,50),(72,76)],"chevron":[(38,25),(64,50),(38,75)],"confirm":[(21,50),(42,72),(80,26)]}[name]
        p.line(points,6,"gold")
    elif name == "levels":
        p.line([(20,79),(20,58),(40,58),(40,41),(60,41),(60,23),(81,23)],5)
        p.line([(64,13),(82,13),(82,31)],4,"gold")
    elif name == "credits":
        p.polygon([(28,76),(36,43),(73,13),(86,23),(63,62)],"gold")
        p.line([(23,86),(72,35)],3,"ink"); p.line([(18,90),(80,90)],2,"border")
    elif name=='area_patio':
        p.line([(19,87),(19,42),(29,23),(50,12),(71,23),(81,42),(81,87)],7,'border')
        p.line([(34,86),(34,44),(50,29),(66,44),(66,86)],5,'gold')
        p.polygon([(50,51),(60,68),(50,78),(40,68)],'gold')
    elif name=='area_forge':
        p.polygon([(12,29),(87,29),(77,45),(60,49),(59,68),(76,80),(25,80),(39,66),(39,49),(25,44)],'muted')
        p.line([(22,24),(74,24)],4,'gold');p.line([(45,52),(55,52)],4,'gold')
    elif name=='area_marsh':
        for x,h in ((26,34),(50,15),(74,39)):
            p.line([(x,76),(x,h)],3,'stamina');p.line([(x,h+12),(x-10,h+3)],4,'stamina')
        for y in (78,88):p.line([(14,y),(30,y-3),(50,y+2),(70,y-3),(86,y)],3,'mana')
    elif name=='area_cathedral':
        p.line([(18,87),(18,43),(50,8),(82,43),(82,87)],5,'mana')
        p.line([(34,86),(34,49),(50,30),(66,49),(66,86)],4,'gold')
        p.line([(50,42),(50,78)],4);p.line([(39,57),(61,57)],4)
    elif name=='area_ossuary':
        p.polygon([(17,88),(17,57),(26,43),(36,57),(36,88),(42,88),(42,33),(50,17),(58,33),(58,88),(64,88),(64,57),(74,43),(83,57),(83,88)],'muted')
        p.circle(50,47,7,'panel');p.line([(13,90),(87,90)],3,'gold')
    return np.rint(p.pixels.reshape(size,2,size,2,4).mean(axis=(1,3))).astype(np.uint8)


def profile_for_height(height):
    return '1080p' if height<=1080 else '1440p' if height<=1440 else '4k'


@lru_cache(maxsize=1)
def regions():
    """One stable UV layout for all three art profiles, including extruded gutters."""
    requests=[]
    for name in NAMES:
        states=BUTTON_STATES if name=='button' else ICON_STATES
        sizes={'large':(96,96)} if name in ('panel','button') else {'large':(144,24)} if name=='bar' else {'small':(72,72),'large':(144,144)}
        for detail,(width,height) in sizes.items():
            requests.extend((f'{name}:{detail}:{state}',width+2*GUTTER,height+2*GUTTER) for state in states)
    requests.append(('ember:crest:normal',520,520))
    free=[(0,0,SIZE,SIZE)];result={}
    for key,width,height in sorted(requests,key=lambda r:(-r[1]*r[2],r[0])):
        fits=[(min(w-width,h-height),max(w-width,h-height),y,x) for x,y,w,h in free if width<=w and height<=h]
        if not fits:raise RuntimeError('Sprite atlas capacity exceeded: '+key)
        _,_,y,x=min(fits);right,bottom=x+width,y+height
        remaining=[]
        for fx,fy,fw,fh in free:
            if fx>=right or fx+fw<=x or fy>=bottom or fy+fh<=y:
                remaining.append((fx,fy,fw,fh));continue
            if fx<x:remaining.append((fx,fy,x-fx,fh))
            if fx+fw>right:remaining.append((right,fy,fx+fw-right,fh))
            if fy<y:remaining.append((fx,fy,fw,y-fy))
            if fy+fh>bottom:remaining.append((fx,bottom,fw,fy+fh-bottom))
        free=[r for i,r in enumerate(remaining) if not any(i!=j and r[0]>=s[0] and r[1]>=s[1] and r[0]+r[2]<=s[0]+s[2] and r[1]+r[3]<=s[1]+s[3] and (r!=s or j<i) for j,s in enumerate(remaining))]
        result[key]=(x+GUTTER,y+GUTTER,width-2*GUTTER,height-2*GUTTER)
    return result


def _theme(name):
    if name in ('ember','bonfire','flask','area_forge'):return THEMES['bonfire']
    if name in ('spell','healing','staff','frost','area_cathedral'):return THEMES['magic']
    if name in ('poison','curse','area_marsh','area_ossuary'):return THEMES['enemy']
    if name in ('ring','credits','levels','soul'):return THEMES['boss']
    return THEMES['combat']


def _finish(raw,name,detail,profile,state,seed):
    h,w=raw.shape[:2];y,x=np.mgrid[:h,:w]/max(1,w-1)
    rgb=raw[:,:,:3].astype(np.float32)/255;alpha=raw[:,:,3].astype(np.float32)/255
    # Fixed light from the upper left; etched detail is omitted on small icons.
    shade=.76+.20*(1-y)+.13*(1-x)
    if detail!='small':
        phase=int(hashlib.sha256((name+str(seed)).encode()).hexdigest()[:4],16)
        shade+=.035*np.sin((x*39+y*13+phase)*(1 if profile=='1080p' else 1.4 if profile=='1440p' else 1.8))
        shade+=.06*np.maximum(0,1-abs(x+y-.75)*18)
    rgb=np.clip(rgb*shade[:,:,None],0,1)
    outline=np.maximum.reduce([np.roll(alpha,(dy,dx),(0,1)) for dx,dy in ((0,0),(-1,0),(1,0),(0,-1),(0,1))])
    shadow=np.roll(outline,(max(1,h//48),max(1,w//72)),(0,1))*.65
    edge=np.maximum(0,outline-alpha)
    color=np.array(_theme(name)['shadow'][:3])
    total=np.maximum(alpha,np.maximum(edge*.9,shadow))
    ink=rgb*alpha[:,:,None]+color[None,None,:]*np.maximum(0,total-alpha)[:,:,None]
    if state=='focus':
        glow=np.maximum.reduce([np.roll(outline,(dy,dx),(0,1)) for dx,dy in ((-2,0),(2,0),(0,-2),(0,2))])
        extra=np.maximum(0,glow-total)*.45;ink+=extra[:,:,None]*np.array(_theme(name)['rim'][:3]);total+=extra
        ink*=1.08
    elif state=='disabled':
        gray=ink.mean(axis=2);ink=gray[:,:,None]*np.array([.65,.69,.71]);total*=.60;ink*=.60
    result=np.zeros_like(raw)
    result[:,:,:3]=np.rint(np.clip(ink/np.maximum(total[:,:,None],.00001),0,1)*255).astype(np.uint8)
    result[:,:,3]=np.rint(np.clip(total,0,1)*255).astype(np.uint8)
    return result


def _frame(name,state,palette):
    p=Ink(palette,96)
    accent='muted' if state=='disabled' else 'gold'
    width=1.6 if state in ('hover','focus','gamepad') else .9
    for a,b,c in (((5,24),(5,5),(24,5)),((76,5),(95,5),(95,24)),((95,76),(95,95),(76,95)),((24,95),(5,95),(5,76))):
        p.line([a,b,c],width,accent if name=='button' else 'border')
    p.line([(24,5),(76,5)],.7,'border');p.line([(24,95),(76,95)],.7,'border')
    p.line([(5,24),(5,76)],.6,'border');p.line([(95,24),(95,76)],.6,'border')
    if state in ('focus','gamepad'):
        for x,y in ((7,7),(93,7),(93,93),(7,93)):
            p.polygon([(x,y-3),(x+3,y),(x,y+3),(x-3,y)],accent)
    if state=='gamepad':
        for x in (44,56):p.circle(x,7,2,'ink')
    elif state=='hover':p.line([(25,9),(75,9)],1.8,'ink')
    elif state=='pressed':
        p.line([(9,25),(9,9),(75,9)],2,'panel');p.line([(25,91),(91,91),(91,25)],1.6,'muted')
    elif state=='normal':p.polygon([(47,5),(50,8),(53,5),(50,2)],accent)
    return np.rint(p.pixels.reshape(96,2,96,2,4).mean(axis=(1,3))).astype(np.uint8)


def build_rgba(palette=PALETTE,*,profile='1080p',seed=17):
    if profile not in PROFILES:raise ValueError('Unknown sprite profile: '+profile)
    canvas=np.zeros((SIZE,SIZE,4),dtype=np.uint8);base={}
    for key,(x,y,w,h) in regions().items():
        name,detail,state=key.split(':')
        if name in ('panel','button'):tile=_frame(name,state,palette)
        elif name=='bar':
            yy,xx=np.mgrid[:h,:w];value=.57+.36*(1-yy/max(1,h-1))+.04*np.sin(xx*.22)
            value[1:3]=1.;value[-2:]=.4
            tile=np.empty((h,w,4),dtype=np.uint8);tile[:,:,:3]=np.rint(value[:,:,None]*255);tile[:,:,3]=255
            if state=='disabled':tile[:,:,:3]//=2
            elif state=='focus':tile[:,:,:3]=np.minimum(tile[:,:,:3].astype(int)+15,255)
        else:
            if (name,detail) not in base:base[name,detail]=draw_icon(name,palette,w)
            tile=_finish(base[name,detail],name,detail,profile,state,seed)
        tile=np.pad(tile,((GUTTER,GUTTER),(GUTTER,GUTTER),(0,0)),mode='edge')
        canvas[y-GUTTER:y+h+GUTTER,x-GUTTER:x+w+GUTTER]=tile
    return canvas


def palette_digest(palette=PALETTE):
    return hashlib.sha256(json.dumps(dict(colors=dict(palette),themes={k:dict(v) for k,v in THEMES.items()}),sort_keys=True).encode()).hexdigest()


def write_atlas(directory: Path, palette=PALETTE,*,profile='1080p',seed=17):
    directory.mkdir(parents=True, exist_ok=True)
    pixels = build_rgba(palette,profile=profile,seed=seed)
    def chunk(name, data):
        return struct.pack('!I',len(data))+name+data+struct.pack('!I',zlib.crc32(name+data)&0xffffffff)
    raw = b''.join(b'\0'+row.tobytes() for row in pixels)
    png = b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!2I5B',SIZE,SIZE,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(raw,9))+chunk(b'IEND',b'')
    stem='atlas' if profile=='1080p' else 'atlas-'+profile
    (directory/(stem+'.png')).write_bytes(png)
    report = dict(revision=REVISION,size=SIZE,gutter=GUTTER,names=list(NAMES),profile=profile,seed=seed,
        regions={key:list(value) for key,value in regions().items()},states=list(ICON_STATES),button_states=list(BUTTON_STATES),
        palette_sha256=palette_digest(palette),png_sha256=hashlib.sha256(png).hexdigest())
    (directory/(stem+'.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    return report


@lru_cache(maxsize=256)
def sprite_mesh(width,height,frame):
    if frame:
        corner=min(12,width/3,height/3)
        xs,ys=(0,corner,width-corner,width),(0,corner,height-corner,height)
        us,vs=(0,.22,.78,1),(1,.78,.22,0)
    else:xs,ys,us,vs=(0,width),(0,height),(0,1),(1,0)
    data=GeomVertexData('ui-sprite',GeomVertexFormat.get_v3t2(),Geom.UH_static)
    vertex,uv=GeomVertexWriter(data,'vertex'),GeomVertexWriter(data,'texcoord')
    triangles=GeomTriangles(Geom.UH_static);count=0
    for row in range(len(ys)-1):
        for col in range(len(xs)-1):
            if frame and row==col==1:continue
            for cx,cy in ((col,row),(col+1,row),(col+1,row+1),(col,row+1)):
                vertex.add_data3(xs[cx],-.005,-ys[cy]);uv.add_data2(us[cx],vs[cy])
            triangles.add_vertices(count,count+2,count+1);triangles.add_vertices(count,count+3,count+2);count+=4
    geom=Geom(data);geom.add_primitive(triangles)
    return geom


class SpriteAtlas:
    def __init__(self, directory: Path | None = None, palette=PALETTE,*,height=720):
        self.texture = Texture('vigilia-ui-atlas')
        self.directory,self.palette=directory,palette
        self.profile=None
        self.art_profile=None
        self.select_profile(height)

    def select_profile(self,height):
        profile=profile_for_height(height)
        if self.profile==profile:return
        self.profile=profile
        self.source = 'procedural'
        try:
            stem='atlas' if profile=='1080p' else 'atlas-'+profile
            report = json.loads((self.directory/(stem+'.json')).read_text(encoding='utf8'))
            path = self.directory/(stem+'.png')
            valid = (report['revision']==REVISION and report['names']==list(NAMES)
                and report['profile']==profile and report['regions']=={k:list(v) for k,v in regions().items()}
                and report['palette_sha256']==palette_digest(self.palette)
                and report['png_sha256']==hashlib.sha256(path.read_bytes()).hexdigest())
            candidate=Texture('ui-profile-candidate')
            if valid and candidate.read(Filename.from_os_specific(str(path))) and candidate.get_x_size()==SIZE and candidate.get_y_size()==SIZE:
                self.texture.setup_2d_texture(SIZE,SIZE,Texture.T_unsigned_byte,Texture.F_rgba8)
                self.texture.set_ram_image_as(candidate.get_ram_image_as('RGBA'),'RGBA')
                self.source = 'atlas'
                self.art_profile=profile
        except (OSError, ValueError, TypeError, KeyError):
            pass
        if self.source != 'atlas':
            if self.art_profile is not None:
                # Missing assets during a resize retain the boot image. Never
                # regenerate an atlas on a settings/input/render callback.
                self.source='retained'
                return
            self.texture.setup_2d_texture(SIZE,SIZE,Texture.T_unsigned_byte,Texture.F_rgba8)
            self.texture.set_ram_image_as(np.flipud(build_rgba(self.palette,profile=profile)).tobytes(),'RGBA')
            self.art_profile=profile
        self.texture.set_minfilter(Texture.FT_linear_mipmap_linear)
        self.texture.set_magfilter(Texture.FT_linear)
        self.texture.set_wrap_u(Texture.WM_clamp)
        self.texture.set_wrap_v(Texture.WM_clamp)
        self.texture.generate_ram_mipmap_images()

    @staticmethod
    def uv(name,detail='large',state='normal'):
        name=name if name in NAMES else 'shard'
        if name in ('panel','button','bar'):detail='large'
        if f'{name}:{detail}:{state}' not in regions():
            detail='large' if detail=='crest' else detail
            state='focus' if state in ('hover','pressed','gamepad') else 'normal'
        x,y,w,h=regions()[f'{name}:{detail}:{state}']
        return x/SIZE,(x+w)/SIZE,1-(y+h)/SIZE,1-y/SIZE

    def configure(self,path,name,side,*,state='normal'):
        detail='crest' if name=='ember' and side>100 and state=='normal' else 'small' if side<=28 else 'large'
        left,right,bottom,top=self.uv(name,detail,state)
        stage=TextureStage.get_default()
        path.set_tex_scale(stage,right-left,top-bottom)
        path.set_tex_offset(stage,left,bottom)
        path.set_tag('sprite',name);path.set_tag('sprite-state',state);path.set_tag('sprite-detail',detail)

    def attach(self, parent, name, rect, *, frame=False):
        x,y,width,height = rect
        node=GeomNode(name); node.add_geom(sprite_mesh(width,height,frame))
        path=parent.attach_new_node(node)
        path.set_pos(x,0,-y)
        path.set_texture(self.texture)
        path.set_transparency(TransparencyAttrib.M_alpha)
        path.set_depth_test(False); path.set_depth_write(False)
        self.configure(path,name,max(width,height))
        return path
