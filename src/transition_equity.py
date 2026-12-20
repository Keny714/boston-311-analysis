"""Compare mature 311 cohorts with Boston peers of the same source, opening month and type."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
from shapely import points, make_valid, STRtree
from shapely.geometry import shape
from pyproj import Transformer

raw = ROOT/'data/raw'
out = ROOT/'dashboard/equity'
features = json.loads((raw/'geography/census2020_bg_neighborhoods.json').read_bytes())['features']
tree = STRtree([make_valid(shape(f['geometry'])) for f in features])
names = np.array([f['properties']['BlockGr202'] for f in features])
project = Transformer.from_crs(4326, 2249, always_xy=True)
tables, audits = [], []
for filename in ['legacy_2025.csv','legacy_2026.csv','new_system_2025_2026.csv']:
    new = filename.startswith('new')
    fields = ['open_date','close_date','service_name'] if new else ['open_dt','closed_dt','type']
    data = pd.read_csv(raw/filename,usecols=fields+['latitude','longitude','case_status'])
    opened = pd.to_datetime(data[fields[0]],format='mixed',utc=new)
    closed = pd.to_datetime(data[fields[1]],format='mixed',utc=new)
    local = opened.dt.tz_convert('America/New_York') if new else opened
    # Use the latest observed timestamp as evidence of follow-up in this export.
    cutoff = max(opened.max(),closed.max())
    mature = opened + pd.Timedelta(days=30) <= cutoff
    assert not (closed < opened).any()
    lat = pd.to_numeric(data.latitude,errors='coerce')
    lon = pd.to_numeric(data.longitude,errors='coerce')
    valid = lat.between(41,43) & lon.between(-72,-70)
    pair = tree.query(points(*project.transform(lon[valid].to_numpy(),lat[valid].to_numpy())),predicate='intersects')
    counts = np.bincount(pair[0],minlength=valid.sum())
    unique = counts[pair[0]] == 1
    area = np.full(len(data),None,dtype=object)
    area[np.flatnonzero(valid)[pair[0,unique]]] = names[pair[1,unique]]
    frame = pd.DataFrame(dict(area=area,category=data[fields[2]],month=local.dt.strftime('%Y-%m'),
                              late=closed.isna() | ((closed-opened)>pd.Timedelta(days=30))))
    usable = mature & ~(closed.isna() & data.case_status.eq('Closed'))
    for year in sorted(local.dt.year.unique()):
        mask = local.dt.year.eq(year)
        g = frame[mask & usable].dropna()
        cells = g.groupby(['month','category','area']).late.agg(['size','sum']).reset_index()
        totals = cells.groupby(['month','category'])[['size','sum']].transform('sum')
        peer_n = totals['size']-cells['size']
        cells = cells.assign(expected=cells['size']*(totals['sum']-cells['sum'])/peer_n.where(peer_n>0))
        compared = cells[peer_n>=30].groupby('area')[['size','sum','expected']].sum()
        result = compared[compared['size']>=100].copy()
        result['observed_pct'] = 100*result['sum']/result['size']
        result['expected_pct'] = 100*result.expected/result['size']
        result['gap_pp'] = result.observed_pct-result.expected_pct
        system = 'New' if new else 'Legacy'
        result['year']=year
        result['system']=system
        tables.append(result.reset_index())
        audits.append(dict(year=int(year),system=system,source_rows=int(mask.sum()),mature=int((mask&mature).sum()),eligible_mapped=len(g),displayed=int(result['size'].sum()),areas=len(result),last_eligible_open=str(local[mask&mature].max())[:10]))
pd.concat(tables).to_csv(out/'transition_neighborhoods.csv',index=False)
pd.DataFrame(audits).to_csv(out/'transition_neighborhood_coverage.csv',index=False)
print(pd.DataFrame(audits).to_string(index=False))
