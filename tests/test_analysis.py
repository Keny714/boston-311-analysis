import numpy as np
import pandas as pd

from analysis_helpers import (
    build_open_features,
    not_closed_by,
    standardization_weights,
    week_resample_counts,
)


def test_standardization_weights_sum_to_one_for_each_neighborhood():
    cells = pd.DataFrame({'area':['A','A','B','B'],'type':['trash','roads']*2,'count':[90,10,30,70]})
    weights = standardization_weights(cells.groupby('type')['count'].sum())
    weighted = cells.join(weights.rename('weight'),on='type')
    np.testing.assert_allclose(weighted.groupby('area').weight.sum(),[1,1])
    assert weights['trash'] == .6


def test_opening_week_bootstrap_is_seeded():
    draws = week_resample_counts(np.random.default_rng(311),8,15)
    np.testing.assert_array_equal(draws,week_resample_counts(np.random.default_rng(311),8,15))
    assert not np.array_equal(draws,week_resample_counts(np.random.default_rng(312),8,15))
    np.testing.assert_array_equal(draws.sum(axis=1),np.full(15,8))


def test_open_features_exclude_targets_and_future_closure_information():
    requests = pd.DataFrame({'open_dt':pd.to_datetime(['2024-01-01','2024-01-02','2024-01-03']),
        'closed_dt':pd.to_datetime(['2024-01-02 12:00','2024-01-05',None],format='mixed'),
        'type':['roads']*3,'neighborhood':['A']*3,'long':[False,True,True],'hours':[36,72,np.nan]})
    features = build_open_features(requests)
    assert features.columns.tolist() == ['type','neighborhood','weekday','season','hour','backlog']
    assert features.backlog.tolist() == [0,1,1]
    changed = requests.copy()
    changed.loc[0,'closed_dt'] = pd.Timestamp('2024-01-02 18:00')
    changed.loc[1,'closed_dt'] = pd.NaT
    changed['long'] = False
    changed['hours'] = 0
    pd.testing.assert_frame_equal(features, build_open_features(changed))

    # With no closure between the second and third opening, the third sees both earlier cases.
    changed.loc[0, 'closed_dt'] = pd.Timestamp('2024-01-04')
    reopened_comparison = build_open_features(changed)
    assert reopened_comparison.backlog.tolist() == [0, 1, 2]
    pd.testing.assert_frame_equal(features.iloc[:2], reopened_comparison.iloc[:2])



def test_missing_close_counts_as_unclosed_at_horizon():
    assert not_closed_by(pd.Series([None,24,720,721]),720).tolist() == [True,False,False,True]

def test_frequency_weighted_fixed_effects_match_request_level_ols():
    from scipy.stats import t
    from statsmodels.api import OLS
    from equity_sensitivity import fixed_effects

    rng = np.random.default_rng(311)
    rows = []
    for category in ('road','trash','tree','parking'):
        for month in ('2024-01','2024-02'):
            for area, probability in [('East Boston',.3),('West Roxbury',.5),('Dorchester',.4)]:
                n = int(rng.integers(10,30))
                rows.extend(('Lagan',category,month,area,value) for value in rng.binomial(1,probability,n))
    frame = pd.DataFrame(rows,columns=['system','category','month','area','unclosed'])
    strata = pd.get_dummies(frame.category+' '+frame.month,dtype=float)
    strata['West Roxbury'] = frame.area.eq('West Roxbury').astype(float)
    strata['Dorchester'] = frame.area.eq('Dorchester').astype(float)
    explicit = OLS(frame.unclosed,strata).fit(cov_type='cluster',cov_kwds={'groups':frame.category})
    weighted = fixed_effects(frame,'unclosed').set_index('neighborhood')
    for area in ('West Roxbury','Dorchester'):
        np.testing.assert_allclose(weighted.loc[area,'effect_pp'],100*explicit.params[area])
        np.testing.assert_allclose(weighted.loc[area,'upper_pp'],
                                   100*(explicit.params[area]+t.ppf(.975,3)*explicit.bse[area]))


def test_known_contrasts_overlap_and_fdr():
    from equity_sensitivity import fixed_effects
    rows = []
    for i in range(5):
        for j, area in enumerate(['East Boston','B','C','D']):
            count = 4 + j + (i-2)*(1 if j%2 else -1)
            rows.extend(('Lagan',str(i),'Jan',area,k<count) for k in range(12))
    frame = pd.DataFrame(rows+[('Lagan','isolated','Feb','B',True)],
                         columns=['system','category','month','area','y'])
    fit = fixed_effects(frame,'y')
    np.testing.assert_allclose(fit.effect_pp,100*np.arange(1,4)/12)
    assert (fit.requests==len(rows)).all() and (fit.strata==5).all()
    assert fit.sort_values('p_value').q_value.is_monotonic_increasing
    assert abs(fixed_effects(frame,'y',True).effect_pp.sum()) < 1e-10


def test_fold_label_must_be_known_before_split():
    from forecast_later import known_before
    dates = lambda days: pd.Series(pd.to_datetime(days,unit='D'))
    assert known_before(dates([1,4,None,3,None]),dates([5,5,2,3,4]),
                        pd.Timestamp(3,unit='D')).tolist()==[True,False,True,False,False]


def test_sql_matches_python():
    import sqlite3
    from sqlite_report import load, queries
    frame = pd.DataFrame(dict(system=['Lagan']*3,category=['Parking Enforcement','Road','Road'],
        neighborhood='A',month='Jan',opened=pd.Timestamp('2024-01-01'),cutoff=pd.Timestamp('2024-02-15'),
        elapsed=[24,None,-1],closed=pd.to_datetime(['2024-01-02',None,'2023-12-31']),valid=[True,True,False]))
    with sqlite3.connect(':memory:') as db:
        load(db,[frame])
        month, category, area, parking, system = list(queries(db))
    assert month.volume.sum()==category.volume.sum()==system.volume.sum()==frame.valid.sum()
    assert system.closures.sum()==frame.loc[frame.valid,'closed'].count()
    assert area.open_share.item()==parking.parking_share.item()==.5


def test_deletions_and_source_splits_are_distinct():
    from equity_sensitivity import robustness
    rows = []
    rng = np.random.default_rng(311)
    for system in ['Lagan','Creatio']:
        for category in ['roads','trash','trees','lights']:
            for area in ['East Boston','South Boston Waterfront','West End']:
                rows.extend((system,category,'Jan',area,y) for y in rng.binomial(1,.4,20))
    frame = pd.DataFrame(rows,columns=['system','category','month','area','missed_sla'])
    results = robustness(frame)
    assert results[results.omitted.isna()].requests.eq(len(frame)//2).all()
    assert results[results.system.eq('Joint')].requests.eq(len(frame)-120).all()
    single = results[results.omitted.notna() & results.system.ne('Joint')]
    assert single.requests.eq(len(frame)-60).all()
    assert len(single)==32
