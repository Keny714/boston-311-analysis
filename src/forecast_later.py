"""Evaluate opening-time forecasting after 2024 using chronological source-specific fits."""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score, precision_score, recall_score, roc_auc_score, brier_score_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OrdinalEncoder

from analysis_helpers import CATEGORICAL_FEATURES, FORECAST_FEATURES, build_open_features
from phase2_inputs import ROOT, read_requests

OUT = ROOT/'dashboard/forecast'


def predict(train_frame, hold):
    model = make_pipeline(
        ColumnTransformer([('category',OrdinalEncoder(handle_unknown='use_encoded_value',unknown_value=-1),
                            CATEGORICAL_FEATURES),('backlog','passthrough',['backlog'])]),
        HistGradientBoostingClassifier(categorical_features=list(range(len(CATEGORICAL_FEATURES))),
                                       max_iter=100,random_state=311,early_stopping=False))
    model.fit(train_frame[FORECAST_FEATURES],train_frame.long)
    hold['model'] = model.predict_proba(hold[FORECAST_FEATURES])[:,1]


def known_before(closed, deadline, start):
    return closed.lt(start) | deadline.lt(start)


def rolling(frame):
    def utc(month):
        return month.tz_localize('America/New_York').tz_convert('UTC').tz_localize(None)

    april = utc(pd.Timestamp('2026-04-01'))
    valid = frame.valid & frame.category.notna()
    history = frame[valid & frame.closed_dt.lt(april)].groupby('type').elapsed.agg(['size','median'])
    hours = frame.type.map(history.loc[history['size'].ge(30),'median'])
    threshold = frame.open_dt + pd.to_timedelta(hours,unit='h')
    target = pd.to_datetime(frame.target,utc=True).dt.tz_localize(None)
    rows = []
    for month in pd.date_range('2026-07-01','2026-12-01',freq='MS'):
        start, end = utc(month), utc(month + pd.offsets.MonthBegin())
        period = valid & frame.open_dt.ge(start) & frame.open_dt.lt(end)
        for label, deadline in [('Category',threshold),('Recorded SLA',target)]:
            usable = valid & deadline.ge(frame.open_dt)
            train = usable & frame.open_dt.ge(april) & frame.open_dt.lt(start)
            train &= known_before(frame.closed_dt,deadline,start)
            test = period & usable & deadline.lt(end) & deadline.lt(frame.cutoff)
            missed = frame.closed_dt.isna() | frame.closed_dt.gt(deadline)
            earlier = frame[train].assign(long=missed[train])
            hold = frame[test].assign(long=missed[test])
            predict(earlier,hold)
            baseline = hold.type.map(earlier.groupby('type').long.mean()).fillna(earlier.long.mean())
            weeks = hold.local_open.dt.to_period('W').factorize()[0]
            rng = np.random.default_rng(311)
            draws = rng.multinomial(weeks.max()+1,np.full(weeks.max()+1,1/(weeks.max()+1)),500)
            auc = [roc_auc_score(hold.long,hold.model,sample_weight=w[weeks]) for w in draws
                   if hold.long[w[weeks]>0].nunique()==2]
            low, high = np.quantile(auc,[.025,.975])
            rows.append(dict(month=month.strftime('%Y-%m'),target=label,train=len(earlier),test=len(hold),
                valid=int(period.sum()),coverage=hours[period].notna().mean(),rate=hold.long.mean(),
                baseline=roc_auc_score(hold.long,baseline),auc=roc_auc_score(hold.long,hold.model),
                low=low,high=high,brier=brier_score_loss(hold.long,hold.model),
                baseline_brier=brier_score_loss(hold.long,baseline)))
    pd.DataFrame(rows).to_csv(OUT/'rolling.csv',index=False)


def fit_cohort(frame, system, year):
    new = system == 'Creatio'
    calibration = pd.Timestamp('2025-10-01' if new else '2023-07-01')
    split = pd.Timestamp('2025-12-01' if new and year == 2025 else f'{year}-01-01')
    if new:
        calibration = calibration.tz_localize('America/New_York').tz_convert('UTC').tz_localize(None)
        split = split.tz_localize('America/New_York').tz_convert('UTC').tz_localize(None)
    prior = frame[frame.valid & frame.category.notna() & frame.closed_dt.lt(calibration)]
    historical = prior.groupby('type').elapsed.agg(['size','median'])
    medians = historical.loc[historical['size'].ge(30),'median']
    fallback = float(prior.elapsed.median())
    if not np.isfinite(fallback):
        raise ValueError(f'No historical closures for {system}')
    hours = frame.type.map(medians).fillna(fallback)
    deadline = frame.open_dt + pd.to_timedelta(hours,unit='h')
    long = frame.closed_dt.isna() | frame.elapsed.gt(hours)
    eligible = frame.valid & frame.category.notna()
    train = eligible & frame.open_dt.ge(calibration) & frame.open_dt.lt(split)
    train &= deadline.lt(split) | frame.closed_dt.lt(split)
    period = frame.local_open.dt.year.eq(year) & frame.open_dt.ge(split)
    # A positive or negative label can be known without waiting beyond the snapshot
    # if a close was recorded by then. Require equal opportunity to cross the threshold.
    test = period & eligible & deadline.le(frame.cutoff)
    train_frame = frame.loc[train].assign(long=long[train])
    hold = frame.loc[test].assign(long=long[test]).copy()
    train_category = train_frame.groupby('type').long.mean()
    hold['category_target'] = hold.type.isin(medians.index)
    hold['unseen'] = ~hold.type.isin(train_category.index)
    hold['parking'] = hold.type.eq('Illegal Parking' if new else 'Parking Enforcement')
    hold['baseline'] = hold.type.map(train_category).fillna(train_frame.long.mean())
    predict(train_frame, hold)
    audit = dict(system=system,year=year,train=len(train_frame),period_rows=int(period.sum()),
                 warmup_rows=int((frame.local_open.dt.year.eq(year) & ~period).sum()),
                 invalid_or_uncategorized=int((period & ~eligible).sum()),
                 insufficient_followup=int((period & eligible & ~test).sum()),test=len(hold),
                 fallback_hours=fallback,fallback_test=int((test & ~frame.type.isin(medians.index)).sum()),
                 holdout_start=frame.loc[period,'local_open'].min().date().isoformat(),
                 holdout_end=hold.local_open.max().date().isoformat())
    return hold, audit


def main():
    snapshots = pd.concat([frame for frame in read_requests()],ignore_index=True)
    results, audits, calibration = [], [], []
    for system, group in snapshots.groupby('system'):
        group = group.copy()
        for source, normalized in [('opened','open_dt'),('closed','closed_dt')]:
            values = pd.to_datetime(group[source],utc=True)
            group[normalized] = values.dt.tz_localize(None)
        group['cutoff'] = pd.to_datetime(group.cutoff,utc=True).dt.tz_localize(None)
        group['type'] = group.category
        group = group.loc[group.open_dt.notna()].sort_values('open_dt').reset_index(drop=True)
        # Retain physical time for the backlog. Use Boston time for calendar predictors.
        features = build_open_features(group)
        group[FORECAST_FEATURES] = features
        group['weekday'] = group.local_open.dt.day_of_week.astype(str)
        group['hour'] = group.local_open.dt.hour.astype(str)
        group['season'] = ((group.local_open.dt.month%12)//3).astype(str)
        if system == "Creatio":
            rolling(group)
        for year in (2025,2026):
            hold, audit = fit_cohort(group,system,year)
            audits.append(audit)
            masks = [('All',pd.Series(True,index=hold.index)),('Parking only',hold.parking),
                     ('Excluding parking',~hold.parking),('Unseen categories',hold.unseen),
                     ('Category-specific target',hold.category_target),('Pooled target',~hold.category_target),
                     ('Unseen parking',hold.unseen & hold.parking),('Unseen non-parking',hold.unseen & ~hold.parking)]
            for label, mask in masks:
                rows = hold[mask]
                for name,column in [('Category only','baseline'),('Gradient boosting','model')]:
                    target, score = rows.long, rows[column]
                    results.append(dict(system=system,year=year,subset=label,model=name,n=len(rows),
                        positives=int(target.sum()),prevalence=target.mean(),
                        auc=roc_auc_score(target,score) if target.nunique()==2 else np.nan,
                        average_precision=average_precision_score(target,score) if target.nunique()==2 else np.nan,
                        precision=precision_score(target,score.ge(.5),zero_division=0) if len(rows) else np.nan,
                        recall=recall_score(target,score.ge(.5),zero_division=0) if len(rows) else np.nan,
                        brier=brier_score_loss(target,score) if len(rows) else np.nan))
            for name,column in [('Category only','baseline'),('Gradient boosting','model')]:
                if system == "Creatio" and year == 2026:
                    hold = hold[hold.category_target]
                bins = pd.cut(hold[column],np.linspace(0,1,11),include_lowest=True)
                for interval, rows in hold.groupby(bins,observed=True):
                    calibration.append(dict(system=system,year=year,model=name,bin=str(interval),n=len(rows),
                                            mean_prediction=rows[column].mean(),observed=rows.long.mean()))
    metrics = pd.DataFrame(results)
    metrics.to_csv(OUT/'later_holdout_metrics.csv',index=False)
    pd.DataFrame(audits).to_csv(OUT/'later_holdout_audit.csv',index=False)
    calibrated = pd.DataFrame(calibration)
    calibrated.to_csv(OUT/'later_calibration.csv',index=False)
    fig, axes = plt.subplots(1,3,figsize=(12,4),sharex=True,sharey=True)
    for ax, ((system,year),rows) in zip(axes.flat,calibrated[~(calibrated.system.eq("Creatio") & calibrated.year.eq(2025))].groupby(['system','year'])):
        ax.plot([0,1],[0,1],'--',color='gray',label='Perfect calibration')
        for name, part in rows.groupby('model'):
            ax.scatter(part.mean_prediction,part.observed,s=15+70*np.sqrt(part.n/part.n.max()),label=name)
        ax.set(title=f'{system} {year}' + (' category targets' if system=='Creatio' else ''),xlabel='Mean prediction',ylabel='Observed fraction long',xlim=(0,1),ylim=(0,1))
    axes[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT/'later_calibration.png',dpi=140)
    plt.close(fig)
    print(pd.DataFrame(audits).to_string(index=False))
    print(metrics[metrics.subset.isin(['All','Unseen categories','Parking only','Excluding parking'])].to_string(index=False))


if __name__ == '__main__':
    main()
