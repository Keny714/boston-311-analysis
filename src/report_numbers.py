"""Render and verify data-backed findings in the project documents."""
from pathlib import Path
import argparse
import json
import re
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DASH = ROOT/'dashboard'
START, END = '<!-- results:start -->', '<!-- results:end -->'

def load(folder, name):
    return pd.read_csv(DASH/folder/(name+'.csv'))

def table(headers, rows):
    return '\n'.join('| '+' | '.join(map(str,row))+' |' for row in
                     [headers, ['---']*len(headers), *rows])

def sensitivity_results():
    effects = load('equity','all_category_effects')
    focus = effects[effects.neighborhood.eq('West Roxbury')]
    coverage = load('equity','sensitivity_coverage').iloc[0]
    audit = load('equity','sensitivity_audit')
    km = load('equity','survival_summary')
    unclosed = focus[focus.outcome.eq('unclosed')]
    if (unclosed.effect_pp > 0).all() and (unclosed.lower_pp <= 0).all():
        lesson = ('Both estimates point in the headline direction, with West Roxbury slower than East Boston. '
                  'Both broad fits give a much smaller gap and both intervals include zero. '
                  'The restricted headline does not generalize to all request categories.')
    else:
        lesson = ('Compare the signs and intervals directly with the restricted headline. '
                  'The broader fits answer a different question with a different mix of requests.')
    return '\n\n'.join([
        '### All-category sensitivity',
        f"The source files contain {int(coverage.raw_categories)} source/category labels. The mature mapped sample has {int(coverage.mature_categories)} labels, with {int(coverage.categories_two_areas_30)} meeting the diagnostic threshold of 30 requests in at least two neighborhoods and {int(coverage.categories_all_areas_30)} meeting it in all {int(coverage.areas)}. The fixed-effects model uses within-stratum overlap.",
        table(['Input records','Valid and mapped','Mature by day 30','Valid passed SLA'],
              [(f'{audit.raw.sum():,}',f'{audit.mapped_valid.sum():,}',f'{audit.mature.sum():,}',f'{audit.sla_eligible.sum():,}')]),
        table(['Outcome','Scope','Requests fitted','Single-area rows dropped','Clusters','West minus East (pp)','95% interval','BH q','Neighborhood contrasts with q < 0.05'],
              ((r.outcome.replace('_',' '),r.scope,f'{r.requests:,}',f'{r.eligible_rows-r.requests:,}',r.clusters,
                f'{r.effect_pp:+.2f}',f'{r.lower_pp:+.2f} to {r.upper_pp:+.2f}',f'{r.q_value:.3f}',
                int((effects.loc[effects.outcome.eq(r.outcome) & effects.scope.eq(r.scope),'q_value']<.05).sum())) for r in focus.itertuples())),
        *contrast_tables(effects),
        *robustness_results(effects),
        lesson + ' The missed-SLA estimates use different denominators and target times.',
        '### Time to administrative closure',
        f"The selected legacy curves include {km.requests.sum():,} requests, with {km.censored.sum():,} right-censored. "
        'They are unadjusted within category and do not revise the matched-category headline.',
        table(['Category','Neighborhood','Requests','Right-censored','Open at day 30'],
              ((r.category,r.neighborhood,f'{r.requests:,}',f'{r.censored:,}',f'{r.unclosed30:.1%}') for r in km.itertuples())),
        '[Kaplan–Meier curves](survival_curves.png) · [All fixed-effects estimates](all_category_effects.csv)',
    ])


def contrast_tables(east):
    yield 'BH correction runs separately within each outcome, scope and reference. City mean gives every neighborhood equal weight, including East Boston. Positive values mean more non-closure or missed deadlines. Intervals are pointwise. The recorded deadline may have changed after opening.'
    for name, data in [('East Boston',east),('Equal-area city mean',load('equity','city_effects'))]:
        yield '#### Against '+name
        groups = data.groupby(['outcome','scope'],sort=False)
        for (outcome, scope), rows in groups:
            hits = rows[rows.q_value < .05]
            yield f"**{outcome.replace('_',' ')} / {scope}** (N={rows.requests.iloc[0]:,}). Surviving contrasts at q < 0.05 — " + (', '.join(hits.neighborhood) or 'none') + '.'
        yield table(['Neighborhood','30 days','30 days without parking','SLA','SLA without parking'],
                    ([area]+[f'{q:.6f}' for q in part.q_value] for area,part in data.groupby('neighborhood')))
        yield table(['Outcome','Scope','Neighborhood','Local N','Reference N','Gap (pp)','95% interval','q'],
            ((r.outcome,r.scope,r.neighborhood,r.area_n,r.east_n if name=='East Boston' else r.requests,
              f'{r.effect_pp:+.2f}',f'{r.lower_pp:+.2f} to {r.upper_pp:+.2f}',f'{r.q_value:.6f}')
             for r in data[data.q_value<.05].itertuples()))
    yield '[City contrasts with intervals](city_effects.csv) · [East Boston contrasts with intervals](all_category_effects.csv). Changing the reference changes the hypothesis. Significance in one specification alone does not establish a difference between specifications.'


def robustness_results(east):
    data = load('equity','sla_robustness')
    city = load('equity','city_effects')
    families = sum(frame.groupby(['scope','outcome']).ngroups for frame in [east,city])
    yield '### How dependent are the missed-deadline findings on request mix?'
    yield (f'The main analysis tests {families} model/reference families without an across-family adjustment. '
           'These are exploratory checks. We retain eligible elapsed targets, exclude parking and drop single-area strata in every refit. '
           'We remove each source/category pair separately, then jointly remove the two that most reduce each estimate. This selection is descriptive.')
    splits = data[data.omitted.isna()]
    yield table(['System','Area','Reference','Local N','Fit N','Gap (pp)','95% interval'],
        ((r.system,r.neighborhood,r.reference,r.area_n,r.requests,f'{r.effect_pp:+.2f}',f'{r.lower_pp:+.2f} to {r.upper_pp:+.2f}') for r in splits.itertuples()))
    rows = []
    for (name,ref), part in data.dropna(subset=['omitted']).groupby(['neighborhood','reference']):
        base = east if ref=='East Boston' else city
        original = base.query("neighborhood == @name and scope == 'Excluding parking' and outcome == 'missed_sla'").effect_pp.item()
        single = part[part.system!='Joint'].sort_values('effect_pp')
        for r in pd.concat([single.head(2),single.tail(1),part[part.system=='Joint']]).itertuples():
            rows.append((name,ref,f'{r.system} / {r.omitted}',r.requests,f'{original:+.2f}',f'{r.effect_pp:+.2f}',f'{r.effect_pp-original:+.2f}'))
    yield table(['Area','Reference','Omitted','Fit N','Original pp','Refit pp','Change pp'],rows)
    yield ('The strongest individual reductions against East Boston come from Lagan pothole reports. The two leading categories explain part of each gap, especially in West End. '
           'Both source-specific contrasts are larger in Lagan. Both Creatio intervals include zero. Pooling can obscure those differences. '
           '[All deletion and source fits](sla_robustness.csv)')


def rolling_results():
    folds = load('forecast','rolling')
    yield '### Primary Creatio evaluation'
    yield 'Category medians use at least 30 Creatio closures before April 2026 and remain fixed. Training expands from April using cases closed before each month or already past threshold. Coverage is the share of valid categorized openings with a calibrated median, before excluding deadlines beyond month-end or export. December is provisional and favors short thresholds. No summary includes that fold. Intervals use 500 opening-week bootstrap samples conditional on the fit. Few weeks make them imprecise. Lower Brier is better.'
    for label, part in folds.groupby('target'):
        if label != 'Category':
            yield '#### Separate diagnostic — missed recorded SLA'
            yield 'The snapshot has no target history. We cannot verify whether target_close_date was assigned at opening or later edited. Neither the target date nor the assigned SLA window enters the predictors. Only valid targets elapsed before month-end and export count. A late close or a case still open beyond its target counts as a miss. Retrospective scores may reflect revised deadlines.'
        yield table(['Month','Train','Valid openings','Test','Median coverage','Long or miss rate','Category AUC','Boost AUC [95%]','Category Brier','Boost Brier'],
            ((r.month+(' provisional' if r.month.endswith('-12') else ''),r.train,r.valid,r.test,f'{r.coverage:.1%}',f'{r.rate:.1%}',f'{r.baseline:.3f}',f'{r.auc:.3f} [{r.low:.3f}, {r.high:.3f}]',f'{r.baseline_brier:.3f}',f'{r.brier:.3f}') for r in part.itertuples()))


def forecast_summary():
    metrics = load('forecast','later_holdout_metrics')
    original = load('forecast','metrics')
    def pair(rows, field):
        values = rows.set_index('model')[field]
        return f"{values['Gradient boosting']:.3f}/{values['Category only']:.3f}"
    msg = 'Boosted/category-only ROC-AUC for Lagan — July–December 2024 ' + pair(original[original.subset.eq('All')],'roc_auc')
    for year in (2025,2026):
        rows = metrics[metrics.system.eq('Lagan') & metrics.year.eq(year) & metrics.subset.eq('All')]
        msg += f", {year} {pair(rows,'auc')} (N={rows.n.iloc[0]:,})"
    fixed = metrics[metrics.system.eq('Creatio') & metrics.year.eq(2026) & metrics.subset.eq('Category-specific target')]
    folds = load('forecast','rolling')
    complete = folds[folds.target.eq('Category') & ~folds.month.str.endswith('-12')]
    comparison = ("Ranking gains were clearer in July–September, when baseline AUC fell below the boosted interval. In October–November it was inside."
                  if (complete.iloc[:3].baseline < complete.iloc[:3].low).all() and
                  complete.iloc[3:].baseline.between(complete.iloc[3:].low,complete.iloc[3:].high).all()
                  else "Compare the monthly baseline with the boosted intervals in the forecast report.")
    return (msg + f". Creatio 2026 category targets scored {pair(fixed,'auc')} (N={fixed.n.iloc[0]:,}). "
            f"July–November rolling AUC was {complete.auc.min():.3f}–{complete.auc.max():.3f}. Category coverage fell from {complete.coverage.iloc[0]:.1%} to {complete.coverage.iloc[-1]:.1%}. "
            f"{comparison} These intervals describe boosted AUC, not paired differences.")


def later_results():
    holdout = load('forecast','later_holdout_metrics')
    audit = load('forecast','later_holdout_audit')
    holdout = holdout[~(holdout.system.eq('Creatio') & holdout.year.eq(2025))].copy()
    audit = audit[~(audit.system.eq('Creatio') & audit.year.eq(2025))]
    diag = holdout.system.eq('Creatio') & ~holdout.subset.eq('Category-specific target')
    holdout.loc[diag,'subset'] = 'Diagnostic — '+holdout.loc[diag,'subset']
    def number(value):
        return f'{value:.3f}' if pd.notna(value) else 'Unavailable'
    paired = holdout.pivot(index=['system','year','subset','n','positives'],columns='model',values='auc').reset_index()
    return '\n\n'.join([
        *rolling_results(), '### Annual holdouts — pooled and mixed Creatio targets are diagnostics only',
        table(['Source','Year','First eligible opening','Last evaluated opening','Training N','Warmup N','Candidate N','Invalid or uncategorized','Short follow-up','Test N','Pooled-target N'],
              ((r.system,r.year,r.holdout_start,r.holdout_end,f'{r.train:,}',f'{r.warmup_rows:,}',f'{r.period_rows:,}',
                f'{r.invalid_or_uncategorized:,}',f'{r.insufficient_followup:,}',f'{r.test:,}',f'{r.fallback_test:,}') for r in audit.itertuples())),
        table(['Source','Year','Subset','Test N','Long N','Category-only AUC','Boosted AUC'],
              ((r['system'],r['year'],r['subset'],f"{r['n']:,}",f"{r['positives']:,}",
                number(r['Category only']),number(r['Gradient boosting'])) for _,r in paired.iterrows())),
        'These holdouts assess prediction and do not revise the neighborhood equity estimates.',
        '[Calibration plot](later_calibration.png) · [Full metrics, including precision, recall and Brier score](later_holdout_metrics.csv)',
    ])


def results():
    equity = load('equity','category_adjusted_neighborhoods').sort_values('adjusted_unclosed_30d')
    audit = json.loads((DASH/'equity/analysis_audit.json').read_text(encoding='utf-8'))
    weights = load('equity','standardization_cells')[['type','year','weight']].drop_duplicates()
    parking = weights[weights.type.eq('Parking Enforcement')].weight.sum()
    scope = (f"{audit['common_support_records']:,} requests across {len(equity)} neighborhoods and "
             f"{audit['common_categories']} categories, covering {audit['common_support_fraction_of_matched']:.0%} "
             f"of matched requests. Parking Enforcement accounts for {parking:.1%} of the weight.")
    h = load('equity','heterogeneity').iloc[0]
    first, last = equity.iloc[0], equity.iloc[-1]
    gap = f"The largest observed gap was {h.observed_range_pp:.1f} percentage points ({first.census_neighborhood} {first.adjusted_unclosed_30d:.1%}, {last.census_neighborhood} {last.adjusted_unclosed_30d:.1%})."
    fixed = load('descriptive','fixed_horizon').set_index('year')
    horizon = 'Among all requests in each cohort, the share with a recorded close within 30 days was ' + ' and '.join(
        f'{r.closed_30d_pct:.1f}% in {y}' for y,r in fixed.iterrows()) + '. The share without a close date was ' + ' and '.join(
        f'{r.missing_close_pct:.1f}% in {y}' for y,r in fixed.iterrows()) + '. Closed-only medians can be biased when missing closure dates differ by cohort.'
    metrics = load('forecast','metrics')
    overall = metrics[metrics.subset.eq('All')].set_index('model')
    boosted = overall.loc['Gradient boosting']
    baseline = overall.loc['Predict all long']
    forecast = (f"On July–December 2024 Lagan data ({boosted.test_rows:,} test requests), gradient boosting reached {boosted.roc_auc:.3f} ROC-AUC, "
                f"{boosted.precision:.1%} precision and {boosted.recall:.1%} recall at a 0.50 cutoff. "
                f"{baseline.positive_share:.1%} of requests ran long, so flagging everything gives "
                f"{baseline.precision:.1%} precision and {baseline.recall:.0%} recall.")
    counts = load('descriptive','year_summary')
    monthly = load('descriptive','monthly_summary')
    peaks = monthly[monthly.year.isin(fixed.index)]
    peaks = peaks.loc[peaks.groupby('year').requests.idxmax()]
    volume = f"The five source exports contain {counts.requests.sum():,} records. The busiest opening months were " + ' and '.join(f'{row.month} ({row.requests:,})' for row in peaks.itertuples())+'.'
    correlations = load('equity','demographic_correlations')
    correlations = correlations[correlations.outcome.eq('adjusted_unclosed_30d')]
    corr = 'Exploratory correlations with adjusted nonclosure were ' + ' and '.join(
        f"{row.predictor.replace('_',' ')} {row.spearman_rho:.3f} (p={row.p_value_exploratory:.3f})"
        for row in correlations.itertuples())+'.'
    compare = 'exceeded' if h.observed_range_pp > h.null_upper_95_pp else 'was within'
    inference = (f"Cochran Q was {h.q:.2f} on {int(h.df)} degrees of freedom and I-squared was {h.i_squared_pct:.1f}%. "
        f"The observed range {compare} the centered null distribution's 95th percentile of {h.null_upper_95_pp:.1f} points "
        f"(median {h.null_median_pp:.1f} points, empirical p={h.null_range_p:.3f}). "
        f"The paired East Boston to West Roxbury difference was {h.west_minus_east_pp:.1f} points "
        f"(95% interval {h.gap_low_pp:.1f} to {h.gap_high_pp:.1f}). This interval is unadjusted for selecting the largest observed gap.")
    diag = load('forecast','hour_source_diagnostic')
    employee_share = []
    for hour in [0,9]:
        rows = diag[diag.hour.eq(hour)]
        employee_share.append(rows.loc[rows.source.eq('Employee Generated'),'n'].sum()/rows.n.sum())
    diagnostic = (f"Employee Generated tickets account for {employee_share[0]:.1%} of midnight openings and "
                  f"{employee_share[1]:.1%} at 09:00. Opening hour may partly capture how tickets are created. "
                  "This source mix alone cannot establish how much of the hour effect it explains.")
    broad = load('equity','all_category_effects')
    west = broad[broad.neighborhood.eq('West Roxbury') & broad.outcome.eq('unclosed')]
    contrasts = ' '.join(f"{r.scope} gave {r.effect_pp:+.1f} percentage points (95% interval {r.lower_pp:+.1f} to {r.upper_pp:+.1f}, N={r.requests:,})." for r in west.itertuples())
    signals = broad.query("outcome == 'missed_sla' and scope == 'Excluding parking' and q_value < .05")
    names = ' and '.join(signals.neighborhood)
    yield 'README.md', '\n\n'.join([
        '1. **The largest gap depends on request mix.** '+scope+' '+gap+' Across all categories, West Roxbury minus East Boston was '+contrasts.removeprefix('All categories gave '),
        '2. **Missed deadlines warrant review.** '+(names+' had higher missed-deadline rates than East Boston after excluding parking and correcting within that model.' if names else 'No nonparking contrast passed correction against East Boston.')+' Results are exploratory because we tested several specifications without correcting across them.',
        '3. **Forecasts transfer unevenly.** '+forecast_summary(),
        '<details><summary>Source coverage and original forecast</summary>',volume,horizon,forecast,'</details>'])
    yield 'dashboard/equity/REPORT.md', '\n\n'.join([scope+' '+gap,inference,corr,sensitivity_results(),
        table(['Category','Year','Weight'],((r.type,r.year,f'{r.weight:.6f}') for r in weights.itertuples())),
        table(['Neighborhood','30-day nonclosure','95% lower','95% upper'],
            ((r.census_neighborhood,f'{r.adjusted_unclosed_30d:.2%}',f'{r.adjusted_unclosed_30d_ci95_low:.2%}',f'{r.adjusted_unclosed_30d_ci95_high:.2%}') for r in equity.itertuples()))])
    yield 'dashboard/forecast/REPORT.md', '\n\n'.join([forecast,forecast_summary(),diagnostic,later_results(),
        f"The fitted models used {boosted.training_rows:,} training requests. Parking subsets slice the same test predictions.",
        table(['Model','Test subset','Rows','Precision','Recall','AUC','95% AUC interval','Average precision'],
            ((r.model,r.subset,f'{r.test_rows:,}',f'{r.precision:.3f}',f'{r.recall:.3f}',f'{r.roc_auc:.3f}',f'{r.auc_low:.3f} to {r.auc_high:.3f}',f'{r.average_precision:.3f}') for r in metrics.itertuples()))])
def synchronize(write=False):
    for relative, content in results():
        path = ROOT/relative
        source = path.read_text(encoding='utf-8-sig')
        pattern = re.escape(START)+r'.*?'+re.escape(END)
        if len(re.findall(pattern,source,flags=re.S)) != 1:
            raise ValueError(f'{relative} must contain exactly one results block')
        updated = re.sub(pattern,lambda _:f'{START}\n{content}\n{END}',source,flags=re.S)
        if write:
            path.write_text(updated,encoding='utf-8')
        elif source != updated:
            raise ValueError(f'{relative} has numeric findings that do not match the outputs')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--write',action='store_true')
    synchronize(parser.parse_args().write)
