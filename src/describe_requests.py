from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'dashboard/descriptive'
OUT.mkdir(parents=True, exist_ok=True)
frames=[]
for filename, system in [('lagan_311_open_data_2023_rvsd3.csv','legacy'),('lagan_311_open_data_2024_rvsd3.csv','legacy'),('legacy_2025.csv','legacy'),('legacy_2026.csv','legacy'),('new_system_2025_2026.csv','new')]:
    new=system=='new'
    cols=['case_id','open_date','close_date','service_name','neighborhood'] if new else ['case_enquiry_id','open_dt','closed_dt','type','neighborhood']
    d=pd.read_csv(ROOT/'data/raw'/filename,usecols=cols,dtype=str).rename(columns=dict(zip(cols,['request_id','opened','closed','category','neighborhood'])))
    o=pd.to_datetime(d.opened,format='mixed',errors='raise',utc=new)
    c=pd.to_datetime(d.closed,format='mixed',errors='raise',utc=new)
    d['duration_hours']=(c-o).dt.total_seconds()/3600
    d['opened_local']=o.dt.tz_convert('America/New_York').dt.tz_localize(None) if new else o
    d['source_system']=system
    frames.append(d.drop(columns=['opened','closed']))
d=pd.concat(frames,ignore_index=True)
assert not d.duplicated(['source_system','request_id']).any(), 'Review duplicate IDs'
assert not d.duration_hours.lt(0).any(), 'Review negative duration'
d['year']=d.opened_local.dt.year
d['month']=d.opened_local.dt.to_period('M').astype(str)
def summarize(keys):
    s=d.groupby(keys,dropna=False).agg(requests=('request_id','size'),closed_with_timestamp=('duration_hours','count'),median_closed_hours=('duration_hours','median'),p90_closed_hours=('duration_hours',lambda x:x.quantile(.9)),missing_neighborhood=('neighborhood',lambda x:x.isna().sum())).reset_index()
    s['without_close_timestamp']=s.requests-s.closed_with_timestamp
    s['partial_2026']=s.year.eq(2026)
    return s
summary=summarize(['source_system','year'])
summary.to_csv(OUT/'year_summary.csv',index=False)
cohorts = d[d.year.isin([2023,2024])].copy()
cohorts['closed_by_30d'] = cohorts.duration_hours.between(0,720)
horizon = cohorts.groupby('year').agg(requests=('closed_by_30d','size'),
    closed_by_30d=('closed_by_30d','sum'), missing_close=('duration_hours',lambda values:values.isna().sum()))
horizon['closed_30d_pct'] = 100 * horizon.closed_by_30d / horizon.requests
horizon['missing_close_pct'] = 100 * horizon.missing_close / horizon.requests
horizon.to_csv(OUT/'fixed_horizon.csv')
print(horizon.to_string())

for name,keys in [('monthly_summary',['source_system','year','month']),('category_summary',['source_system','year','category']),('neighborhood_summary',['source_system','year','neighborhood'])]:
    summarize(keys).to_csv(OUT/(name+'.csv'),index=False)
fig,ax=plt.subplots(figsize=(11,5))
for system,g in d.groupby('source_system'):
    m=g.groupby('month').size()
    ax.plot(pd.to_datetime(m.index),m.values,label=system)
ax.set(title='Request volume by source system (2026 partial)',ylabel='Requests opened',xlabel='Open month')
ax.legend();ax.grid(alpha=.2)
fig.text(.01,.01,'Migration affects coverage. Legacy 2026 ends Nov 10; new system ends Dec 13. Reporting volume is not underlying need.',fontsize=8)
fig.tight_layout(rect=(0,.05,1,1));fig.savefig(OUT/'monthly_volume.png',dpi=160);plt.close(fig)
base=d[d.year.isin([2023,2024])]
fig,ax=plt.subplots(figsize=(9,5))
ax.hist(np.log1p(base.duration_hours.dropna()),bins=70,color='#256c9b')
ax.set(title='2023-2024 closed-request duration distribution',xlabel='log(1 + hours to administrative closure)',ylabel='Requests')
fig.text(.01,.01,'Excludes 68,605 requests without closure timestamps. Closure does not necessarily mean the underlying problem was resolved.',fontsize=8)
fig.tight_layout(rect=(0,.05,1,1));fig.savefig(OUT/'closed_duration_distribution.png',dpi=160);plt.close(fig)
top=base.groupby('category').size().nlargest(12).sort_values()
fig,ax=plt.subplots(figsize=(10,6));top.plot.barh(ax=ax,color='#256c9b')
ax.set(title='Most reported request categories, 2023-2024',xlabel='Requests opened',ylabel='')
fig.tight_layout();fig.savefig(OUT/'top_categories_2023_2024.png',dpi=160);plt.close(fig)
notes='''# Descriptive outputs

Run `python src/describe_requests.py` to rebuild these charts and CSV summaries from unchanged source snapshots.

CSVs retain source system and open year. Duration summaries use only records with closure timestamps. Empty category/neighborhood labels remain in summaries. Results are not adjusted neighborhood comparisons or causal findings.

Legacy durations use naive wall clock timestamps; new-system durations use elapsed UTC time. New-system calendar dates use America/New_York. Categories have not been mapped across systems. 2026 is partial, with legacy coverage ending before new-system coverage. Snapshot vintages and closure follow-up differ. Cross-system migration duplicates have not been ruled out; pooled record counts are not verified counts of unique real-world problems.
'''
(OUT/'README.md').write_text(notes,encoding='utf-8')
print(summary.to_string(index=False))
print('Saved to:',OUT)
