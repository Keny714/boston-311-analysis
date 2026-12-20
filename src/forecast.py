"""Predict whether time to administrative closure exceeds a historical category median."""
from pathlib import Path
from analysis_helpers import CATEGORICAL_FEATURES as cats, FORECAST_FEATURES as features, build_open_features, week_resample_counts
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler, OrdinalEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.pipeline import make_pipeline
from sklearn.inspection import permutation_importance
from sklearn.metrics import precision_score, recall_score, roc_auc_score, average_precision_score

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dashboard/forecast'
OUT.mkdir(exist_ok=True, parents=True)
frames = []
for year in (2023, 2024):
    cols = ['open_dt','closed_dt','type','neighborhood','case_status','source']
    frames.append(pd.read_csv(ROOT / f'data/raw/lagan_311_open_data_{year}_rvsd3.csv', usecols=cols))
data = pd.concat(frames, ignore_index=True)
for col in ['open_dt','closed_dt']:
    data[col] = pd.to_datetime(data[col], format='mixed')
data = data.sort_values('open_dt').reset_index(drop=True)
data['hours'] = (data.closed_dt-data.open_dt).dt.total_seconds()/3600
# Freeze thresholds before training begins, using closures observable on that date.
cut = pd.Timestamp('2023-07-01')
history = data[data.closed_dt.lt(cut)].groupby('type').hours.agg(['median','size'])
threshold = data.type.map(history.loc[history['size'] >= 30, 'median'])
data['long'] = data.hours.gt(threshold) | data.closed_dt.isna()
eligible = threshold.notna() & ~(data.case_status.eq('Closed') & data.closed_dt.isna())
data[features] = build_open_features(data)
split=pd.Timestamp('2024-07-01')
deadline=data.open_dt+pd.to_timedelta(threshold,unit='h')
train=eligible & data.open_dt.ge(cut) & data.open_dt.lt(split) & (deadline.lt(split) | data.closed_dt.lt(split))
test=eligible & data.open_dt.ge(split) & deadline.lt(pd.Timestamp('2026-09-18'))
def scores(y,p):
    return dict(precision=precision_score(y,p>=.5,zero_division=0), recall=recall_score(y,p>=.5,zero_division=0),roc_auc=roc_auc_score(y,p) if y.nunique()>1 else np.nan,average_precision=average_precision_score(y,p))
models={
    'Logistic regression':make_pipeline(ColumnTransformer([('cat',OneHotEncoder(handle_unknown='ignore'),cats),('num',StandardScaler(),['backlog'])]),LogisticRegression(max_iter=400)),
    'Gradient boosting':make_pipeline(ColumnTransformer([('cat',OrdinalEncoder(handle_unknown='use_encoded_value',unknown_value=-1),cats),('num','passthrough',['backlog'])]),HistGradientBoostingClassifier(categorical_features=list(range(len(cats))),max_iter=100,random_state=311,early_stopping=False))}
def auc_interval(frame):
    """Resample opening weeks and compute tie-aware weighted ROC-AUC."""
    frame = frame.sort_values('prob').reset_index(drop=True)
    week, weeks = pd.factorize(frame.open_dt.dt.to_period('W'))
    draws = week_resample_counts(np.random.default_rng(311), len(weeks), 500)
    labels = frame.long.to_numpy(dtype=int)
    probabilities = frame.prob.to_numpy()
    starts = np.r_[0, np.flatnonzero(np.diff(probabilities)) + 1]
    values = []
    for draw in draws:
        weights = draw[week]
        positive = np.add.reduceat(weights * labels, starts)
        negative = np.add.reduceat(weights * (1-labels), starts)
        pairs = positive.sum() * negative.sum()
        if pairs:
            values.append(positive @ (negative.cumsum() - negative / 2) / pairs)
    return np.quantile(values, [.025, .975]) if values else (np.nan, np.nan)


hold = data.loc[test].copy()
training = data.loc[train]
category_rates = training.groupby('type').long.mean()
predictions = {
    'Predict all long': np.ones(len(hold)),
    'Category only': hold.type.map(category_rates).fillna(training.long.mean()).to_numpy(),
}
results, groups, importance, calibration, cutoffs = [], [], [], [], []
for name, model in models.items():
    model.fit(training[features], training.long)
    predictions[name] = model.predict_proba(hold[features])[:,1]
    for area, group in hold.assign(prob=predictions[name]).groupby('neighborhood'):
        groups.append(dict(model=name, neighborhood=area, n=len(group), positives=group.long.sum(), **scores(group.long,group.prob)))
    sample = hold.sample(min(len(hold),8000),random_state=311)
    imp = permutation_importance(model,sample[features],sample.long,scoring='roc_auc',n_repeats=3,random_state=311)
    importance.extend(dict(model=name,feature=k,auc_drop=v) for k,v in zip(features,imp.importances_mean))

parking = hold.type.eq('Parking Enforcement')
for name, probabilities in predictions.items():
    scored = hold.assign(prob=probabilities)
    for subset, rows in [('All', scored), ('Excluding parking', scored[~parking]), ('Parking only', scored[parking])]:
        lower, upper = auc_interval(rows)
        results.append(dict(model=name, subset=subset, training_rows=len(training), test_rows=len(rows),
                            positive_share=rows.long.mean(), auc_low=lower, auc_high=upper, **scores(rows.long,rows.prob)))
    # Equal-count deciles, breaking tied scores in chronological opening order.
    ordered = scored.sort_values('prob', kind='stable')
    for number, indices in enumerate(np.array_split(np.arange(len(ordered)),10), start=1):
        rows = ordered.iloc[indices]
        calibration.append(dict(model=name, decile=number, n=len(rows), mean_score=rows.prob.mean(), observed_rate=rows.long.mean()))
    for cutoff in [.3,.4,.5,.6,.7]:
        flagged = probabilities >= cutoff
        cutoffs.append(dict(model=name, cutoff=cutoff, flagged=int(flagged.sum()),
                            precision=precision_score(hold.long,flagged,zero_division=0),
                            recall=recall_score(hold.long,flagged,zero_division=0)))

diagnostic = hold.assign(source=hold.source.fillna('Unknown')).groupby(['hour','source']).long.agg(n='size', long_rate='mean')
diagnostic.to_csv(OUT/'hour_source_diagnostic.csv')
for filename, rows in [('metrics',results),('neighborhood_metrics',groups),
                       ('permutation_importance',importance),('calibration',calibration),('cutoffs',cutoffs)]:
    pd.DataFrame(rows).to_csv(OUT/(filename+'.csv'),index=False)
history.to_csv(OUT/'historical_thresholds.csv')
print(pd.DataFrame(results).to_string(index=False))
