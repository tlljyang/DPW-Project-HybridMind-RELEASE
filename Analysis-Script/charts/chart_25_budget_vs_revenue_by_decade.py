import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '25_budget_vs_revenue_by_decade',
    'section': 'revenue',
    'title': 'Budget vs Revenue by Decade',
    'description': 'Budget-revenue scatter colored by decade, revealing era-specific ROI patterns',
    'requires': ['movies'],
    'figures': ['25_budget_vs_revenue_by_decade.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    movies_with_money = movies.dropna(subset=['budget', 'revenue'])
    movies_with_money = movies_with_money[(movies_with_money['budget'] > 0) & (movies_with_money['revenue'] > 0)]
    movies_with_decade = movies_with_money.dropna(subset=['release_decade'])
    movies_with_decade = movies_with_decade[movies_with_decade['release_decade'] >= 1980]
    fig, ax = plt.subplots(figsize=(12, 9))
    decades_in_data = sorted(movies_with_decade['release_decade'].unique())
    cmap = plt.cm.get_cmap('viridis', len(decades_in_data))
    for i, decade in enumerate(decades_in_data):
        subset = movies_with_decade[movies_with_decade['release_decade'] == decade]
        subset = subset[subset['budget'] < 3e8]
        ax.scatter(subset['budget'], subset['revenue'], alpha=0.4, s=12,
                   c=[cmap(i)], label=f'{int(decade)}s')
    max_val = 3e8
    ax.plot([0, max_val], [0, max_val], 'r--', alpha=0.5, label='Break-even')
    ax.set_title('Budget vs Revenue (colored by Decade)', fontsize=14, fontweight='bold')
    ax.set_xlabel('Budget ($)')
    ax.set_ylabel('Revenue ($)')
    ax.legend(loc='upper left', fontsize=8)
    ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f'${x / 1e6:.0f}M'))
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f'${x / 1e6:.0f}M'))
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '25_budget_vs_revenue_by_decade.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['25_budget_vs_revenue_by_decade.png']
    return report
