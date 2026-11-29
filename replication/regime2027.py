"""2027 fiscal bifurcation. Old modules and calendar remain preserved."""
import numpy as np
from long_debt_path import program as old_program
from news_tree import NewsTree


def program(model,H,delay=0,calendar=1.,half_life=8.):
    """Full debt feedback and first fiscal reduction at 2027Q1+delay.

    .045 is the annual no-adjustment reference, not a forced annual outcome
    in the compliance branch. calendar interpolates old/new equations only
    as a numerical continuation. All reported target paths use calendar=1.
    """
    if not 0<=calendar<=1:raise ValueError('Invalid calendar homotopy')
    t=np.arange(H);elapsed=np.maximum(t+1-delay,0)
    gap=(.045-model.dp_ss)*2.**(-elapsed/half_life)
    weight=(t>=delay).astype(float)
    previous_gap,previous_weight=old_program(model,H,delay,half_life)
    return ((1-calendar)*previous_gap+calendar*gap,
            (1-calendar)*previous_weight+calendar*weight)


def history_program(model,H,profile,calendar=1.):
    if len(profile)!=28 or H<=32:raise ValueError('Invalid common history')
    g,w=program(model,H-28,calendar=calendar)
    return np.r_[profile-model.dp_ss,g],np.r_[np.zeros(28),w]


class RegimeTree(NewsTree):
    def __init__(self,*args,calendar=1.,**kwargs):
        super().__init__(*args,**kwargs)
        self.calendar=calendar
        gap,weight=program(self.m,self.H,self.delay,calendar=calendar)
        self.gap,self.weight=gap[self.time],weight[self.time]
