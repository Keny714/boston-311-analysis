"""Build a self-contained, offline dashboard from all five local snapshots."""
from pathlib import Path
import base64, gzip, json
from html import escape
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
raw=ROOT/'data/raw'
groups=[]
for filename in ['lagan_311_open_data_2023_rvsd3.csv','lagan_311_open_data_2024_rvsd3.csv','legacy_2025.csv','legacy_2026.csv','new_system_2025_2026.csv']:
    new=filename.startswith('new')
    cols=['open_date','close_date','service_name','neighborhood'] if new else ['open_dt','closed_dt','type','neighborhood']
    data=pd.read_csv(raw/filename,usecols=cols).rename(columns=dict(zip(cols,['o','c','category','area'])))
    opened=pd.to_datetime(data.o,format='mixed',utc=new)
    closed=pd.to_datetime(data.c,format='mixed',utc=new)
    cutoff = max(opened.max(), closed.max())
    data['recent'] = opened > cutoff - pd.Timedelta(days=90)
    data['hours']=(closed-opened).dt.total_seconds()/3600
    data['month']=(opened.dt.tz_convert('America/New_York') if new else opened).dt.strftime('%Y-%m')
    for (month,category,area),g in data.fillna({'category':'Unknown','area':'Unknown'}).groupby(['month','category','area']):
        minutes=np.rint(g.hours.dropna()*60).astype(int)
        groups.append([month,'New' if new else 'Legacy',category,area,len(g),minutes.tolist(), bool(g.recent.any())])
payload=base64.b64encode(gzip.compress(json.dumps(groups,separators=(',',':')).encode())).decode()
equity=pd.read_csv(ROOT/'dashboard/equity/category_adjusted_neighborhoods.csv').sort_values('adjusted_unclosed_30d',ascending=False)
bars=''.join(f'<tr><td>{escape(r.census_neighborhood)}</td><td>{100*r.adjusted_unclosed_30d:.1f}%</td><td>{100*r.adjusted_unclosed_30d_ci95_low:.1f}–{100*r.adjusted_unclosed_30d_ci95_high:.1f}%</td></tr>' for r in equity.itertuples())
transition = pd.read_csv(ROOT/'dashboard/equity/transition_neighborhoods.csv')
coverage = pd.read_csv(ROOT/'dashboard/equity/transition_neighborhood_coverage.csv')
# Pool source-specific expected counts, preserving the peer benchmark for each system.
combined = transition.groupby(['year','area'], as_index=False)[['size','sum','expected']].sum()
combined['observed_pct'] = 100 * combined['sum'] / combined['size']
combined['expected_pct'] = 100 * combined['expected'] / combined['size']
combined['gap_pp'] = combined['observed_pct'] - combined['expected_pct']
combined['system'] = 'Combined'
combined_coverage = []
for year, rows in combined.groupby('year'):
    sources = coverage[coverage.year == year]
    dates = '; '.join(f'{row.system} through {row.last_eligible_open}' for row in sources.itertuples())
    combined_coverage.append(dict(year=year, system='Combined', displayed=int(rows['size'].sum()), areas=len(rows), last_eligible_open=dates))
transition = pd.concat([transition, combined], ignore_index=True)
coverage = pd.concat([pd.DataFrame(combined_coverage), coverage], ignore_index=True)
combined.to_csv(ROOT/'dashboard/equity/combined_neighborhoods.csv', index=False)
panels = []
options = []
for cohort in coverage.itertuples():
    key = f'{cohort.year}-{cohort.system}'
    options.append(f'<option value="{key}">{cohort.year} &mdash; {cohort.system} system</option>')
    selected = transition[(transition.year==cohort.year) & (transition.system==cohort.system)]
    observed = selected.observed_pct / 100
    margin = 196 * np.sqrt(observed * (1-observed) / selected['size'])
    selected = selected.assign(low=selected.gap_pp-margin, high=selected.gap_pp+margin)
    records = ''.join(f'<tr><td>{escape(row.area)}</td><td>{row.size:,}</td><td>{row.observed_pct:.1f}%</td><td>{row.expected_pct:.1f}%</td><td>{row.gap_pp:+.1f}</td><td>{row.low:+.1f} to {row.high:+.1f}</td></tr>' for row in selected.sort_values('area').itertuples())
    panels.append(f'<div data-period="{key}" hidden><p>{cohort.displayed:,} comparable requests across {cohort.areas} neighborhoods. Latest eligible opening {cohort.last_eligible_open}.</p><p>Expected rates use other Boston neighborhoods in the same system, opening month and category. A positive gap means more requests stayed open past 30 days than expected for the local request mix. Each source comparison requires 30 peer requests and 100 qualifying requests per displayed neighborhood. Combined views pool these eligible source records and their expected counts. Coverage differs by system. Possible migration duplicates across systems remain unresolved.</p><p>Small gaps can reflect noise. The approximate 95% intervals use binomial standard errors and treat the expected rate as fixed.</p><details><summary>View neighborhood results</summary><div style="overflow:auto"><table><thead><tr><th>Neighborhood</th><th>Requests</th><th>Open past 30 days</th><th>Expected</th><th>Gap (pp)</th><th>Approx. 95% interval (pp)</th></tr></thead><tbody>{records}</tbody></table></div></details></div>')
audit = json.loads((ROOT/'dashboard/equity/analysis_audit.json').read_text(encoding='utf-8'))
weights = pd.read_csv(ROOT/'dashboard/equity/standardization_cells.csv')[['type','year','weight']].drop_duplicates()
parking_weight = weights.loc[weights.type.eq('Parking Enforcement'),'weight'].sum()
high, low = equity.iloc[0], equity.iloc[-1]
baseline_scope = (f"Fixed 2023&ndash;2024 comparison across {len(equity)} neighborhoods. Each receives the same "
                  f"mix of {len(weights)} category-year combinations. The {audit['common_support_records']:,} "
                  f"comparable requests cover {audit['common_support_fraction_of_matched']:.0%} of geographically matched records.")
baseline_gap = (f"The largest observed gap in adjusted 30-day nonclosure was between "
                f"{escape(low.census_neighborhood)} ({low.adjusted_unclosed_30d:.1%}) and "
                f"{escape(high.census_neighborhood)} ({high.adjusted_unclosed_30d:.1%}).")
def neighborhood_map():
    from shapely.geometry import shape
    from shapely.ops import polylabel
    features = json.loads((raw/'geography/census2020_bg_neighborhoods.json').read_bytes())['features']
    geometry = {f['properties']['BlockGr202']: shape(f['geometry']) for f in features}
    shapes = {name: g.simplify(55) for name,g in geometry.items()}
    bounds = np.array([g.bounds for name,g in shapes.items() if name in set(equity.census_neighborhood)])
    x,y = bounds[:,:2].min(axis=0)
    right,top = bounds[:,2:].max(axis=0)
    scale = 500/(top-y)
    svg = [f'<svg role="group" aria-label="Census neighborhoods" viewBox="-5 -5 {(right-x)*scale+10:.1f} 510">']
    for r in equity.sort_values('census_neighborhood').itertuples():
        g = shapes[r.census_neighborhood]
        anchor = polylabel(max(getattr(g,'geoms',[g]),key=lambda poly: poly.area), tolerance=25)
        adjacent = [name for name, other in geometry.items() if name != r.census_neighborhood
                    and other.distance(geometry[r.census_neighborhood]) < 1]
        path = ''
        for poly in getattr(g,'geoms',[g]):
            for ring in [poly.exterior,*poly.interiors]:
                path += 'M'+' '.join(f'{(a-x)*scale:.1f},{(top-b)*scale:.1f}' for a,b,*_ in ring.coords)+'Z'
        svg.append(f'<path d="{path}" fill-rule="evenodd" tabindex="0" role="button" data-neighbors="{escape("|".join(adjacent))}" data-x="{(anchor.x-x)*scale:.1f}" data-y="{(top-anchor.y)*scale:.1f}" data-name="{escape(r.census_neighborhood)}" data-values="{r.adjusted_unclosed_30d*100},{r.common_support_requests}"/>')
    return ''.join(svg)+'</svg>'


def interval_table(rows, title, extent, local=False):
    """Plot the same estimates and bounds that appear as accessible table text."""
    lo, hi = extent

    def pos(value):
        return 100 * (value-lo)/(hi-lo)

    count = 'Local N' if local else 'Model N'
    label = 'Neighborhood' if local else 'Comparison'
    html = [f'<table class="forest" aria-label="{escape(title)}"><thead><tr>'
            f'<th scope="col">{label}</th><th class="axis" aria-hidden="true">'
            f'<span style="left:{pos(0)}%">0 pp</span></th>'
            f'<th scope="col">Gap [95% interval] · pp</th><th scope="col">{count}</th>'
            '<th scope="col">BH q</th></tr></thead><tbody>']
    for name, n, estimate, a, b, q in sorted(rows, key=lambda r: -r[2]):
        hit = q is not None and q < .05
        q_text = '—' if q is None else f'{q:.5f}'
        flag = '<span class="flag">BH signal</span>' if hit else ''
        html.append(f'<tr class="{"hit" if hit else ""}"><th scope="row">{escape(name)}{flag}</th>'
                    f'<td class="plot" aria-hidden="true"><i style="left:{pos(0)}%"></i>'
                    f'<b style="left:{pos(a)}%;width:{pos(b)-pos(a)}%"></b>'
                    f'<em style="left:{pos(estimate)}%"></em></td>'
                    f'<td>{estimate:+.2f} [{a:+.2f}, {b:+.2f}]</td>'
                    f'<td>{n:,}</td><td>{q_text}</td></tr>')
    return ''.join(html) + '</tbody></table>'


def forest():
    folder = ROOT/'dashboard/equity'
    h = pd.read_csv(folder/'heterogeneity.csv').iloc[0]
    effects = pd.read_csv(folder/'all_category_effects.csv')
    rows = [(f"{weights.type.nunique()} categories · 30 days",audit['common_support_records'],
             h.west_minus_east_pp,h.gap_low_pp,h.gap_high_pp,None)]
    for r in effects[effects.neighborhood.eq('West Roxbury')].itertuples():
        label = '30 days' if r.outcome=='unclosed' else 'Missed SLA'
        rows.append((r.scope+' · '+label,r.requests,r.effect_pp,r.lower_pp,r.upper_pp,r.q_value))
    extent = (min(0,min(r[3] for r in rows))-1, max(0,max(r[4] for r in rows))+1)
    return interval_table(rows, 'West Roxbury minus East Boston', extent)


def sla_panel():
    folder = ROOT/'dashboard/equity'
    city = pd.read_csv(folder/'city_effects.csv').query("outcome == 'missed_sla'")
    west = pd.read_csv(folder/'all_category_effects.csv').query(
        "neighborhood == 'West Roxbury' and outcome == 'unclosed' and scope == 'All categories'").iloc[0]
    extent = city[['lower_pp','upper_pp']].abs().max().max()
    panels, findings = [], []
    for scope, group in city.groupby('scope'):
        names = ', '.join(escape(n) for n in group.loc[group.q_value < .05,'neighborhood']) or 'none'
        findings.append(f'{scope} — {names}.')
        panel = [f'<article><h3>{scope}</h3><p>Model N = {group.requests.iloc[0]:,}</p>']
        rows = [(r.neighborhood, r.area_n, r.effect_pp, r.lower_pp, r.upper_pp, r.q_value)
                for r in group.itertuples()]
        panel.append(interval_table(rows, 'Missed SLA vs city mean · '+scope,
                                    (-extent*1.04, extent*1.04), local=True))
        panels.append(''.join(panel)+'</article>')
    gap = (f'Across all categories the West Roxbury minus East Boston 30-day gap is {west.effect_pp:+.2f} pp '
           f'(95% interval {west.lower_pp:+.2f} to {west.upper_pp:+.2f}, N = {west.requests:,}).')
    if west.lower_pp <= 0 <= west.upper_pp:
        gap += ' This smaller gap includes zero in its interval.'
    signals = 'Missed deadlines vs the equal-neighborhood mean, after correction within each model. '+ ' '.join(findings)
    signals += ' These signals are exploratory because we fit several specifications.'
    return ''.join(panels), gap, signals, west.effect_pp


panels_sla, broad_gap, signals, west_gap = sla_panel()
template=(ROOT/'dashboard/template.html').read_text(encoding='utf-8-sig')
template = template.replace('SLA_PANEL',panels_sla).replace('BROAD_GAP',broad_gap).replace('SLA_SIGNALS',signals)
template = template.replace('CATEGORY_COUNT',str(weights.type.nunique()))
template = template.replace('MAP_SVG',neighborhood_map()).replace('FOREST_ROWS',forest())
template = template.replace('BASELINE_SCOPE',baseline_scope).replace('BASELINE_GAP',baseline_gap)
template = template.replace('PARKING_WEIGHT',f'Parking Enforcement accounts for {parking_weight:.1%} of the comparison weight.')

h = pd.read_csv(ROOT/'dashboard/equity/heterogeneity.csv').iloc[0]
annual = pd.read_csv(ROOT/'dashboard/forecast/rolling.csv')
complete = annual[annual.target.eq('Category') & ~annual.month.str.endswith('-12')]
template = template.replace('HEADLINE',f'{h.west_minus_east_pp:.1f}&nbsp;percentage points')
template = template.replace('WIDE_ESTIMATE',f'{west_gap:.2f}&nbsp;points')
template = template.replace('COVERAGE_LIMIT',f"Creatio category coverage fell from {complete.coverage.iloc[0]:.1%} in July to {complete.coverage.iloc[-1]:.1%} in November {complete.month.iloc[-1][:4]}.")
template = template.replace('RECORDS',f"{sum(g[4] for g in groups):,}")
template = template.replace('ALL_MAP_ROWS',''.join(
    f'<tr><td>{escape(r.census_neighborhood)}</td><td>{r.common_support_requests:,}</td>'
    f'<td>{r.adjusted_unclosed_30d:.1%}</td><td>{r.adjusted_unclosed_30d_ci95_low:.1%}–{r.adjusted_unclosed_30d_ci95_high:.1%}</td></tr>'
    for r in equity.itertuples()))
site=ROOT/'docs';site.mkdir(exist_ok=True)
(site/'index.html').write_text(template.replace('DATA_PLACEHOLDER',payload).replace('EQUITY_PLACEHOLDER',bars).replace('PERIOD_OPTIONS',''.join(options)).replace('TRANSITION_PANELS',''.join(panels)),encoding='utf-8')
print('Dashboard records:',sum(g[4] for g in groups),'HTML bytes:',(site/'index.html').stat().st_size)
