"""A reusable, static hint panel; no particles or gameplay pause."""
from vigilia.ui.widgets import Panel,Label
from vigilia.ui.text_render import GOLD,SECONDARY


class HintPanel:
    def __init__(self,backend):
        self.panel=Panel(backend,'hud.tip',(350,188,580,148),parent='hud',color=(.035,.04,.05,.94))
        Label(backend,'hud.tip.title',backend.t('tips.title'),(18,8,544,22),parent='hud.tip',size=SECONDARY,color=GOLD)
        self.text=Label(backend,'hud.tip.text','',(18,34,544,110),parent='hud.tip',size=20)
        self.visible=False
        self.panel.hide()

    def show(self,message):
        self.text.set(message)
        if not self.visible:self.panel.show();self.visible=True

    def hide(self):
        if self.visible:self.panel.hide();self.visible=False
