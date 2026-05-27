import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '35_time_series_decomposition',
    'section': 'time',
    'title': 'Time Series Decomposition',
    'description': 'Trend, seasonality, and residual decomposition of annual revenue',
    'requires': ['movies'],
    'figures': ['35_time_series_decomposition.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    movies_with_date = movies.dropna(subset=['release_year'])
    movies_with_date = movies_with_date[(movies_with_date['release_year'] >= 1900) & (movies_with_date['release_year'] <= 2020)]
    movies_by_year = movies_with_date.groupby('release_year').size().reset_index(name='count')

    try:
        from statsmodels.tsa.seasonal import seasonal_decompose
        movies_by_year_ts = movies_by_year.set_index('release_year')['count']
        movies_by_year_ts.index = pd.RangeIndex(start=movies_by_year_ts.index[0],
                                                  stop=movies_by_year_ts.index[-1] + 1, step=1)
        movies_by_year_ts = movies_by_year_ts.reindex(pd.RangeIndex(
            start=movies_by_year_ts.index[0], stop=movies_by_year_ts.index[-1] + 1, step=1))
        movies_by_year_ts = movies_by_year_ts.ffill().bfill()
        if len(movies_by_year_ts) > 20:
            decomposition = seasonal_decompose(movies_by_year_ts, model='multiplicative', period=10)
            fig, axes = plt.subplots(4, 1, figsize=(14, 12))
            decomposition.observed.plot(ax=axes[0], title='Observed')
            decomposition.trend.plot(ax=axes[1], title='Trend')
            decomposition.seasonal.plot(ax=axes[2], title='Seasonal (10-year cycle)')
            decomposition.resid.plot(ax=axes[3], title='Residual')
            for a in axes:
                a.set_ylabel('Count')
            plt.suptitle('Time Series Decomposition: Movies per Year', fontsize=14, fontweight='bold')
            plt.tight_layout()
            fig.savefig(os.path.join(output_dir, '35_time_series_decomposition.png'), dpi=150, bbox_inches='tight')
            plt.close(fig)
            report['has_decomposition'] = True
            report['figures'] = ['35_time_series_decomposition.png']
        else:
            report['has_decomposition'] = False
            report['figures'] = []
    except Exception:
        report['has_decomposition'] = False
        report['figures'] = []

    return report
