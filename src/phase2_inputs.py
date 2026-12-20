"""Read the saved snapshots into a common schema without changing the inputs."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FILES = ('lagan_311_open_data_2023_rvsd3.csv','lagan_311_open_data_2024_rvsd3.csv',
         'legacy_2025.csv','legacy_2026.csv','new_system_2025_2026.csv')


def read_requests(root=ROOT):
    for filename in FILES:
        new = filename.startswith('new')
        columns = (['open_date','close_date','service_name','target_close_date']
                   if new else ['open_dt','closed_dt','type','sla_target_dt'])
        common = ['latitude','longitude','case_status','neighborhood']
        frame = pd.read_csv(root/'data/raw'/filename,usecols=columns+common)
        frame = frame.rename(columns=dict(zip(columns,['opened','closed','category','target'])))
        for column in ('opened','closed','target'):
            frame[column] = pd.to_datetime(frame[column],format='mixed',errors='coerce',utc=new)
        frame['system'] = 'Creatio' if new else 'Lagan'
        frame['cutoff'] = max(frame.opened.max(),frame.closed.max())
        frame['elapsed'] = (frame.closed-frame.opened).dt.total_seconds()/3600
        local = frame.opened.dt.tz_convert('America/New_York').dt.tz_localize(None) if new else frame.opened
        frame['local_open'] = local
        frame['month'] = local.dt.strftime('%Y-%m')
        frame['valid'] = (frame.opened.notna() & ~frame.elapsed.lt(0)
                          & ~(frame.case_status.eq('Closed') & frame.closed.isna()))
        yield frame


def add_census_neighborhood(frame, root=ROOT):
    import json
    import numpy as np
    from pyproj import Transformer
    from shapely import STRtree, make_valid, points
    from shapely.geometry import shape

    geometry = json.loads((root/'data/raw/geography/census2020_bg_neighborhoods.json').read_bytes())['features']
    names = np.array([feature['properties']['BlockGr202'] for feature in geometry])
    tree = STRtree([make_valid(shape(feature['geometry'])) for feature in geometry])
    project = Transformer.from_crs(4326,2249,always_xy=True)
    lat = pd.to_numeric(frame.latitude,errors='coerce')
    lon = pd.to_numeric(frame.longitude,errors='coerce')
    possible = lat.between(41,43) & lon.between(-72,-70)
    pair = tree.query(points(*project.transform(lon[possible].to_numpy(),lat[possible].to_numpy())),
                      predicate='intersects')
    unique = np.bincount(pair[0],minlength=int(possible.sum()))[pair[0]] == 1
    areas = np.full(len(frame),None,dtype=object)
    areas[np.flatnonzero(possible)[pair[0,unique]]] = names[pair[1,unique]]
    return frame.assign(area=areas)


def equity_inputs():
    for raw in read_requests():
        flag = raw.valid & raw.category.notna()
        mapped = add_census_neighborhood(raw.loc[flag].copy()).dropna(subset=['area'])
        mapped['mature'] = mapped.opened + pd.Timedelta(days=30) <= mapped.cutoff
        mapped['unclosed'] = mapped.closed.isna() | mapped.elapsed.gt(720)
        mapped['sla_eligible'] = mapped.target.between(mapped.opened,mapped.cutoff)
        mapped['missed_sla'] = mapped.closed.isna() | mapped.closed.gt(mapped.target)
        yield raw, mapped


if __name__ == '__main__':
    raw_counts, eligible, sla = [], [], []
    for raw, mapped in equity_inputs():
        raw_counts.append(raw[['system','category']].drop_duplicates())
        eligible.append(mapped.loc[mapped.mature,['system','category','area']])
        sla.append((raw.system.iloc[0],len(raw),int(raw.target.notna().sum()),int(mapped.sla_eligible.sum())))
    raw_counts = pd.concat(raw_counts).dropna().drop_duplicates()
    eligible = pd.concat(eligible)
    counts = eligible.groupby(['system','category','area']).size().unstack(fill_value=0)
    supported = counts.ge(30).sum(axis=1)
    print(f'Raw source/category pairs: {len(raw_counts)}. Mapped mature rows: {len(eligible)}. Areas: {counts.shape[1]}')
    print(raw_counts.groupby('system').size())
    print(counts.groupby(level=0).size())
    print('Categories with >=30 requests in at least two neighborhoods:',int(supported.ge(2).sum()))
    print('Categories with >=30 requests in every observed neighborhood:',int(supported.eq(counts.shape[1]).sum()))
    print('SLA column nonnull / mapped valid target already passed by extract:',sla)
