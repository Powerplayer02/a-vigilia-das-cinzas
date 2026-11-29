"""One-shot first-session hints, independent of rendering and gameplay rules."""
from collections import deque

TIP_IDS=('bonfire','combat','parry','boss','item','level')
PRIORITY={'parry':3,'boss':2,'combat':1}


class Onboarding:
    def __init__(self,seen=(),*,on_seen=None,duration=6.):
        self.seen=set(seen)
        self.pending=deque()
        self._resume={}
        self.current=None
        self.remaining=0.
        self.enabled=True
        self.duration=duration
        self.on_seen=on_seen or (lambda tip:None)

    def configure(self,enabled):
        self.enabled=bool(enabled)
        if not self.enabled:
            self.pending.clear()
            self._resume.clear()
            self.current=None
            self.remaining=0.

    def trigger(self,tip):
        if tip not in TIP_IDS:raise ValueError('Unknown onboarding hint')
        if self.enabled and tip not in self.seen and tip not in self.pending:
            if self.current is not None and PRIORITY.get(tip,0)>PRIORITY.get(self.current,0):
                self._resume[self.current]=self.remaining
                self.pending.appendleft(self.current)
                self.current=None
            self.pending.append(tip)
            self.pending=deque(sorted(self.pending,key=lambda name:PRIORITY.get(name,0),reverse=True))

    def update(self,dt,*,visible=True):
        if not self.enabled or not visible:return None
        if self.current is not None:
            self.remaining=max(0.,self.remaining-max(0.,min(dt,.25)))
            if not self.remaining:self.current=None
        if self.current is None and self.pending:
            self.current=self.pending.popleft()
            self.remaining=self._resume.pop(self.current,self.duration)
            if self.current not in self.seen:
                self.seen.add(self.current)
                self.on_seen(self.current)
        return self.current

    def reset(self):
        self.seen.clear()
        self.pending.clear()
        self._resume.clear()
        self.current=None
        self.remaining=0.
