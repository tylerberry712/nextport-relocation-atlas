from pathlib import Path
import calendar
import html
import json
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st
from scoring import FACTORS, DEFAULT_WEIGHTS, TEMPS, quiz_weights, score_counties, rank_view, sensitivity_analysis
from design import CSS, hero_markup, ticket_markup, mini_markup

ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title='NEXTPORT · A place for your next chapter',page_icon='🧭',layout='wide',initial_sidebar_state='expanded')
st.markdown('<style>'+CSS+'</style>',unsafe_allow_html=True)
st.markdown('<div class="edition-strip"><span>NEXTPORT / RELOCATION OBSERVATORY</span><span>EDITION 2026 — FIND YOUR NEXT ORBIT ↗</span></div>',unsafe_allow_html=True)

@st.cache_data
def load_data():
    return pd.read_csv(ROOT/'data/counties.csv',dtype={'GEOID':str})
@st.cache_data
def load_history():
    return pd.read_csv(ROOT/'data/rent_history.csv.gz',dtype={'GEOID':str}).set_index('GEOID')

data=load_data()
for k,v in DEFAULT_WEIGHTS.items():st.session_state.setdefault('w_'+k,v)
st.session_state.setdefault('nav','Start here')
st.session_state.setdefault('pinned',[])
def pin_county(geoid):
    if geoid not in st.session_state.pinned:st.session_state.pinned.append(geoid)
def clear_pins():st.session_state.pinned=[]
def go_to(page):st.session_state.nav=page
def apply_quiz():
    w=quiz_weights(st.session_state.q_money,st.session_state.q_career,st.session_state.q_weekend)
    for k,v in w.items():st.session_state['w_'+k]=v
    st.session_state.quiz_done=True
    go_to('Your atlas')
def preset(weights):
    for k,v in weights.items():st.session_state['w_'+k]=v

with st.sidebar:
    st.markdown('<div class="brand">NEXTPORT<span style="color:#F27649">↗</span></div><div class="eyebrow" style="margin-top:8px">THE RELOCATION OBSERVATORY</div>',unsafe_allow_html=True)
    st.radio('Explore', ['Start here','Your atlas','Compare places','County fieldnotes','Decision lab','How this works'],key='nav',label_visibility='collapsed')
    st.divider()
    st.markdown('### Tune your compass')
    st.caption('Quiz answers set these starting points. Change any weight at any time.')
    weights={}
    for k,(title,_,_,_) in FACTORS.items():
        weights[k]=st.slider(title,0,100,key='w_'+k,help=f'{FACTORS[k][1]}. {FACTORS[k][2]}. Zero removes this factor from scoring and eligibility.')
    comfort=st.slider('My comfortable monthly average (°F)',30,90,(50,80),key='comfort',help='Count of 2015–2024 monthly mean temperatures within this inclusive range. Monthly means hide daily extremes.')
    if sum(weights.values()):
        st.caption('Your actual mix · normalized to 100%')
        for k,(title,_,_,color) in FACTORS.items():
            pct=weights[k]/sum(weights.values())*100
            st.markdown(f'<div class="weight-line"><span>{title}</span><b>{pct:.1f}%</b></div><div class="weight-track"><div class="weight-fill" style="width:{pct}%;background:{color}"></div></div>',unsafe_allow_html=True)
    st.button('Reset to balanced',on_click=preset,args=(DEFAULT_WEIGHTS,),width='stretch')
    st.caption(f'{len(st.session_state.pinned)} counties pinned to your route · open Decision lab')
    st.caption('Snapshot edition · December 2026\n\nBuilt by Tyler Berry · FDA I')

try:
    scored,normalized=score_counties(data,weights,comfort)
except ValueError as e:
    st.warning(str(e))
    st.info('Move one of the five priority sliders above zero to continue.')
    st.stop()

def hero(kicker,title,text):
    st.markdown(hero_markup(kicker,title,text,weights),unsafe_allow_html=True)
def plot(fig,height=350):
    fig.update_layout(height=height,paper_bgcolor='#F3F1E7',plot_bgcolor='#F3F1E7',font=dict(family='Space Grotesk',color='#23305E'),margin=dict(l=10,r=12,t=25,b=10),legend_title_text='')
    fig.update_xaxes(gridcolor='#E2DBD1',zerolinecolor='#CFC5B9')
    fig.update_yaxes(gridcolor='#E2DBD1',zerolinecolor='#CFC5B9')
    st.plotly_chart(fig,width='stretch',theme=None,config={'displaylogo':False})
def fmt(v,kind):
    if pd.isna(v):return 'Not available'
    if kind=='rent':return f'${v:,.0f}/mo'
    if kind=='employment_growth':return f'{v:+.1f}%'
    if kind=='weather':return f'{v:.0f} of 12 months'
    return f'{v:.1f} per 10k'
def export_download(df,name,key):
    st.download_button('Download underlying data · CSV',df.to_csv(index=False).encode(),name,'text/csv',key=key)
def readable(df):
    labels={'GEOID':'County FIPS','label':'County','fit':'Fit / 100','rent':'Rent ($/month)',
            'employment_growth':'Employed-resident growth (%)','finance_density':'Finance locations / 10k',
            'recreation_density':'Arts/recreation locations / 10k','weather':'Comfortable months / 12',
            'date':'Observation date','join':'Source join','spine_rows':'Spine rows','source_rows':'Source rows',
            'matched_keys':'Matched county keys','unmatched_spine_keys':'Unmatched spine keys',
            'unmatched_source_keys':'Unmatched source keys','file':'Source filename','url':'Source URL',
            'observation_period':'Observation period','accessed':'Access date','bytes':'File size (bytes)',
            'sha256':'SHA-256 hash','original_pull_time_utc':'Original pull time (UTC)'}
    for k in FACTORS:
        labels[k+'_score']=FACTORS[k][0]+' score / 100'
        labels[k+'_points']=FACTORS[k][0]+' fit points / 100'
    for i,k in enumerate(TEMPS,1):labels[k]=calendar.month_name[i]+' mean (°F)'
    return df.rename(columns=labels)
def factor_table(rows):
    result=[]
    for k,(title,metric,direction,_) in FACTORS.items():
        row={'Priority':title,'Measure':metric,'Weight (%)':round(normalized[k],2)}
        for _,r in rows.iterrows():row[r.label]=fmt(r[k],k)
        result.append(row)
    return pd.DataFrame(result)
def contributions(rows):
    f=go.Figure()
    for k,(title,_,_,color) in FACTORS.items():
        f.add_trace(go.Bar(name=title,x=rows[k+'_points'],y=rows.label,orientation='h',marker_color=color,customdata=rows[k+'_score'],hovertemplate='%{y}<br>'+title+': %{x:.2f} fit points<br>Factor score: %{customdata:.1f}/100<extra></extra>'))
    f.update_layout(barmode='stack',xaxis_title='Weighted fit points · total out of 100',yaxis_title=None,legend=dict(orientation='h',y=-.3),yaxis=dict(autorange='reversed'))
    f.update_xaxes(range=[0,100])
    return f

page=st.session_state.nav
if page=='Start here':
    hero('01 / Find your bearings','Find your<br><em>next orbit.</em>','A county-by-county atlas for the life you want after graduation. Start with three questions. Find the trade-offs behind every match.')
    l,r=st.columns([1.65,1],gap='large')
    with l:
        st.markdown('<span class="stamp">NO UNIVERSAL BEST PLACE. YOUR OWN MIX.</span>',unsafe_allow_html=True)
        st.subheader('Pack your priorities.')
        with st.form('lifestyle_quiz'):
            st.radio('01 · What should your paycheck do?', ['Save aggressively','Keep a balance','Pay more for place'],index=1,key='q_money',horizontal=True)
            st.radio('02 · What does your next work chapter look like?', ['Build a finance career','Explore any career','Work remotely'],key='q_career',horizontal=True)
            st.radio('03 · What makes a place feel like yours?', ['Mild weather first','Things to do first','A little of both'],index=2,key='q_weekend',horizontal=True)
            st.form_submit_button('Draw my atlas ↗',type='primary',on_click=apply_quiz,width='stretch')
        st.caption('No account, address or personal profile required. Answers only change the sliders in this session.')
    with r:
        st.markdown('<div class="note"><div class="eyebrow">Inside your field guide</div><b>01 / A shortlist with reasons</b><br>See the raw measures and the exact contribution of every priority.<br><br><b>02 / A real comparison</b><br>Put any two counties side by side, including places with incomplete data.<br><br><b>03 / A method you can inspect</b><br>Real source files, honest coverage and a scoring rule you can reproduce.</div>',unsafe_allow_html=True)
        a,b=st.columns(2)
        a.metric('County spine',f'{len(data):,}')
        b.metric('Currently eligible',f'{scored.eligible.sum():,}')
        st.caption('Coverage depends on active weights. Zillow rent coverage favors larger rental markets; this is not a census of every place to live.')
        st.button('Explore with current weights',on_click=go_to,args=('Your atlas',),width='stretch')

elif page=='Your atlas':
    hero('02 / The places, the possibilities','Your life.<br><em>New coordinates.</em>','Your weights set the direction. Use the map, inspect the trade-offs, then take a closer look at the places that stay with you.')
    with st.expander('Set your search area & practical limits',expanded=True):
        a,b,c,d=st.columns([1.4,1,1,1])
        states=a.multiselect('States · blank means all',sorted(data.USPS.unique()),key='filter_states')
        minimum=b.selectbox('Minimum population',[0,10000,25000,100000,250000],index=2,format_func=lambda x:'No minimum' if x==0 else f'{x:,}',key='minpop')
        rentcap=c.number_input('Rent ceiling ($/mo) · 0 = none',min_value=0,max_value=15000,value=0,step=100,key='rentcap')
        metro=d.selectbox('County setting',['Any','Metro','Nonmetro'],key='metro')
    view=rank_view(scored,states,minimum,rentcap or None,metro)
    a,b,c=st.columns(3)
    a.metric('Matches after your filters',f'{len(view):,}')
    b.metric('Eligible nationwide',f'{scored.eligible.sum():,}')
    c.metric('Excluded for active missing data',f'{(~scored.eligible).sum():,}')
    st.caption('Scores keep their national factor reference when filters change. Ranks below describe the filtered selection. A rent ceiling also removes counties without rent. Population and metro filters remove unknown values when active.')
    if view.empty:
        st.warning('No counties meet this combination. Try more states, a higher rent ceiling or a lower population minimum.')
    else:
        win=view.iloc[0]
        strengths=sorted([k for k in FACTORS if weights[k]>0],key=lambda k:win[k+'_points'],reverse=True)[:2]
        population=f'{win.POPESTIMATE2024:,.0f} residents' if pd.notna(win.POPESTIMATE2024) else 'Population unavailable'
        st.markdown(ticket_markup(win,' + '.join(FACTORS[k][0].lower() for k in strengths),population),unsafe_allow_html=True)
        st.button('Pin leading match to my route ↗',on_click=pin_county,args=(win.GEOID,),key='pin_winner')
        for col,(_,row) in zip(st.columns(3),view.iloc[1:4].iterrows()):
            with col:st.markdown(mini_markup(row),unsafe_allow_html=True)
        st.subheader('Your map of possibilities')
        f=px.scatter_geo(view,lat='INTPTLAT',lon='INTPTLONG',color='fit',hover_name='label',hover_data={'fit':':.2f','rent':':,.0f','INTPTLAT':False,'INTPTLONG':False},scope='usa',projection='albers usa',color_continuous_scale=['#DBE4F3','#9EB4F4','#2848DF','#DFFF78'],range_color=[0,100],labels={'fit':'Fit / 100','rent':'Rent ($/mo)'})
        f.update_traces(marker=dict(size=6,opacity=.8,line=dict(width=0)))
        f.update_geos(bgcolor='#F3F1E7',landcolor='#E4E8DA',showland=True,subunitcolor='#C4BCB0',showlakes=False)
        plot(f,430)
        st.caption(f'{len(view):,} eligible county centroids under your filters; colors show fit, not county area. Empty areas can be filtered or lack active data. Census 2025 coordinates; factor vintages are listed in How this works.')
        st.subheader('The shortlist, opened up')
        cols={'selected_rank':'Selected rank','national_rank':'National rank','label':'County','fit':'Fit / 100','rent':'Rent ($/mo)','employment_growth':'Employed-resident growth (%)','finance_density':'Finance locations / 10k','weather':'Comfortable months','recreation_density':'Arts/recreation locations / 10k'}
        st.dataframe(view[list(cols)].rename(columns=cols),hide_index=True,height=390,column_config={'Fit / 100':st.column_config.ProgressColumn(min_value=0,max_value=100,format='%.1f'),'Rent ($/mo)':st.column_config.NumberColumn(format='$%.0f')})
        export_download(view,'nextport_rankings.csv','rank_download')
        st.subheader('Why these places rise')
        plot(contributions(view.head(7)),420)
        st.caption('Top seven filtered matches. Each bar segment is factor score × normalized weight; segments sum to the displayed fit. Factor scores use all counties with that measure, before eligibility and search filters. Missing inactive factors contribute zero.')
        with st.expander('See the numbers behind this chart'):
            st.dataframe(readable(view.head(7)[['label','fit']+[k+'_score' for k in FACTORS]+[k+'_points' for k in FACTORS]]),hide_index=True)
        st.subheader('The rent–momentum trade-off')
        scatter=view.dropna(subset=['rent','employment_growth'])
        f=px.scatter(scatter,x='rent',y='employment_growth',color='fit',hover_name='label',color_continuous_scale=['#A8BBF4','#2848DF','#E45D35'],range_color=[0,100],labels={'rent':'Monthly rent · September 2026 ($)','employment_growth':'Employed-resident growth · 2018–2023 (%)','fit':'Fit / 100'})
        f.update_traces(marker=dict(size=7,opacity=.65)); f.update_xaxes(rangemode='tozero')
        plot(f,370)
        st.caption(f'{len(scatter):,} filtered matches with both measures; {len(view)-len(scatter):,} omitted. Left is cheaper; up is stronger historical employed-resident growth. These different vintages do not establish causation or predict job openings. Sources: Zillow course snapshot; USDA ERS.')
        st.button('Compare two places ↗',on_click=go_to,args=('Compare places',),type='primary')

elif page=='Compare places':
    hero('03 / A side-by-side decision','Two futures.<br><em>Side by side.</em>','Compare any counties in the spine—even those excluded from your ranking. Their national factor scores and your current weights stay the same.')
    ids=data.sort_values('label').GEOID.tolist()
    labels=data.set_index('GEOID').label.to_dict()
    a,b=st.columns(2)
    left=a.selectbox('Place A',ids,index=ids.index('05007'),format_func=lambda x:labels[x],key='compare_a')
    right=b.selectbox('Place B',ids,index=ids.index('05143'),format_func=lambda x:labels[x],key='compare_b')
    pair=scored.set_index('GEOID').loc[[left,right]].reset_index()
    if left==right:st.info('You selected the same place twice. Choose another county to compare alternatives.')
    for col,(_,row) in zip(st.columns(2),pair.iterrows()):
        with col:
            st.subheader(row.label)
            st.metric('Fit with your priorities',f'{row.fit:.1f} / 100' if row.eligible else 'Incomplete data')
            st.caption('National rank '+str(row.national_rank) if row.eligible else 'Missing active measures: '+', '.join(FACTORS[k][0] for k in FACTORS if weights[k]>0 and pd.isna(row[k])))
    st.dataframe(factor_table(pair),hide_index=True,width='stretch')
    complete=pair[pair.eligible].drop_duplicates('GEOID')
    if len(complete):
        st.subheader('Where the points come from')
        plot(contributions(complete),300)
        st.caption('Both counties use the same national scoring reference and your current weights. A fit score is not a probability. Incomplete counties have no total fit bar.')
    st.subheader('Your temperature comfort zone')
    f=go.Figure()
    for (_,row),color in zip(pair.iterrows(),['#2848DF','#E45D35']):
        f.add_trace(go.Scatter(x=list(calendar.month_abbr)[1:],y=row[TEMPS],name=row.label,mode='lines+markers',line=dict(color=color,width=3),connectgaps=False))
    f.add_hrect(y0=comfort[0],y1=comfort[1],fillcolor='#B7CDA6',opacity=.3,line_width=0)
    f.update_layout(yaxis_title='Monthly mean temperature (°F)',xaxis_title=None,legend=dict(orientation='h',y=-.2))
    plot(f,370)
    st.caption(f'NOAA monthly averages across 2015–2024. Shading is your {comfort[0]}–{comfort[1]}°F comfort range, inclusive. A month counts only when its ten-year mean falls inside. Missing series are omitted; averages hide hot days, humidity and cold nights.')
    st.subheader('The rent story')
    hist=load_history(); f=go.Figure(); series=[]
    for (_,row),color in zip(pair.iterrows(),['#2848DF','#E45D35']):
        if row.GEOID in hist.index:
            h=hist.loc[row.GEOID]
            f.add_trace(go.Scatter(x=h.index,y=h.values,name=row.label,mode='lines',line=dict(color=color,width=3),connectgaps=False))
            series.append(pd.DataFrame({'GEOID':row.GEOID,'county':row.label,'date':h.index,'rent':h.values}))
    if series:
        f.update_layout(yaxis_title='Observed rent index ($/month)',xaxis_title=None,legend=dict(orientation='h',y=-.2));f.update_yaxes(rangemode='tozero');plot(f,360)
        st.caption('Zillow ZORI, January 2015–September 2026, from the October 26 course snapshot. Gaps stay missing. This broad market index is not an apartment quote or a one-bedroom estimate.')
        with st.expander('Rent-history chart data'):st.dataframe(readable(pd.concat(series,ignore_index=True)).rename(columns={'county':'County'}),hide_index=True)
    else:st.info('Neither selected county has rent history in this snapshot.')
    export_download(pair,'nextport_comparison.csv','compare_download')
    with st.expander('Temperature chart data'):st.dataframe(readable(pair[['label']+TEMPS]),hide_index=True)

elif page=='County fieldnotes':
    hero('04 / Look closer','Get to know<br><em>the coordinates.</em>','Open the raw measures, check the practical budget and see what the ranking leaves out.')
    labels=data.set_index('GEOID').label.to_dict();ids=data.sort_values('label').GEOID.tolist()
    selected=st.selectbox('Find a county',ids,index=ids.index('05143'),format_func=lambda x:labels[x],key='detail_county')
    row=scored.set_index('GEOID').loc[selected]
    st.subheader(row.label)
    st.button('Pin this county to my route ↗',on_click=pin_county,args=(selected,),key='pin_detail')
    a,b,c,d=st.columns(4)
    a.metric('Population · 2024',f'{row.POPESTIMATE2024:,.0f}' if pd.notna(row.POPESTIMATE2024) else 'Not available')
    b.metric('Monthly rent · Sep 2026',fmt(row.rent,'rent'))
    c.metric('Unemployment · 2023',f'{row.Unemployment_rate_2023:.1f}%' if pd.notna(row.Unemployment_rate_2023) else 'Not available')
    d.metric('Your fit / 100',f'{row.fit:.1f}' if row.eligible else 'Incomplete data')
    st.caption(f'County code {selected} · '+('Metro' if row.Metro_2023==1 else 'Nonmetro' if row.Metro_2023==0 else 'Metro status unavailable'))
    tab=pd.DataFrame([{'Priority':FACTORS[k][0],'Raw measure':fmt(row[k],k),'Score / 100':None if pd.isna(row[k+'_score']) else round(row[k+'_score'],2),'Your weight (%)':round(normalized[k],2),'Fit points':round(row[k+'_points'],2)} for k in FACTORS])
    st.dataframe(tab,hide_index=True)
    if not row.eligible:st.info('This county lacks an active measure. Turn that priority to zero to allow it into the ranking; do not interpret missing data as a poor value.')
    st.subheader('What would rent take from your paycheck?')
    a,b=st.columns([1,1.4])
    salary=a.number_input('Your hypothetical annual gross income ($)',min_value=10000,max_value=1000000,value=65000,step=5000,key='salary')
    if pd.notna(row.rent):
        share=1200*row.rent/salary
        b.metric('Annual rent / your gross income',f'{share:.1f}%')
        b.caption(f'12 × ${row.rent:,.2f} ÷ ${salary:,.0f}. Rent only; excludes tax, utilities, transport and shared housing. The income is your scenario, not a salary forecast. This calculator does not alter the ranking.')
    else:b.info('No observed rent is available for this county.')
    st.markdown('<div class="note"><b>Context, not a graduate salary.</b><br>The household-income comparison below uses 2022 median household income and September 2026 rent. It is a broad mixed-vintage value measure, not the share paid by a typical new graduate.</div>',unsafe_allow_html=True)
    a,b,c=st.columns(3)
    a.metric('Median household income · 2022',f'${row.Median_Household_Income_2022:,.0f}' if pd.notna(row.Median_Household_Income_2022) else 'Not available')
    b.metric('Annual rent / household income',f'{row.rent_income_share:.1f}%' if pd.notna(row.rent_income_share) else 'Not available')
    c.metric('Net domestic movers / 1,000 · 2024',f'{row.domestic_migration_per1000:.1f}' if pd.notna(row.domestic_migration_per1000) else 'Not available')
    st.caption('Census Vintage 2024 population/migration; USDA ERS 2022 income. Household context and migration do not enter the fit score.')
    export_download(row.to_frame().T.reset_index(names='GEOID'),'nextport_county_fieldnote.csv','detail_download')

elif page=='Decision lab':
    hero('05 / Test the decision','Change the mix.<br><em>Watch the route.</em>','A strong shortlist should survive a little doubt. Turn one priority up or down and see how much your destinations depend on it.')
    st.subheader('The priority stress test')
    st.caption('This sandbox changes a copy of your weights. Your sidebar weights stay in place. Only positive weights can be adjusted, so the eligible county set stays fixed.')
    a,b,c=st.columns([1.1,1.4,1])
    factor=a.selectbox('Priority to test',[k for k in FACTORS if weights[k]>0],format_func=lambda x:FACTORS[x][0],key='lab_factor')
    multiplier=b.slider('Multiply its raw weight by',.5,3.0,2.0,.25,key='lab_multiplier')
    lab_floor=c.selectbox('Population floor',[0,10000,25000,100000,250000],index=2,format_func=lambda x:'No minimum' if x==0 else f'{x:,}',key='lab_pop')
    states=st.multiselect('Lab states · blank means all',sorted(data.USPS.unique()),key='lab_states')
    before,after,changes,scenario_weights=sensitivity_analysis(data,weights,comfort,factor,multiplier,states,lab_floor)
    if before.empty:
        st.warning('No eligible counties meet the lab filters. Try another state or a lower population floor.')
    else:
        first,second=before.iloc[0],after.iloc[0]
        n=min(10,len(before));overlap=len(set(before.head(n).GEOID)&set(after.head(n).GEOID))
        holds=first.GEOID==second.GEOID
        st.markdown(f'<div class="route-note"><div class="eyebrow">{"ROUTE HOLDS" if holds else "NEW LEADING DESTINATION"}</div><strong>{html.escape(second.label)}</strong> {"remains your leading match" if holds else "moves into first place"} when {FACTORS[factor][0].lower()} has {multiplier:g}× its current raw weight. This tests preference sensitivity, not forecast confidence.</div>',unsafe_allow_html=True)
        st.markdown(f'<div class="lab-strip"><div class="lab-tile"><div class="eyebrow">Baseline destination</div><b>{html.escape(first.label)}</b></div><div class="lab-tile"><div class="eyebrow">Scenario destination</div><b>{html.escape(second.label)}</b></div><div class="lab-tile"><div class="eyebrow">Top {n} overlap</div><b>{overlap} of {n} destinations</b></div></div>',unsafe_allow_html=True)
        weight_comparison=pd.DataFrame([{'Priority':FACTORS[k][0],'Baseline weight (%)':weights[k]/sum(weights.values())*100,'Scenario weight (%)':scenario_weights[k]/sum(scenario_weights.values())*100} for k in FACTORS])
        with st.expander('See both exact weight mixes'):st.dataframe(weight_comparison,hide_index=True,column_config={c:st.column_config.NumberColumn(format='%.2f') for c in ['Baseline weight (%)','Scenario weight (%)']})
        selected=set(before.head(5).GEOID)|set(after.head(5).GEOID)
        ch=changes[changes.GEOID.isin(selected)].sort_values(['Scenario rank','GEOID'])
        f=go.Figure()
        for _,r in ch.iterrows():
            f.add_trace(go.Scatter(x=[r['Baseline fit / 100'],r['Scenario fit / 100']],y=[r.label,r.label],mode='lines',line=dict(color='#BDC7DD',width=3),showlegend=False,hoverinfo='skip'))
        for col,name,color,symbol in [('Baseline fit / 100','Current mix','#2848DF','circle'),('Scenario fit / 100','Test mix','#E45D35','diamond')]:
            f.add_trace(go.Scatter(x=ch[col],y=ch.label,mode='markers',name=name,marker=dict(color=color,size=12,symbol=symbol),hovertemplate='%{y}<br>'+name+': %{x:.2f}/100<extra></extra>'))
        f.update_layout(xaxis_title='Fit under each preference mix / 100',yaxis=dict(autorange='reversed'),legend=dict(orientation='h',y=-.2));f.update_xaxes(range=[0,100])
        plot(f,max(330,len(ch)*40+90))
        st.caption(f'{len(ch)} counties in the union of the top five under either mix; {len(before):,} eligible counties in the lab selection. Blue is your current mix, orange is the scenario. Scores change because the weights change, not because the counties changed. Uses the same national factor references and factor vintages documented in How this works.')
        st.dataframe(readable(ch),hide_index=True,column_config={'Baseline fit / 100':st.column_config.NumberColumn(format='%.2f'),'Scenario fit / 100':st.column_config.NumberColumn(format='%.2f')})
        export_download(changes,'nextport_priority_stress_test.csv','lab_download')
    st.subheader('My pinned route')
    st.caption('Pin counties from Your atlas or County fieldnotes. Pins stay in this browser session; export them before closing. The route uses your actual sidebar weights, not the lab scenario.')
    if st.session_state.pinned:
        pins=scored.set_index('GEOID').loc[st.session_state.pinned].reset_index()
        display=pins[['GEOID','label','eligible','fit','rent','employment_growth','finance_density','weather','recreation_density']].rename(columns={'GEOID':'County FIPS','label':'County','eligible':'Complete active data','fit':'Fit / 100','rent':'Rent ($/month)','employment_growth':'Employed-resident growth (%)','finance_density':'Finance locations / 10k','weather':'Comfortable months / 12','recreation_density':'Arts/recreation locations / 10k'})
        st.dataframe(display,hide_index=True)
        export_download(pins,'nextport_pinned_route.csv','pins_download')
        st.button('Clear pinned route',on_click=clear_pins,key='clear_pins')
    else:st.info('Your route is empty. Pin a leading match or open a county fieldnote to add a stop.')

else:
    hero('06 / Open the notebook','How this works','A useful recommendation should come with its working. Here are the data, the transformations and the limits behind your atlas.')
    st.subheader('1. Five priorities, five clear measures')
    definitions=[
      ['Rent room','Zillow ZORI monthly rent ($)','Sep 2026; course snapshot Oct 26, pulled Nov 3, 2026','Lower','A broad rent index, not a unit quote; limited market coverage.'],
      ['Career momentum','100 × (employed residents 2023 / 2018 − 1)','USDA ERS Unemployment2023 workbook','Higher','Resident employment can be outside the county. Historical growth is not job openings or finance pay.'],
      ['Finance footprint','Finance/insurance employer establishments ÷ population × 10,000','Census CBP 2023, NAICS 52; 2024 population','Higher','Business locations, not vacancies or unique firms; misses nonemployers and finance roles in other industries.'],
      ['Your kind of weather','Number of monthly means inside your inclusive °F range','NOAA nClimDiv 2015–2024; release Dec 7, 2026','Higher','Average each calendar month over all 10 years; require 10 observations per month and all 12 monthly means. Not official 30-year normals; no humidity or extremes.'],
      ['Life after work','Arts/entertainment/recreation employer establishments ÷ population × 10,000','Census CBP 2023, NAICS 71; 2024 population','Higher','A commercial-activity proxy, not trails, restaurant counts, scenery, access or quality.'],
    ]
    st.dataframe(pd.DataFrame(definitions,columns=['Priority','Raw calculation','Period / source','Direction','Interpretation']),hide_index=True,row_height=90)
    st.markdown('CBP uses **2017 NAICS** for this release. An establishment is a business location with paid employees. Counts use only the two-digit sector rows (`52----` and `71----`); subindustries are not added again. Both densities use 2024 population, so numerator and denominator vintages differ. Tiny populations can produce high densities; the optional population floor helps inspect this sensitivity.')
    st.subheader('2. Quiz → visible weights')
    st.markdown('The quiz sets raw priorities; the sidebar sliders then take over. Each slider ranges from 0 to 100. Actual percentage weight is `raw weight ÷ sum of raw weights × 100`. The temperature range is a separate preference that changes the weather measure, not its weight.')
    quizrows=[['Paycheck','Save aggressively / Keep a balance / Pay more for place','Rent: 45 / 30 / 15'],['Work','Build a finance career / Explore any career / Work remotely','Growth + finance: 35 + 30 / 35 + 5 / 10 + 0'],['Place','Mild weather first / Things to do first / A little of both','Weather + recreation: 35 + 10 / 10 + 35 / 20 + 20']]
    st.dataframe(pd.DataFrame(quizrows,columns=['Question','Answers, in order','Raw weights, in order']),hide_index=True)
    st.markdown('Before a quiz, balanced defaults are **30 / 25 / 15 / 15 / 15** in factor order above. Reset restores those weights; the temperature range stays where you put it. Quiz answers are lifestyle preferences, not a validated personality test.')
    st.markdown('The **Priority orbit** graphic repeats these actual normalized percentages: each concentric ring fills its own circumference in proportion to that factor’s percentage weight. It is an input summary, not a county score. Each factor has a consistent color in its orbit ring and contribution bars. The moving background contours are decorative and do not represent terrain or data.')
    st.subheader('3. Raw measures → comparable scores')
    st.markdown('Each factor uses every spine county with a valid value for that factor as its national reference. Sort a favorable measure low to high (rent high to low), assign average ranks to ties, then calculate:')
    st.code('factor_score = 100 × (average_rank − 1) / (nonmissing_count − 1)\nfit = Σ(factor_score × normalized_percentage_weight / 100)',language=None)
    st.markdown('Higher scores always mean more favorable values. If every value ties, including a single observation, the score is 50. Ties at the endpoints need not receive 0 or 100. Scores are calculated **before** complete-case eligibility and search filters, so switching states or a population floor does not rescale them. Changing the temperature range can change weather values, their ties and reference scores. A zero weight contributes zero points, including for missing values.')
    st.markdown('A county needs every **positive-weight** factor to receive a fit. No active value is imputed, and absent CBP sector rows remain missing. All-zero weights produce a clear prompt instead of a result. National rank uses all currently eligible counties; selected rank uses your search filters. Full-precision fits determine rank; exact ties share the lowest rank, and county FIPS breaks display-order ties. One-decimal fits can appear equal despite different ranks.')
    refs=pd.DataFrame([{'Priority':FACTORS[k][0],'National reference n':int(scored[k].notna().sum()),'Missing':int(scored[k].isna().sum()),'Current weight (%)':round(normalized[k],2)} for k in FACTORS])
    st.dataframe(refs,hide_index=True)
    st.subheader('4. Coverage is part of the answer')
    audit=json.loads((ROOT/'data/audit.json').read_text())
    st.markdown(f'The original **{audit["rows"]:,}-row** county spine stays intact. All five factors are available in **{audit["all_five_available"]:,}** counties. With your current weights, **{scored.eligible.sum():,}** are eligible and **{(~scored.eligible).sum():,}** are excluded. Factor-specific reference populations differ, so a fit combines relative positions across different coverage sets.')
    st.markdown('Zillow has 1,358 matched county rents and favors larger rental markets. NOAA contributes 3,096 complete matched temperature profiles. Its historical counties do not align with Connecticut’s nine new planning regions; those are left unmatched rather than assigned invented weather. Alaska, Hawaii, DC and Puerto Rico are not covered by the selected county temperature series/crosswalk. Puerto Rico also lacks population in this class table. Turn weather or other missing factors off to explore counties otherwise excluded; check their data before comparing.')
    st.markdown('All county codes remain five-character text. The NOAA county code system is translated through its official crosswalk—padding alone would give the wrong states. Every join is a validated one-to-one left join onto the class spine. Retired county codes are not silently reassigned. Nonpositive rent or denominator values are invalid; NOAA values below −90°F are treated as missing sentinels. Temperature means require a full ten years. Search limits are hard filters, separate from weights.')
    st.dataframe(readable(pd.read_csv(ROOT/'data/join_audit.csv')),hide_index=True)
    st.subheader('5. Sources you can follow')
    st.markdown('Accessed December 10, 2026. Dates above distinguish observation period, source release, class snapshot and original download. The source manifest includes original filenames, SHA-256 hashes and URLs. This site runs entirely from the included processed data; it does not silently fetch newer numbers.')
    links=[('Zillow Research / ZORI methodology','https://www.zillow.com/research/data/'),('Exact class Zillow snapshot','https://raw.githubusercontent.com/canpacheco/fda-data/main/snapshots/2026-10-26/zillow_zori_county.csv'),('USDA ERS unemployment and income data','https://www.ers.usda.gov/data-products/county-level-data-sets/download-data/'),('Census 2023 County Business Patterns','https://www.census.gov/data/datasets/2023/econ/cbp/2023-cbp.html'),('CBP county record layout','https://www.census.gov/programs-surveys/cbp/technical-documentation/record-layouts/county-record-layout.html'),('NOAA exact temperature release','https://www.ncei.noaa.gov/monitoring-content/data/us/climdiv/monthly/current/climdiv-tmpccy-v1.0.0-20261207'),('NOAA county crosswalk','https://www.ncei.noaa.gov/monitoring-content/data/us/climdiv/monthly/current/county-to-climdivs.txt'),('Census Vintage 2024 county population','https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/counties/totals/co-est2024-alldata.csv'),('Census 2025 Gazetteer','https://www.census.gov/geographies/reference-files/time-series/geo/gazetteer-files.2025.html')]
    for title,url in links:st.markdown(f'- [{title}]({url})')
    with st.expander('Source files, dates and hashes'):st.dataframe(readable(pd.read_csv(ROOT/'data/source_manifest.csv')),hide_index=True)
    export_download(pd.read_csv(ROOT/'data/source_manifest.csv'),'nextport_source_manifest.csv','manifest_download')
    st.subheader('6. Use the atlas as a starting point')
    st.markdown('The score reflects your stated priorities and these imperfect measures. It does not predict happiness, guarantee employment or measure every cost. It omits taxes, housing availability, safety, transit, personal networks, healthcare, discrimination and neighborhood differences. Counties are large and varied. Compare raw values, test different weights, look at missingness and visit a place before deciding.')
    st.markdown('**Decision lab** multiplies one positive raw weight by 0.5–3.0, renormalizes all five weights and reruns the same formula. It retains the same active factors, weather range, factor references, lab states and lab population floor in both scenarios; the eligible set therefore stays fixed. Lab filters are independent of the atlas filters. Top-ten overlap counts common county codes among the first ten displayed rows (or all rows if fewer); exact score ties are ordered by FIPS. The chart shows the union of the first five displayed counties under either mix. This is a deterministic preference scenario, not a confidence interval or simulation of future outcomes. Pinned counties use your actual weights and can remain pinned even when their active data become incomplete.')
    st.caption('Original implementation and visual design for Tyler Berry’s Financial Data Analytics I capstone. AI assisted with research, coding and testing.')

st.markdown('<div class="footer">NEXTPORT ↗ / THE RELOCATION OBSERVATORY / YOUR PRIORITIES. YOUR COORDINATES. / TYLER BERRY / 2026</div>',unsafe_allow_html=True)
