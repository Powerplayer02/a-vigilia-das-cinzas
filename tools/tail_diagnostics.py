"""Low-allocation frame context, diagnostic only; interval belongs to PREVIOUS render."""
from array import array
import gc
import math
import statistics
import time

FIELDS=('game_ms','render_ms','ui_ms','hud_ms','polish_ms','hints_ms','fixed_ms','fixed_steps','text_requests','text_changes',
    'tip_text','damage_text','legacy_text','created','destroyed','scale_calls','font_calls',
    'fades','bars','labels','hint','flash','flash_work','shake','damage_events','gc_count','gc_ms','font_pages','atlas_changes')
IX={name:i for i,name in enumerate(FIELDS)}
HINTS={name:i+1 for i,name in enumerate(('bonfire','combat','parry','boss','item','level'))}


def summary(values):
    if not values:return dict(frames=0)
    ordered=sorted(values)
    return dict(frames=len(values),median_ms=statistics.median(ordered),
        p95_ms=ordered[math.ceil(.95*len(ordered))-1],max_ms=max(ordered))


class TailDiagnostics:
    def __init__(self,game,app,seconds,*,clock=time.perf_counter):
        self.game,self.app,self.clock=game,app,clock
        self.capacity=math.ceil(seconds*2000)+64
        self.columns=[array('d',[0.])*self.capacity for _ in FIELDS]
        self.intervals=array('d',[0.])*self.capacity
        self.current=[0.]*len(FIELDS)
        self.n=0;self.enabled=False;self.partial=True;self.render_done=False
        self.text_changes_by_key={}
        self._pending_text_changes={}
        self._render_start=0.;self._gc_start=None;self.originals=[]
        self.wrap_time(game,'frame','game_ms')
        self.wrap_time(game,'_fixed_step','fixed_ms','fixed_steps')
        self.backend=getattr(game,'ui_backend',None)
        self.font=getattr(self.backend,'font',None)
        self._atlas_texture=getattr(getattr(self.backend,'atlas',None),'texture',None)
        self.wrap_time(self.backend,'tick','ui_ms')
        self.wrap_time(getattr(game,'hud',None),'tick','hud_ms')
        self.wrap_time(getattr(game,'_polish',None),'update','polish_ms')
        self.wrap_time(game,'_update_hints','hints_ms')
        for method,field in (('create','created'),('destroy','destroyed'),('scale_at','scale_calls'),('text_accessibility','font_calls')):
            self.wrap_count(self.backend,method,field)
        if self.backend is not None:
            original=self.backend.text
            def text(key,value):
                if not self.enabled:return original(key,value)
                label=self.backend.labels.get(key)
                before=label.get_text() if label is not None else None
                original(key,value)
                self.current[IX['text_requests']]+=1
                if label is not None and label.get_text()!=before:
                    self.current[IX['text_changes']]+=1
                    self._pending_text_changes[key]=self._pending_text_changes.get(key,0)+1
                    if key.startswith('hud.tip'):self.current[IX['tip_text']]+=1
                    if key.startswith('hud.damage'):self.current[IX['damage_text']]+=1
            self.originals.append((self.backend,'text',original));self.backend.text=text
        self.wrap_count(getattr(game,'_polish',None),'damage_feedback','damage_events')
        for name in ('_area_text','_boss_name','_boss_intro','_combat_text','_target_text','_feedback'):
            self.wrap_count(getattr(game._renderer,name,None),'setText','legacy_text')
        gc.callbacks.append(self.gc_event)
        app.taskMgr.add(self.before_render,'tail-before-render',sort=49)
        app.taskMgr.add(self.after_render,'tail-after-render',sort=51)

    def wrap_time(self,owner,name,field,count=None):
        if not hasattr(owner,name):return
        original=getattr(owner,name)
        def call(*args,**kwargs):
            if not self.enabled:return original(*args,**kwargs)
            polish=getattr(self.game,'_polish',None)
            before_shake=getattr(polish,'shake_frames',0) if field=='game_ms' else 0
            before_flash=getattr(polish,'flash_remaining',0) if field=='game_ms' else 0
            start=self.clock()
            try:return original(*args,**kwargs)
            finally:
                self.current[IX[field]]+=(self.clock()-start)*1000
                if count:self.current[IX[count]]+=1
                if field=='game_ms':
                    self.current[IX['shake']]=int(before_shake>0 or getattr(polish,'shake_frames',0)>0)
                    self.current[IX['flash_work']]=int(before_flash>0 or getattr(polish,'flash_remaining',0)>0)
        setattr(owner,name,call);self.originals.append((owner,name,original))

    def wrap_count(self,owner,name,field):
        if not hasattr(owner,name):return
        original=getattr(owner,name)
        def call(*args,**kwargs):
            if self.enabled:self.current[IX[field]]+=1
            return original(*args,**kwargs)
        setattr(owner,name,call);self.originals.append((owner,name,original))

    def begin(self):
        self.enabled=True;self.partial=True

    def interval(self,seconds):
        if self.enabled:
            if self.partial:self.partial=False
            elif self.render_done:
                if self.n>=self.capacity:raise RuntimeError('Tail diagnostic capacity exhausted')
                self.intervals[self.n]=seconds*1000
                for index in range(len(FIELDS)):self.columns[index][self.n]=self.current[index]
                # Match per-key totals to the same completed renders as columns.
                for key,count in self._pending_text_changes.items():
                    self.text_changes_by_key[key]=self.text_changes_by_key.get(key,0)+count
                self.n+=1
        for key in self._pending_text_changes:self._pending_text_changes[key]=0
        for index in range(len(FIELDS)):self.current[index]=0.
        self.render_done=False

    def gc_event(self,phase,info):
        if not self.enabled:return
        if phase=='start':self._gc_start=self.clock();self.current[IX['gc_count']]+=1
        elif self._gc_start is not None:
            self.current[IX['gc_ms']]+=(self.clock()-self._gc_start)*1000;self._gc_start=None

    def before_render(self,task):
        if self.enabled:self._render_start=self.clock()
        return task.cont

    def after_render(self,task):
        if self.enabled:
            self.current[IX['render_ms']]=(self.clock()-self._render_start)*1000
            b=self.backend;p=getattr(self.game,'_polish',None)
            self.current[IX['fades']]=len(getattr(b,'_panel_fades',()))+len(getattr(b,'_closing_panels',()))+int(getattr(b,'_transition_age',1)<.15)+int(getattr(p,'duration',0)>0)
            self.current[IX['bars']]=len(getattr(b,'_bar_active',()))
            active=0
            for slot in getattr(b,'_damage_slots',()):active+=int(slot[1]>0)
            self.current[IX['labels']]=active
            self.current[IX['hint']]=HINTS.get(getattr(getattr(self.game,'_onboarding',None),'current',None),0)
            self.current[IX['flash']]=int(getattr(p,'flash_remaining',0)>0)
            self.current[IX['font_pages']]=self.font.get_num_pages() if hasattr(self.font,'get_num_pages') else -1
            texture=getattr(getattr(b,'atlas',None),'texture',None)
            if texture is not self._atlas_texture:self.current[IX['atlas_changes']]+=1;self._atlas_texture=texture
            self.render_done=True
        return task.cont

    def report(self):
        self.enabled=False
        intervals=list(self.intervals[:self.n]);columns={name:list(self.columns[i][:self.n]) for i,name in enumerate(FIELDS)}
        threshold=summary(intervals).get('p95_ms',0)
        tail=[i for i,value in enumerate(intervals) if value>=threshold]
        groups={}
        masks={name:[value>0 for value in columns[name]] for name in ('text_changes','legacy_text','fades','labels','hint','flash','flash_work','shake','damage_events','gc_count','scale_calls','font_calls','atlas_changes')}
        masks.update({'fixed0':[v==0 for v in columns['fixed_steps']], 'fixed1':[v==1 for v in columns['fixed_steps']], 'fixed2plus':[v>=2 for v in columns['fixed_steps']]})
        for name,mask in masks.items():
            groups[name]=dict(active=summary([v for i,v in enumerate(intervals) if mask[i]]),
                inactive=summary([v for i,v in enumerate(intervals) if not mask[i]]),
                tail_frames=sum(mask[i] for i in tail),tail_share=sum(mask[i] for i in tail)/max(1,len(tail)))
        return dict(kind=__doc__,eligible_fps_baseline=False,alignment='Context from completed render, paired with next frame interval; partial first interval omitted',
            note='Wall time includes OS scheduling; event correlation is not causation. Fixed-step mix and instrumentation GC can affect quantiles.',
            summary=summary(intervals),tail_threshold_ms=threshold,groups=groups,
            fixed1_flash=dict(active=summary([v for i,v in enumerate(intervals) if columns['fixed_steps'][i]==1 and columns['flash'][i]>0]),
                inactive=summary([v for i,v in enumerate(intervals) if columns['fixed_steps'][i]==1 and columns['flash'][i]==0])),
            totals={name:sum(columns[name]) for name in ('text_requests','text_changes','tip_text','damage_text','legacy_text','created','destroyed','scale_calls','font_calls','gc_count','gc_ms')},
            text_changes_by_key=dict(self.text_changes_by_key),
            wall_scopes={name:dict(all=summary(columns[name]),tail=summary([columns[name][i] for i in tail]))
                for name in ('game_ms','render_ms','ui_ms','hud_ms','polish_ms','hints_ms','fixed_ms','gc_ms')},
            font_page_counts=sorted(set(columns['font_pages'])),intervals_ms=intervals,columns=columns)

    def close(self):
        self.enabled=False
        gc.callbacks.remove(self.gc_event)
        self.app.taskMgr.remove('tail-before-render');self.app.taskMgr.remove('tail-after-render')
        for owner,name,original in reversed(self.originals):setattr(owner,name,original)
