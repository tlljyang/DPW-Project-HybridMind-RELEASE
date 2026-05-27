import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '28_rating_vs_revenue',
    'section': 'revenue',
    'title': 'Rating vs Revenue',
    'description': 'Does high rating equal high revenue? The commercial vs artistic divide',
    'requires': ['movies'],
    'figures': ['28_rating_vs_revenue.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    movies_with_money = movies.dropna(subset=['budget', 'revenue'])
    movies_with_money = movies_with_money[(movies_with_money['budget'] > 0) & (movies_with_money['revenue'] > 0)]
    fig, ax = plt.subplots(figsize=(10, 8))
    rating_rev = movies_with_money.dropna(subset=['vote_average'])
    rating_rev = rating_rev[rating_rev['revenue'] < 1.5e9]
    ax.scatter(rating_rev['vote_average'], rating_rev['revenue'], alpha=0.25, s=10, c='darkorange')
    ax.set_title('Rating vs Revenue: Does High Rating Mean High Revenue?', fontsize=14, fontweight='bold')
    ax.set_xlabel('Vote Average')
    ax.set_ylabel('Revenue ($)')
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f'${x / 1e6:.0f}M'))
    low_rated_high_rev = rating_rev[(rating_rev['vote_average'] < 6) & (rating_rev['revenue'] > 5e8)]
    high_rated_low_rev = rating_rev[(rating_rev['vote_average'] > 7.5) & (rating_rev['revenue'] < 1e7)]
    if len(low_rated_high_rev) > 0:
        ax.annotate('Low-rated\nhigh-revenue', xy=(low_rated_high_rev['vote_average'].mean(),
                     low_rated_high_rev['revenue'].mean()), fontsize=9, color='red',
                     ha='center', fontweight='bold')
    if len(high_rated_low_rev) > 0:
        ax.annotate('High-rated\nlow-revenue', xy=(high_rated_low_rev['vote_average'].mean(),
                     high_rated_low_rev['revenue'].mean()), fontsize=9, color='blue',
                     ha='center', fontweight='bold')
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '28_rating_vs_revenue.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)
    rating_revenue_corr = rating_rev[['vote_average', 'revenue']].corr().iloc[0, 1]
    report['rating_revenue_correlation'] = round(float(rating_revenue_corr), 3)

    report['figures'] = ['28_rating_vs_revenue.png']
    return report
