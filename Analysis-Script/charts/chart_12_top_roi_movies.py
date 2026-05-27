import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '12_top_roi_movies',
    'section': 'revenue',
    'title': 'Top ROI Movies',
    'description': 'Movies with the highest return on investment',
    'requires': ['movies'],
    'figures': ['12_top_roi_movies.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    movies_with_money = movies.dropna(subset=['budget', 'revenue'])
    movies_with_money = movies_with_money[(movies_with_money['budget'] > 0) & (movies_with_money['revenue'] > 0)]
    movies_with_money['roi'] = (movies_with_money['revenue'] - movies_with_money['budget']) / movies_with_money['budget']
    top_roi = movies_with_money[movies_with_money['budget'] > 1e5].nlargest(10, 'roi')
    top_roi_list = top_roi[['title', 'budget', 'revenue', 'roi', 'release_year']].to_dict('records')
    for item in top_roi_list:
        item['budget'] = float(item['budget'])
        item['revenue'] = float(item['revenue'])
        item['roi'] = round(float(item['roi']), 2)
        item['release_year'] = float(item['release_year']) if pd.notna(item['release_year']) else None
    report['top_10_roi'] = top_roi_list
    report['movies_with_budget_revenue'] = int(len(movies_with_money))
    report['avg_budget'] = float(movies_with_money['budget'].mean())
    report['avg_revenue'] = float(movies_with_money['revenue'].mean())
    report['avg_roi'] = float(movies_with_money['roi'].mean())

    fig, ax = plt.subplots(figsize=(14, 7))
    top_roi_sorted = top_roi.sort_values('roi', ascending=True)
    bars = ax.barh(top_roi_sorted['title'].astype(str), top_roi_sorted['roi'], color=sns.color_palette('Greens_r', 10))
    ax.set_title('Top 10 Movies by ROI (Budget > $100K)', fontsize=14, fontweight='bold')
    ax.set_xlabel('ROI (Return on Investment)')
    for bar, roi in zip(bars, top_roi_sorted['roi']):
        ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2,
                f'{roi:.1f}x', va='center', fontsize=10)
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '12_top_roi_movies.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['12_top_roi_movies.png']
    return report
