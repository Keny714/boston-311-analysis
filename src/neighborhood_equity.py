"""Join ACS block groups to official Boston Census neighborhoods and compare 311 cohorts.
Rebuild: python src/neighborhood_equity.py
Inputs are immutable source snapshots. No database credentials required.
"""
from pathlib import Path
from analysis_helpers import not_closed_by, standardization_weights, week_resample_counts
import json,hashlib
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
from shapely.geometry import shape
from shapely import make_valid, points, STRtree
from pyproj import Transformer
from scipy.stats import mannwhitneyu,spearmanr
from statsmodels.stats.multitest import multipletests
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
OUT=ROOT/'dashboard/equity';OUT.mkdir(parents=True,exist_ok=True)
PROC=ROOT/'data/processed';PROC.mkdir(parents=True,exist_ok=True)
GEO=ROOT/'data/raw/geography';ACS=ROOT/'data/raw/acs2024'
features=json.loads((GEO/'census2020_bg_neighborhoods.json').read_bytes())['features']
names=np.array([f['properties']['BlockGr202'] for f in features])
polys=np.array([make_valid(shape(f['geometry'])) for f in features],dtype=object)
tree=STRtree(polys)
# Both official files use EPSG:2249. Validate containment by projected area.
bg=json.loads((GEO/'census2020_blockgroups.json').read_bytes())['features']
cross=[]
for f in bg:
 g=make_valid(shape(f['geometry']))
 overlaps=[(polys[i].intersection(g).area/g.area,int(i)) for i in tree.query(g)] if g.area else []
 fraction,idx=max(overlaps,default=(0,-1))
 cross.append({'GEOID':f['properties']['GEOID20'],'census_neighborhood':names[idx] if fraction>=.99 else None,'overlap_fraction':fraction})
cross=pd.DataFrame(cross)
cross.to_csv(PROC/'block_group_neighborhood_crosswalk.csv',index=False)
# Read all original table rows in chunks; select official Boston block groups by exact GEOID.
parts=[]
for table in ['b01003','b25003','b19001']:
 keep=[]
 for chunk in pd.read_csv(ACS/f'acsdt5y2024-{table}.dat',sep='|',dtype=str,chunksize=75000):
  ids=chunk.GEO_ID.str.replace('1500000US','',regex=False)
  mask=chunk.GEO_ID.str.startswith('1500000US') & ids.isin(cross.GEOID)
  if mask.any():
   z=chunk.loc[mask].copy();z['GEOID']=ids[mask];keep.append(z.drop(columns='GEO_ID'))
 if not keep:raise ValueError('No matching ACS block groups: '+table)
 t=pd.concat(keep,ignore_index=True)
 assert not t.GEOID.duplicated().any()
 for col in t.columns.drop('GEOID'):
  t[col]=pd.to_numeric(t[col],errors='coerce');t.loc[t[col]<0,col]=np.nan
 parts.append(t)
acs=cross.copy()
for t in parts:acs=acs.merge(t,on='GEOID',how='left',validate='one_to_one')
acs.to_csv(PROC/'acs2024_boston_block_groups.csv',index=False)
# Neighborhood medians are estimated from summed B19001 income bands, never averages of medians.
bounds=np.array([0,10000,15000,20000,25000,30000,35000,40000,45000,50000,60000,75000,100000,125000,150000,200000,np.inf])
bincols=[f'B19001_E{i:03d}' for i in range(2,18)]
rows=[]
for n,g in acs.dropna(subset=['census_neighborhood']).groupby('census_neighborhood'):
 estcols=['B01003_E001','B25003_E001','B25003_E003','B19001_E001']+bincols
 # Never silently turn unavailable estimates into zero.
 complete=g[estcols].notna().all(axis=1)
 if not complete.all():raise ValueError(f'Missing ACS estimate in {n}: {int((~complete).sum())} block groups')
 counts=g[bincols].sum().values.astype(float);total=counts.sum()
 assert np.isclose(total,g.B19001_E001.sum()),'Income band total mismatch'
 median=np.nan;median_band_lower=np.nan
 if total>0:
  j=int(np.searchsorted(counts.cumsum(),total/2));before=counts[:j].sum()
  median_band_lower=bounds[j]
  if np.isfinite(bounds[j+1]):median=bounds[j]+(total/2-before)/counts[j]*(bounds[j+1]-bounds[j])
 def rss(col):
  return np.sqrt(np.square(g[col]).sum()) if g[col].notna().all() else np.nan
 hh=g.B25003_E001.sum();rent=g.B25003_E003.sum()
 rows.append({'census_neighborhood':n,'acs_period':'2020-2024','block_groups':len(g),'population':g.B01003_E001.sum(),'population_moe90_approx':rss('B01003_M001'),'occupied_households':hh,'occupied_households_moe90_approx':rss('B25003_M001'),'renter_households':rent,'renter_households_moe90_approx':rss('B25003_M003'),'renter_share':rent/hh if hh else np.nan,'median_household_income_approx':median,'median_income_band_lower':median_band_lower})
demographics=pd.DataFrame(rows)
demographics.to_csv(PROC/'acs2024_neighborhood_demographics.csv',index=False)
# Map requests using coordinates to the same Census neighborhood approximation.
project=Transformer.from_crs('EPSG:4326','EPSG:2249',always_xy=True)
frames=[];assignment_audit=[]
for year in [2023,2024]:
 fn=f'lagan_311_open_data_{year}_rvsd3.csv'
 d=pd.read_csv(ROOT/'data/raw'/fn,usecols=['case_enquiry_id','open_dt','closed_dt','case_status','type','neighborhood','latitude','longitude'],dtype=str)
 lon=pd.to_numeric(d.longitude,errors='coerce');lat=pd.to_numeric(d.latitude,errors='coerce')
 valid=lon.between(-72,-70)&lat.between(41,43)
 assigned=np.full(len(d),None,dtype=object)
 ids=np.flatnonzero(valid.to_numpy())
 x,y=project.transform(lon[valid].to_numpy(),lat[valid].to_numpy())
 pair=tree.query(points(x,y),predicate='intersects')
 # Points on a shared boundary are ambiguous; omit rather than arbitrarily assigning.
 uq,counts=np.unique(pair[0],return_counts=True)
 ambiguous=uq[counts>1]
 ok=~np.isin(pair[0],ambiguous)
 assigned[ids[pair[0,ok]]]=names[pair[1,ok]]
 d['census_neighborhood']=assigned
 o=pd.to_datetime(d.open_dt,format='mixed',errors='raise')
 c=pd.to_datetime(d.closed_dt,format='mixed',errors='raise')
 d['duration_hours']=(c-o).dt.total_seconds()/3600
 assert not d.duration_hours.lt(0).any()
 d['year']=year
 d['open_week']=o.dt.to_period('W').astype(str)
 # All cohort members have >=365 days observation by the snapshot revision date.
 inconsistent=d.case_status.eq('Closed') & c.isna()
 d['capped_365_hours']=d.duration_hours.fillna(8760).clip(upper=8760)
 d['unclosed_at_30d']=not_closed_by(d.duration_hours,720)
 d['unclosed_at_365d']=not_closed_by(d.duration_hours,8760)
 assignment_audit.append({'year':year,'rows':len(d),'assigned':int(d.census_neighborhood.notna().sum()),'missing_or_outside_coordinates':int((~valid).sum()),'ambiguous_boundary':len(ambiguous),'valid_coordinates_outside_neighborhoods':int(valid.sum()-d.census_neighborhood.notna().sum()-len(ambiguous)),'closed_status_without_close_timestamp_excluded':int(inconsistent.sum())})
 frames.append(d.loc[~inconsistent,['case_enquiry_id','year','open_week','type','neighborhood','census_neighborhood','duration_hours','capped_365_hours','unclosed_at_30d','unclosed_at_365d']])
d=pd.concat(frames,ignore_index=True)
assert not d.case_enquiry_id.duplicated().any()
pd.DataFrame(assignment_audit).to_csv(OUT/'geography_assignment_audit.csv',index=False)
d.drop(columns='neighborhood').to_csv(PROC/'equity_cohort_2023_2024.csv',index=False)
matched=d.dropna(subset=['census_neighborhood']).copy()
# Common-support direct standardization: same category-year weights in every neighborhood.
# Require >=1000 requests total per neighborhood and >=30 per category-year cell.
ns=matched.census_neighborhood.value_counts()
eligible=ns[ns>=1000].index
model=matched[matched.census_neighborhood.isin(eligible)].copy()
cellcounts=model.groupby(['type','year','census_neighborhood']).size().unstack('census_neighborhood').reindex(columns=eligible).fillna(0)
common=cellcounts.index[(cellcounts>=30).all(axis=1)]
assert len(common)>0,'No categories have common support; revise design explicitly.'
model=model.set_index(['type','year']).loc[common].reset_index()
weights=standardization_weights(model.groupby(['type','year']).size())
cells=model.groupby(['census_neighborhood','type','year']).agg(n=('case_enquiry_id','size'),mean_capped_hours=('capped_365_hours','mean'),unclosed_30d=('unclosed_at_30d','mean'),unclosed_365d=('unclosed_at_365d','mean')).reset_index()
cells=cells.merge(weights.rename('weight'),on=['type','year'],validate='many_to_one')
cells.to_csv(OUT/'standardization_cells.csv',index=False)
cells.groupby('census_neighborhood').agg(equal_cell_unclosed_30d=('unclosed_30d','mean'),equal_cell_capped_hours=('mean_capped_hours','mean')).reset_index().to_csv(OUT/'equal_cell_weight_sensitivity.csv',index=False)
result=[]
for n,g in cells.groupby('census_neighborhood'):
 result.append({'census_neighborhood':n,'common_support_requests':int(g.n.sum()),'category_year_cells':len(g),'adjusted_mean_capped_hours':float((g.weight*g.mean_capped_hours).sum()),'adjusted_unclosed_30d':float((g.weight*g.unclosed_30d).sum()),'adjusted_unclosed_365d':float((g.weight*g.unclosed_365d).sum())})
adjusted=pd.DataFrame(result).merge(demographics,on='census_neighborhood',validate='one_to_one')
# Resample shared opening-week clusters within each year; keep pooled standardization weights fixed.
rng=np.random.default_rng(311)
neighborhood_order=list(adjusted.census_neighborhood)
replicates={key:np.zeros((500,len(neighborhood_order))) for key in ['unclosed_at_30d','capped_365_hours']}
for yr in sorted(model.year.unique()):
 z=model[model.year==yr]
 categories=sorted(z.type.unique())
 columns=pd.MultiIndex.from_product([neighborhood_order,categories],names=['census_neighborhood','type'])
 grouped=z.groupby(['open_week','census_neighborhood','type'])
 counts=grouped.size().unstack(['census_neighborhood','type']).reindex(columns=columns).fillna(0)
 draws=week_resample_counts(rng,len(counts),500)
 denominator=draws @ counts.to_numpy()
 assert (denominator>0).all(), 'Bootstrap loses a required category cell'
 w=np.array([weights.loc[(cat,yr)] for cat in categories])
 for key in replicates:
  totals=grouped[key].sum().unstack(['census_neighborhood','type']).reindex(index=counts.index,columns=columns).fillna(0)
  means=(draws @ totals.to_numpy())/denominator
  replicates[key]+=(means.reshape(500,len(neighborhood_order),len(categories))*w).sum(axis=2)
for key,label in [('unclosed_at_30d','adjusted_unclosed_30d'),('capped_365_hours','adjusted_mean_capped_hours')]:
 adjusted[label+'_ci95_low']=np.quantile(replicates[key],.025,axis=0)
 adjusted[label+'_ci95_high']=np.quantile(replicates[key],.975,axis=0)
adjusted.to_csv(OUT/'category_adjusted_neighborhoods.csv',index=False)
# Joint opening-week bootstrap, centered at the observed estimates under the null.
observed = adjusted.adjusted_unclosed_30d.to_numpy()
draws = replicates['unclosed_at_30d']
se = draws.std(axis=0, ddof=1)
weights_q = 1 / se**2
def cochran_q(estimates):
    mean = np.average(estimates, weights=weights_q, axis=-1)
    return ((estimates - np.expand_dims(mean, -1))**2 * weights_q).sum(axis=-1)

q = cochran_q(observed)
df = len(observed) - 1
null_draws = draws - observed
null_ranges = 100 * np.ptp(null_draws, axis=1)
observed_range = 100 * np.ptp(observed)
east = neighborhood_order.index('East Boston')
west = neighborhood_order.index('West Roxbury')
gap_draws = 100 * (draws[:,west] - draws[:,east])
low, high = np.quantile(gap_draws,[.025,.975])
pd.DataFrame({'null_range_pp':null_ranges}).to_csv(OUT/'null_range_bootstrap.csv',index=False)
pd.DataFrame({'neighborhood':neighborhood_order,'se':se}).to_csv(OUT/'neighborhood_bootstrap_se.csv',index=False)
heterogeneity = dict(q=q, df=df, i_squared_pct=100*max(0, (q-df)/q) if q else 0,
    q_bootstrap_p=(1+np.count_nonzero(cochran_q(null_draws)>=q))/(len(draws)+1),
    observed_range_pp=observed_range, null_median_pp=np.median(null_ranges),
    null_upper_95_pp=np.quantile(null_ranges,.95),
    null_range_p=(1+np.count_nonzero(null_ranges>=observed_range))/(len(draws)+1),
    west_minus_east_pp=100*(observed[west]-observed[east]), gap_low_pp=low, gap_high_pp=high)
pd.DataFrame([heterogeneity]).to_csv(OUT/'heterogeneity.csv',index=False)
print(heterogeneity)

# Within-category effect sizes: compare each neighborhood with the other matched neighborhoods.
# Rank-biserial >0 means larger capped wait in the focal neighborhood. BH across all tests.
tests=[]
for cat,yr in common:
 z=matched[matched.type.eq(cat) & matched.year.eq(yr)]
 for n in eligible:
  a=z.loc[z.census_neighborhood.eq(n),'capped_365_hours'].to_numpy()
  b=z.loc[~z.census_neighborhood.eq(n),'capped_365_hours'].to_numpy()
  if len(a)<100 or len(b)<100:continue
  u,p=mannwhitneyu(a,b,alternative='two-sided',method='asymptotic')
  tests.append({'category':cat,'year':int(yr),'census_neighborhood':n,'n_focal':len(a),'n_other':len(b),'median_focal_capped_hours':float(np.median(a)),'median_other_capped_hours':float(np.median(b)),'rank_biserial':float(2*u/(len(a)*len(b))-1),'p_value':float(p)})
tests=pd.DataFrame(tests)
tests['q_value_bh']=multipletests(tests.p_value,method='fdr_bh')[1]
tests.to_csv(OUT/'within_category_tests.csv',index=False)
# Ecological associations: n neighborhoods, not n requests; ACS uncertainty is not propagated.
correlations=[]
for variable in ['median_household_income_approx','renter_share']:
 for outcome in ['adjusted_mean_capped_hours','adjusted_unclosed_30d']:
  z=adjusted[[variable,outcome]].dropna()
  rho,p=spearmanr(z[variable],z[outcome])
  correlations.append({'predictor':variable,'outcome':outcome,'neighborhoods':len(z),'spearman_rho':float(rho),'p_value_exploratory':float(p)})
pd.DataFrame(correlations).to_csv(OUT/'demographic_correlations.csv',index=False)
# Coverage audit; common support is explicitly narrower than the full city cohort.
coverage={'cohort_records':len(d),'coordinate_matched_records':len(matched),'eligible_neighborhoods':len(eligible),'excluded_small_neighborhoods':ns[ns<1000].to_dict(),'common_category_year_cells':len(common),'common_categories':len(set(common.get_level_values(0))),'common_support_records':len(model),'common_support_fraction_of_matched':len(model)/len(matched),'census_block_groups':len(cross),'assigned_block_groups':int(cross.census_neighborhood.notna().sum()),'demographic_neighborhoods':len(demographics)}
(OUT/'analysis_audit.json').write_text(json.dumps(coverage,indent=2),encoding='utf-8')
fig,ax=plt.subplots(figsize=(10,7))
p=adjusted.sort_values('adjusted_unclosed_30d')
ax.barh(p.census_neighborhood,p.adjusted_unclosed_30d*100,color='#256c9b')
ax.errorbar(p.adjusted_unclosed_30d*100,p.census_neighborhood,xerr=np.vstack([(p.adjusted_unclosed_30d-p.adjusted_unclosed_30d_ci95_low).clip(lower=0),(p.adjusted_unclosed_30d_ci95_high-p.adjusted_unclosed_30d).clip(lower=0)])*100,fmt='none',ecolor='black',capsize=2)
ax.set(xlabel='Category-year standardized percentage not closed within 30 days',title='Comparable request categories, 2023-2024 cohorts')
fig.text(.01,.01,'Common support: 3 categories, 24% of matched requests. Error bars: 95% opening-week bootstrap intervals.\nAdjusts category-year mix only; Census neighborhood approximation; no causal claim.',fontsize=8)
fig.tight_layout(rect=(0,.05,1,1));fig.savefig(OUT/'adjusted_neighborhood_comparison.png',dpi=160);plt.close(fig)
fig,ax=plt.subplots(figsize=(8,6))
ax.scatter(adjusted.median_household_income_approx,adjusted.adjusted_unclosed_30d*100)
ax.set(xlabel='Approximate neighborhood median household income (2024 dollars)',ylabel='Adjusted % not closed within 30 days',title='Neighborhood income and administrative closure times')
fig.text(.01,.01,'Exploratory ecological association; estimated income medians and ACS sampling uncertainty; not causation.',fontsize=8)
fig.tight_layout(rect=(0,.05,1,1));fig.savefig(OUT/'income_wait_association.png',dpi=160);plt.close(fig)
print(json.dumps(coverage,indent=2))
print(pd.DataFrame(correlations).to_string(index=False))
print(adjusted[['census_neighborhood','adjusted_unclosed_30d','adjusted_mean_capped_hours']].sort_values('adjusted_unclosed_30d').to_string(index=False))
