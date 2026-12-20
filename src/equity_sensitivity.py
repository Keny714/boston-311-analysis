"""Fixed-effects and survival sensitivity analyses for 311 service equity."""
import numpy as np
import pandas as pd
from scipy.stats import t
from statsmodels.stats.multitest import multipletests
from statsmodels.duration.survfunc import SurvfuncRight
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from phase2_inputs import ROOT, equity_inputs

OUT = ROOT/'dashboard/equity'
STRATUM = ['system','category','month']
REFERENCE = 'East Boston'


def parking_enforcement(frame):
    return ((frame.system.eq('Lagan') & frame.category.eq('Parking Enforcement'))
            | (frame.system.eq('Creatio') & frame.category.eq('Illegal Parking')))


def fixed_effects(frame, outcome, centered=False):
    """Request-level OLS and one-way cluster covariance via frequency-weighted cells."""
    cells = frame.groupby(STRATUM+['area'],observed=True)[outcome].agg(n='size',rate='mean').reset_index()
    return fit_cells(cells, centered)


def fit_cells(cells, centered=False):
    strata = cells.groupby(STRATUM,sort=False,observed=True).ngroup().to_numpy()
    cells = cells[np.bincount(strata)[strata] > 1].reset_index(drop=True)
    strata = cells.groupby(STRATUM,sort=False,observed=True).ngroup().to_numpy()
    clusters = cells.groupby(['system','category'],sort=False,observed=True).ngroup().to_numpy()
    neighborhoods = sorted(set(cells.area)-{REFERENCE})
    if REFERENCE not in set(cells.area):
        raise ValueError('Reference neighborhood has no identifying observations')
    x = (cells.area.to_numpy()[:,None] == np.asarray(neighborhoods)).astype(float)
    y = cells.rate.to_numpy()
    n = cells.n.to_numpy()
    stratum_counts = np.bincount(strata,weights=n)
    x -= np.column_stack([np.bincount(strata,weights=n*col)/stratum_counts for col in x.T])[strata]
    y = y - (np.bincount(strata,weights=n*y)/stratum_counts)[strata]
    bread = np.linalg.inv((x.T*n)@x)
    beta = bread@((x.T*n)@y)
    residual = y-x@beta
    scores = np.column_stack([np.bincount(clusters,weights=n*residual*col) for col in x.T])
    groups = len(scores)
    parameters = len(neighborhoods)+len(stratum_counts)
    correction = groups/(groups-1)*(n.sum()-1)/(n.sum()-parameters)
    covariance = correction*bread@(scores.T@scores)@bread
    if centered:
        # Reparameterize the whole fit, including off-diagonal covariance terms.
        neighborhoods.append(REFERENCE)
        contrast = np.eye(len(neighborhoods))[:, :-1] - 1/len(neighborhoods)
        beta = contrast @ beta
        covariance = contrast @ covariance @ contrast.T
    counts = cells.groupby('area').n.sum()
    se = np.sqrt(np.maximum(0,np.diag(covariance)))
    pvalue = 2*t.sf(np.abs(beta)/se,groups-1)
    half_width = t.ppf(.975,groups-1)*se
    return pd.DataFrame(dict(neighborhood=neighborhoods,area_n=counts.loc[neighborhoods].to_numpy(),east_n=counts[REFERENCE],requests=int(n.sum()),clusters=groups,
        strata=len(stratum_counts),effect_pp=100*beta,lower_pp=100*(beta-half_width),
        upper_pp=100*(beta+half_width),p_value=pvalue,q_value=multipletests(pvalue,method='fdr_bh')[1]))


def robustness(frame):
    """Delete a source-specific category as a unit, preserving the original strata."""
    cells = frame.groupby(STRATUM+['area']).missed_sla.agg(n='size',rate='mean').reset_index()
    rows = []
    for system in cells.system.unique():
        source = cells.system.eq(system)
        for category in [None, *sorted(cells.loc[source,'category'].unique())]:
            keep = source if category is None else ~(source & cells.category.eq(category))
            for centered in (False, True):
                fit = fit_cells(cells[keep], centered)
                focus = fit[fit.neighborhood.isin(['West End','South Boston Waterfront'])]
                rows.append(focus.assign(system=system, omitted=category, reference='City mean' if centered else REFERENCE))
    return paired_deletions(cells, pd.concat(rows,ignore_index=True))


def paired_deletions(cells, single):
    # Stress-test the two deletions that most attenuate each positive estimate.
    pairs = []
    for (name, ref), group in single.dropna(subset=['omitted']).groupby(['neighborhood','reference']):
        drivers = group.nsmallest(2,'effect_pp')
        keep = pd.Series(True,index=cells.index)
        labels = []
        for r in drivers.itertuples():
            keep &= ~(cells.system.eq(r.system) & cells.category.eq(r.omitted))
            labels.append(f'{r.system} / {r.omitted}')
        fit = fit_cells(cells[keep],ref=='City mean')
        pairs.append(fit[fit.neighborhood.eq(name)].assign(system='Joint',omitted=' + '.join(labels),reference=ref))
    return pd.concat([single,*pairs],ignore_index=True)


def survival(frame):
    # Legacy years avoid migration and anchor curves in the same period as the headline.
    frame = frame[frame.month.str[:4].isin(['2023','2024'])]
    categories = frame.category.value_counts().nlargest(3).index
    areas = [REFERENCE,'West Roxbury','Dorchester']
    fig, axes = plt.subplots(1,len(categories),figsize=(13,4),sharey=True)
    rows = []
    for ax, category in zip(axes,categories):
        for area in areas:
            requests = frame[frame.category.eq(category) & frame.area.eq(area)]
            censored = (pd.to_datetime(requests.cutoff)-pd.to_datetime(requests.opened)).dt.total_seconds()/86400
            events = requests.closed.notna()
            days = requests.elapsed.div(24).where(events,censored)
            curve = SurvfuncRight(days.to_numpy(),events.to_numpy())
            observed = curve.surv_times <= 90
            at30 = np.searchsorted(curve.surv_times,30,side='right')
            steps = np.r_[0,curve.surv_times[observed],90]
            levels = np.r_[1,curve.surv_prob[observed]]
            ax.step(steps,np.r_[levels,levels[-1]],where='post',label=area)
            rows.append(dict(category=category,neighborhood=area,requests=len(requests),
                             events=int(events.sum()),censored=int((~events).sum()),
                             unclosed30=float(curve.surv_prob[at30-1]) if at30 else 1.0))
        ax.set(title=category,xlabel='Days since opening',xlim=(0,90),ylim=(0,1))
    axes[0].set_ylabel('Estimated share still open')
    axes[-1].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT/'survival_curves.png',dpi=140)
    plt.close(fig)
    return pd.DataFrame(rows)


def main():
    mapped, audits, labels = [], [], []
    for raw, eligible in equity_inputs():
        mapped.append(eligible)
        labels.append(raw[['system','category']].dropna().drop_duplicates())
        audits.append(dict(system=raw.system.iloc[0],raw=len(raw),mapped_valid=len(eligible),
                           mature=int(eligible.mature.sum()),sla_eligible=int(eligible.sla_eligible.sum())))
    sample = pd.concat(mapped,ignore_index=True)
    coverage = sample[sample.mature].groupby(['system','category','area']).size().unstack(fill_value=0)
    raw_labels = pd.concat(labels).drop_duplicates()
    pd.DataFrame([dict(raw_categories=len(raw_labels),mature_categories=len(coverage),
        categories_two_areas_30=int(coverage.ge(30).sum(axis=1).ge(2).sum()),
        categories_all_areas_30=int(coverage.ge(30).all(axis=1).sum()),areas=coverage.shape[1])]).to_csv(
            OUT/'sensitivity_coverage.csv',index=False)
    pd.DataFrame(audits).to_csv(OUT/'sensitivity_audit.csv',index=False)
    results, centered = [], []
    for outcome, eligibility in [('unclosed','mature'),('missed_sla','sla_eligible')]:
        cohort = sample[sample[eligibility]]
        for scope, rows in [('All categories',cohort),('Excluding parking',cohort[~parking_enforcement(cohort)])]:
            centered.append(fixed_effects(rows,outcome,True).assign(outcome=outcome,scope=scope,eligible_rows=len(rows)))
            results.append(fixed_effects(rows,outcome).assign(outcome=outcome,scope=scope,eligible_rows=len(rows)))
    results = pd.concat(results,ignore_index=True)
    results.to_csv(OUT/'all_category_effects.csv',index=False)
    pd.concat(centered).to_csv(OUT/"city_effects.csv",index=False)
    robustness(sample[sample.sla_eligible & ~parking_enforcement(sample)]).to_csv(OUT/'sla_robustness.csv',index=False)
    km = survival(sample)
    km.to_csv(OUT/'survival_summary.csv',index=False)
    print(results[results.neighborhood.eq('West Roxbury')].to_string(index=False))
    print(km.to_string(index=False))


if __name__ == '__main__':
    main()
