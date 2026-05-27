import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '03_genre_trend_by_decade',
    'section': 'genre',
    'title': 'Genre Trends by Decade',
    'description': 'How genre popularity has shifted across decades',
    'requires': ['movies'],
    'figures': ['03_genre_trend_by_decade.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    all_genres = []
    for genres in movies['genres_list']:
        for g in genres:
            if isinstance(g, dict) and 'name' in g:
                all_genres.append(g['name'])
    genre_counts = Counter(all_genres)
    genre_year = {}
    for _, row in movies.iterrows():
        if pd.notna(row.get('release_decade')):
            decade = int(row['release_decade'])
            for g in row['genres_list']:
                if isinstance(g, dict) and 'name' in g:
                    genre_year.setdefault(g['name'], Counter())[decade] += 1
    top6_genres = [g for g, _ in genre_counts.most_common(6)]
    fig, ax = plt.subplots(figsize=(16, 8))
    for genre in top6_genres:
        if genre in genre_year:
            decades = sorted(genre_year[genre].keys())
            counts = [genre_year[genre][d] for d in decades]
            ax.plot(decades, counts, marker='o', linewidth=2, label=genre)
    ax.set_title('Top 6 Genre Trends by Decade', fontsize=14, fontweight='bold')
    ax.set_xlabel('Decade')
    ax.set_ylabel('Number of Movies')
    ax.legend(loc='upper left')
    ax.xaxis.set_major_locator(ticker.MultipleLocator(10))
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '03_genre_trend_by_decade.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['03_genre_trend_by_decade.png']
    return report
