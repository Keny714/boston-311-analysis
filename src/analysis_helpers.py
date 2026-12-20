"""Pure helpers for closure metrics, bootstrapping and forecast features."""
import numpy as np

CATEGORICAL_FEATURES = ['type','neighborhood','weekday','season','hour']
FORECAST_FEATURES = CATEGORICAL_FEATURES + ['backlog']


def build_open_features(data):
    """Use chronological input and closure events observable by each opening."""
    data = data[['open_dt','closed_dt','type','neighborhood']].copy()
    # Prior seven days of same-category arrivals still open at the new opening time.
    data['backlog'] = 0
    for _, rows in data.groupby('type').groups.items():
        group = data.loc[rows]
        opened = group.open_dt.to_numpy()
        closed = group.closed_dt.to_numpy()
        # Each prior arrival contributes to all later openings until closure or day seven.
        start = opened.searchsorted(opened,side='right')
        end_time = np.minimum(np.where(np.isnat(closed),opened+np.timedelta64(7,'D'),closed),opened+np.timedelta64(7,'D'))
        end = opened.searchsorted(end_time,side='left')
        end = np.maximum(end,start)
        delta = np.bincount(start,minlength=len(group)+1)-np.bincount(end,minlength=len(group)+1)
        data.loc[rows,'backlog'] = delta.cumsum()[:-1]
    data['weekday'] = data.open_dt.dt.day_of_week.astype(str)
    data['season'] = ((data.open_dt.dt.month%12)//3).astype(str)
    data['hour'] = data.open_dt.dt.hour.astype(str)
    data[CATEGORICAL_FEATURES]=data[CATEGORICAL_FEATURES].fillna('Unknown')
    return data[FORECAST_FEATURES]


def not_closed_by(duration_hours, horizon_hours):
    return duration_hours.isna() | duration_hours.gt(horizon_hours)


def standardization_weights(counts):
    return counts / counts.sum()


def week_resample_counts(rng, n_weeks, n_replicates):
    return rng.multinomial(n_weeks, np.full(n_weeks, 1 / n_weeks), size=n_replicates)
