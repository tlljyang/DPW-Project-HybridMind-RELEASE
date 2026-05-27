import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '22_correlation_matrix',
    'section': 'correlation',
    'title': 'Feature Correlation Matrix',
    'description': 'Pairwise correlation heatmap of numeric features',
    'requires': ['movies'],
    'figures': ['22_correlation_matrix.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    numeric_cols = ['budget', 'revenue', 'runtime', 'vote_average', 'vote_count', 'popularity']
    corr_data = movies[numeric_cols].dropna()
    corr_matrix = corr_data.corr()
    report['correlation_matrix'] = corr_matrix.round(3).to_dict()

    fig, ax = plt.subplots(figsize=(10, 8))
    mask = np.triu(np.ones_like(corr_matrix, dtype=bool), k=1)
    sns.heatmap(corr_matrix, mask=mask, annot=True, fmt='.2f', cmap='RdBu_r', center=0,
                square=True, linewidths=0.5, ax=ax)
    ax.set_title('Correlation Matrix of Movie Features', fontsize=14, fontweight='bold')
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '22_correlation_matrix.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['22_correlation_matrix.png']
    return report
