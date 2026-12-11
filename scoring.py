"""Pure, independently testable ranking logic; no UI or network dependencies."""
import numpy as np
import pandas as pd

FACTORS = {
    'rent': ('Rent room', 'Monthly rent', 'Lower is better', '#E45D35'),
    'employment_growth': ('Career momentum', 'Employed-resident growth', 'Higher is better', '#2748DE'),
    'finance_density': ('Finance footprint', 'Finance / insurance locations per 10k', 'Higher is better', '#14796F'),
    'weather': ('Your kind of weather', 'Comfortable months', 'Higher is better', '#AB417F'),
    'recreation_density': ('Life after work', 'Arts / recreation locations per 10k', 'Higher is better', '#9B7525'),
}
DEFAULT_WEIGHTS = dict(zip(FACTORS,[30,25,15,15,15]))
TEMPS=[f'temp_{i:02}' for i in range(1,13)]

def quiz_weights(money, career, weekend):
    w=DEFAULT_WEIGHTS.copy()
    w['rent']={'Save aggressively':45,'Keep a balance':30,'Pay more for place':15}[money]
    a,b={'Build a finance career':(35,30),'Explore any career':(35,5),'Work remotely':(10,0)}[career]
    w['employment_growth'],w['finance_density']=a,b
    a,b={'Mild weather first':(35,10),'Things to do first':(10,35),'A little of both':(20,20)}[weekend]
    w['weather'],w['recreation_density']=a,b
    return w

def desirability(values, higher=True):
    """Average tied ranks, endpoints (rank-1)/(n-1); all-tied = 50."""
    v=pd.to_numeric(values,errors='coerce').replace([np.inf,-np.inf],np.nan)
    n=int(v.notna().sum())
    if n==0:return v
    if v.nunique()==1:return v.where(v.isna(),50.0)
    return (v.rank(method='average',ascending=higher)-1)/(n-1)*100

def score_counties(data, weights, comfort=(50,80)):
    if set(weights)!=set(FACTORS):raise ValueError('Provide all five weights.')
    w=pd.Series(weights,dtype=float)
    if (~np.isfinite(w)).any() or (w<0).any() or w.sum()<=0:
        raise ValueError('Give at least one priority a positive weight; weights must be finite and nonnegative.')
    if comfort[0]>comfort[1]:raise ValueError('Temperature range is reversed.')
    d=data.copy()
    valid=d[TEMPS].notna().all(axis=1)
    d['weather']=d[TEMPS].ge(comfort[0]).mul(d[TEMPS].le(comfort[1])).sum(axis=1).where(valid)
    active=w[w.gt(0)].index.tolist()
    d['eligible']=d[active].notna().all(axis=1)
    d['fit']=0.0
    for key in FACTORS:
        d[key+'_score']=desirability(d[key],higher=key!='rent')
        # Missing inactive factors contribute zero without excluding the county.
        d[key+'_points']=d[key+'_score'].fillna(0)*w[key]/w.sum()
        d['fit']+=d[key+'_points']
    d.loc[~d.eligible,'fit']=np.nan
    d['national_rank']=d['fit'].rank(method='min',ascending=False).astype('Int64')
    return d,w/w.sum()*100

def rank_view(scored,states=None,min_pop=0,max_rent=None,metro='Any'):
    d=scored.loc[scored.eligible].copy()
    if states:d=d[d.USPS.isin(states)]
    if min_pop>0:d=d[d.POPESTIMATE2024.ge(min_pop)]
    if max_rent is not None:d=d[d.rent.le(max_rent)]
    if metro!='Any':d=d[d.Metro_2023.eq(1 if metro=='Metro' else 0)]
    d=d.sort_values(['fit','GEOID'],ascending=[False,True]).copy()
    d['selected_rank']=d.fit.rank(method='min',ascending=False).astype('Int64')
    return d

def sensitivity_analysis(data,weights,comfort,factor,multiplier,states=None,min_pop=25000):
    """Change one positive weight; hold data, eligible set and filters constant."""
    if factor not in FACTORS or weights[factor]<=0:
        raise ValueError('Choose a priority with a positive current weight.')
    if not np.isfinite(multiplier) or multiplier<=0:
        raise ValueError('The weight multiplier must be positive and finite.')
    baseline,_=score_counties(data,weights,comfort)
    adjusted=weights.copy();adjusted[factor]*=multiplier
    scenario,_=score_counties(data,adjusted,comfort)
    assert baseline.eligible.equals(scenario.eligible)
    before=rank_view(baseline,states,min_pop)
    after=rank_view(scenario,states,min_pop)
    comparison=before[['GEOID','label','fit','selected_rank']].rename(columns={'fit':'Baseline fit / 100','selected_rank':'Baseline rank'}).merge(
        after[['GEOID','fit','selected_rank']].rename(columns={'fit':'Scenario fit / 100','selected_rank':'Scenario rank'}),on='GEOID',validate='one_to_one')
    comparison['Rank change (positive improves)']=comparison['Baseline rank']-comparison['Scenario rank']
    return before,after,comparison,adjusted
