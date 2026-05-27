import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '32_rating_inflation_by_decade',
    'section': 'rating',
    'title': 'Rating Inflation by Decade',
    'description': 'Whether newer movies receive systematically higher or lower ratings',
    'requires': ['movies'],
    'figures': ['32_rating_inflation_by_decade.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    rating_by_decade = movies.dropna(subset=['vote_average', 'release_decade']).copy()
    rating_by_decade = rating_by_decade[rating_by_decade['release_decade'] >= 1970]
    fig, ax = plt.subplots(figsize=(14, 7))
    decades_r = sorted(rating_by_decade['release_decade'].unique())
    data_by_decade = [rating_by_decade[rating_by_decade['release_decade'] == d]['vote_average'].values for d in decades_r]
    vp = ax.violinplot(data_by_decade, positions=range(len(decades_r)), showmeans=True, showmedians=True)
    for pc in vp['bodies']:
        pc.set_alpha(0.6)
        pc.set_facecolor(sns.color_palette('coolwarm', len(decades_r))[0])
    vp['cmeans'].set_color('red')
    vp['cmedians'].set_color('blue')
    ax.set_xticks(range(len(decades_r)))
    ax.set_xticklabels([str(int(d)) for d in decades_r])
    ax.set_title('Rating Distribution by Decade: Rating Inflation/Deflation?', fontsize=14, fontweight='bold')
    ax.set_xlabel('Decade')
    ax.set_ylabel('Vote Average')
    decade_means = {int(d): round(float(rating_by_decade[rating_by_decade['release_decade'] == d]['vote_average'].mean()), 2)
                    for d in decades_r}
    ax.annotate(f'Mean trend: {decade_means[decades_r[0]]} → {decade_means[decades_r[-1]]}',
                xy=(0.02, 0.95), xycoords='axes fraction', fontsize=10, fontweight='bold',
                color='darkred')
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '32_rating_inflation_by_decade.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)
    report['rating_by_decade_means'] = decade_means

    report['figures'] = ['32_rating_inflation_by_decade.png']
    return report
