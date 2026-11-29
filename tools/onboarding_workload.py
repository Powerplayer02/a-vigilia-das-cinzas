"""Explicit UI stress fixture over production combat; never sends actor commands."""
from vigilia.core.onboarding import TIP_IDS


class UIFeedbackWorkload:
    def __init__(self,game):
        if not hasattr(game,'_onboarding') or len(getattr(game.ui_backend,'_damage_slots',()))!=8:
            raise ValueError('UI feedback coverage requires the phase6 eight-label pool')
        self.game=game
        self.original=game.frame
        self.enabled=False
        self.credit=0.
        self.emitted=0
        self.peak=0
        self.shown=set()
        game.frame=self.frame

    def begin(self):
        self.enabled=True
        self.game._onboarding.reset()
        self.game._onboarding.configure(True)
        for tip in TIP_IDS:self.game._onboarding.trigger(tip)

    def frame(self,dt,*args,**kwargs):
        result=self.original(dt,*args,**kwargs)
        if not self.enabled:return result
        tip=self.game._onboarding.current
        if tip:self.shown.add(tip)
        self.credit+=max(0.,min(dt,.1))
        while self.credit>=1/16:
            self.credit-=1/16
            self.game.ui_backend.damage_number(42,self.game._transform.position)
            self.emitted+=1
        self.peak=max(self.peak,sum(slot[1]>0 for slot in self.game.ui_backend._damage_slots))
        return result

    def report(self):
        return dict(kind=__doc__,floating_labels_capacity=8,peak_active_labels=self.peak,
            numbers_emitted=self.emitted,rate_per_second=16,shown_hints=sorted(self.shown),
            actor_commands_sent=0,note='All hints are forced for coverage; not a human first-session test')
