import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '06_top_rated_movies',
    'section': 'rating',
    'title': 'Top Rated Movies',
    'description': 'Highest rated movies with significant vote counts',
    'requires': ['movies'],
    'figures': ['06_top_rated_movies.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    top_rated = movies.dropna(subset=['vote_average', 'vote_count'])
    top_rated = top_rated[top_rated['vote_count'] >= 1000].nlargest(10, 'vote_average')
    top_rated_list = top_rated[['title', 'vote_average', 'vote_count', 'release_year']].to_dict('records')
    report['top_10_rated_movies'] = top_rated_list

    fig, ax = plt.subplots(figsize=(14, 7))
    top_rated_sorted = top_rated.sort_values('vote_average', ascending=True)
    bars = ax.barh(top_rated_sorted['title'].astype(str), top_rated_sorted['vote_average'], color=sns.color_palette('YlOrRd_r', 10))
    ax.set_title('Top 10 Highest Rated Movies (vote_count >= 1000)', fontsize=14, fontweight='bold')
    ax.set_xlabel('Vote Average')
    for bar, va in zip(bars, top_rated_sorted['vote_average']):
        ax.text(bar.get_width() + 0.02, bar.get_y() + bar.get_height() / 2,
                f'{va:.1f}', va='center', fontsize=10)
    ax.set_xlim(7, 9)
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '06_top_rated_movies.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['06_top_rated_movies.png']
    return report
