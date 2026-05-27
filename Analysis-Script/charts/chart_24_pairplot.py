import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '24_pairplot',
    'section': 'correlation',
    'title': 'Feature Pairplot',
    'description': 'Scatter matrix showing bivariate distributions and histograms',
    'requires': ['movies'],
    'figures': ['24_pairplot.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    numeric_cols = ['budget', 'revenue', 'runtime', 'vote_average', 'vote_count', 'popularity']
    corr_data = movies[numeric_cols].dropna()
    pairplot_sample = corr_data.sample(n=min(3000, len(corr_data)), random_state=42)
    pairplot_cols = ['budget', 'revenue', 'runtime', 'vote_average', 'vote_count']
    pairplot_labels = {'budget': 'Budget', 'revenue': 'Revenue', 'runtime': 'Runtime',
                       'vote_average': 'Vote Avg', 'vote_count': 'Vote Count'}
    g = sns.pairplot(pairplot_sample[pairplot_cols].rename(columns=pairplot_labels),
                     diag_kind='kde', plot_kws={'alpha': 0.15, 's': 8},
                     diag_kws={'alpha': 0.6}, corner=True)
    g.fig.suptitle('Pairplot of Movie Features (sampled)', fontsize=14, fontweight='bold', y=1.02)
    g.fig.savefig(os.path.join(output_dir, '24_pairplot.png'), dpi=150, bbox_inches='tight')
    plt.close(g.fig)

    report['figures'] = ['24_pairplot.png']
    return report
