"""Build app-ready data. Raw inputs remain untouched; see README for invocation."""
from pathlib import Path
import argparse, hashlib, io, json, zipfile
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]

def build(class_dir, downloads):
    out = ROOT / 'data'
    out.mkdir(exist_ok=True)
    raw = class_dir / 'data_raw'
    sources = []
    def record(path, url, period):
        sources.append(dict(file=path.name, url=url, observation_period=period,
                            accessed='2026-12-10', bytes=path.stat().st_size,
                            sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    spine_path = class_dir / 'data_clean/county_table.csv'
    d = pd.read_csv(spine_path, dtype={'GEOID':str})
    assert len(d)==3222 and d.GEOID.is_unique and d.GEOID.str.fullmatch(r'\d{5}').all()
    assert d.POPESTIMATE2024.sum()==340110988
    record(spine_path, 'Class project: Census 2025 gazetteer + Vintage 2024 population + USDA Unemployment2023', '2022–2024')
    audits=[]
    def join(right, name):
        nonlocal d
        assert right.GEOID.is_unique, name
        audits.append(dict(join=name, spine_rows=len(d), source_rows=len(right),
                           matched_keys=int(d.GEOID.isin(right.GEOID).sum()),
                           unmatched_spine_keys=int((~d.GEOID.isin(right.GEOID)).sum()),
                           unmatched_source_keys=int((~right.GEOID.isin(d.GEOID)).sum())))
        d=d.merge(right,on='GEOID',how='left',validate='one_to_one')
        assert len(d)==3222 and d.GEOID.is_unique
    manifest=pd.read_csv(raw/'manifest.csv')
    def old_record(path, period):
        item=manifest.loc[manifest.file_name.eq(path.name)].iloc[0]
        record(path,item.url,period)
        sources[-1]['original_pull_time_utc']=item.pull_time_utc
        assert sources[-1]['sha256']==item.sha256
    gaz=raw/'2025_Gaz_counties_national_2026-10-13.zip'
    old_record(gaz,'2025 geography')
    with zipfile.ZipFile(gaz) as z:
        g=pd.read_csv(z.open(z.namelist()[0]),sep='|',dtype={'GEOID':str})
    join(g[['GEOID','INTPTLAT','INTPTLONG']], 'Gazetteer coordinates')
    rent=raw/'zillow_zori_county_2026-11-03.csv'
    old_record(rent,'2015-01–2026-09; course snapshot 2026-10-26')
    r=pd.read_csv(rent,dtype={'StateCodeFIPS':str,'MunicipalCodeFIPS':str}).copy()
    r['GEOID']=r.StateCodeFIPS.str.zfill(2)+r.MunicipalCodeFIPS.str.zfill(3)
    months=[c for c in r if len(c)==10 and c[4]=='-' and c[:4].isdigit()]
    assert months[-1]=='2026-09-30' and r.GEOID.is_unique
    rt=r[['GEOID',months[-1]]].rename(columns={months[-1]:'rent'})
    rt.loc[rt.rent.le(0),'rent']=np.nan
    join(rt,'Zillow rent')
    history=r.loc[r.GEOID.isin(d.GEOID),['GEOID']+months]
    history.to_csv(out/'rent_history.csv.gz',index=False,float_format='%.6f',compression={'method':'gzip','mtime':0})
    usda=raw/'Unemployment2023_2026-11-03.xlsx'
    old_record(usda,'Employed residents 2018 and 2023')
    u=pd.read_excel(usda,header=4,dtype={'FIPS_Code':str}).copy()
    u['GEOID']=u.FIPS_Code.str.zfill(5)
    u=u.loc[u.GEOID.str.fullmatch(r'\d{5}',na=False)&~u.GEOID.str.endswith('000')].copy()
    for c in ['Employed_2018','Employed_2023']: u[c]=pd.to_numeric(u[c],errors='coerce')
    u['employment_growth']=(u.Employed_2023/u.Employed_2018.where(u.Employed_2018.gt(0))-1)*100
    join(u[['GEOID','Employed_2018','Employed_2023','employment_growth']], 'USDA employed residents')
    old_record(raw/'co-est2024-alldata_2026-11-03.csv','Census Vintage 2024 population, migration and components; used in class spine')
    cbp=downloads/'cbp23co.zip'
    record(cbp,'https://www2.census.gov/programs-surveys/cbp/datasets/2023/cbp23co.zip','2023; 2017 NAICS')
    with zipfile.ZipFile(cbp) as z:
        b=pd.read_csv(z.open('cbp23co.txt'),dtype={'fipstate':str,'fipscty':str,'naics':str})
    b['GEOID']=b.fipstate.str.zfill(2)+b.fipscty.str.zfill(3)
    b=b.loc[b.naics.isin(['52----','71----'])&b.fipscty.ne('999')]
    assert not b.duplicated(['GEOID','naics']).any()
    b=b.pivot(index='GEOID',columns='naics',values='est').rename(columns={'52----':'finance_est','71----':'recreation_est'}).reset_index()
    join(b,'Census CBP sector establishments')
    for name in ['finance','recreation']:
        d[name+'_density']=d[name+'_est']/d.POPESTIMATE2024.where(d.POPESTIMATE2024.gt(0))*10000
    weather=downloads/'climdiv-tmpccy-v1.0.0-20261207'
    record(weather,'https://www.ncei.noaa.gov/monitoring-content/data/us/climdiv/monthly/current/climdiv-tmpccy-v1.0.0-20261207','Monthly mean temperature 2015–2024; release 2026-12-07')
    cross=out/'noaa_crosswalk.txt'
    record(cross,'https://www.ncei.noaa.gov/monitoring-content/data/us/climdiv/monthly/current/county-to-climdivs.txt','NOAA current crosswalk, retrieved as complete 3107-row table')
    x=pd.read_csv(cross,sep=r'\s+',dtype=str)
    assert len(x)==3107 and x.NCDC_FIPS_ID.is_unique and x.POSTAL_FIPS_ID.is_unique
    rows=[]
    with weather.open() as f:
        for line in f:
            year=int(line[7:11])
            if 2015<=year<=2024:
                assert line[5:7]=='02'
                vals=[float(v) for v in line[11:].split()]
                assert len(vals)==12
                rows.append([line[:5],year]+vals)
    w=pd.DataFrame(rows,columns=['NCDC_FIPS_ID','year']+[f'temp_{i:02}' for i in range(1,13)])
    assert not w.duplicated(['NCDC_FIPS_ID','year']).any()
    tc=[c for c in w if c.startswith('temp_')]
    w[tc]=w[tc].mask(w[tc].lt(-90))
    counts=w.groupby('NCDC_FIPS_ID')[tc].count()
    avg=w.groupby('NCDC_FIPS_ID')[tc].mean().where(counts.eq(10)).reset_index()
    avg=avg.merge(x[['NCDC_FIPS_ID','POSTAL_FIPS_ID']],on='NCDC_FIPS_ID',validate='one_to_one').rename(columns={'POSTAL_FIPS_ID':'GEOID'})
    join(avg[['GEOID']+tc], 'NOAA 10-year monthly temperature means')
    d['rent_income_share']=1200*d.rent/d.Median_Household_Income_2022.where(d.Median_Household_Income_2022.gt(0))
    d['domestic_migration_per1000']=1000*d.DOMESTICMIG2024/d.POPESTIMATE2024.where(d.POPESTIMATE2024.gt(0))
    d['label']=d.NAME+', '+d.USPS
    assert d.loc[d.GEOID.eq('05007'),'rent'].round(2).iloc[0]==1607.48
    assert d.loc[d.GEOID.eq('05143'),'rent'].round(2).iloc[0]==1531.97
    assert d.loc[d.GEOID.eq('05007'),'temp_01'].between(20,50).all()
    d.to_csv(out/'counties.csv',index=False,float_format='%.8f')
    pd.DataFrame(sources).to_csv(out/'source_manifest.csv',index=False)
    pd.DataFrame(audits).to_csv(out/'join_audit.csv',index=False)
    coverage={c:int(d[c].notna().sum()) for c in ['rent','employment_growth','finance_density','recreation_density','temp_01']}
    summary=dict(rows=len(d),unique_keys=d.GEOID.nunique(),population_total=int(d.POPESTIMATE2024.sum()),coverage=coverage,
                 temperature_complete_count=int(d[tc].notna().all(axis=1).sum()),
                 all_five_available=int(d[['rent','employment_growth','finance_density','recreation_density']+tc].notna().all(axis=1).sum()),
                 notes=['No absent CBP sector row is imputed as zero.','NOAA historical county geography is not reallocated to new Connecticut planning regions.','Raw files are read only.'])
    (out/'audit.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--class-dir',type=Path,required=True)
    p.add_argument('--downloads',type=Path,required=True)
    a=p.parse_args(); build(a.class_dir,a.downloads)
