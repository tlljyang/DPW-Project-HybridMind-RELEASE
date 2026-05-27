import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '13_top_revenue_movies',
    'section': 'revenue',
    'title': 'Top Revenue Movies',
    'description': 'Highest grossing movies in the dataset',
    'requires': ['movies'],
    'figures': ['13_top_revenue_movies.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    movies_with_money = movies.dropna(subset=['budget', 'revenue'])
    movies_with_money = movies_with_money[(movies_with_money['budget'] > 0) & (movies_with_money['revenue'] > 0)]
    top_revenue = movies_with_money.nlargest(10, 'revenue')
    top_revenue_list = top_revenue[['title', 'budget', 'revenue', 'release_year']].to_dict('records')
    for item in top_revenue_list:
        item['budget'] = float(item['budget'])
        item['revenue'] = float(item['revenue'])
        item['release_year'] = float(item['release_year']) if pd.notna(item['release_year']) else None
    report['top_10_revenue'] = top_revenue_list

    fig, ax = plt.subplots(figsize=(14, 7))
    top_rev_sorted = top_revenue.sort_values('revenue', ascending=True)
    bars = ax.barh(top_rev_sorted['title'].astype(str), top_rev_sorted['revenue'] / 1e9, color=sns.color_palette('Oranges_r', 10))
    ax.set_title('Top 10 Highest Grossing Movies', fontsize=14, fontweight='bold')
    ax.set_xlabel('Revenue (Billion $)')
    for bar, rev in zip(bars, top_rev_sorted['revenue']):
        ax.text(bar.get_width() + 0.01, bar.get_y() + bar.get_height() / 2,
                f'${rev / 1e9:.2f}B', va='center', fontsize=10)
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '13_top_revenue_movies.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['13_top_revenue_movies.png']
    return report
