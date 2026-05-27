import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '02_genre_avg_rating',
    'section': 'genre',
    'title': 'Average Rating by Genre',
    'description': 'Average vote rating for each genre category',
    'requires': ['movies'],
    'figures': ['02_genre_avg_rating.png'],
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
    genre_score = {}
    for _, row in movies.iterrows():
        va = row.get('vote_average', np.nan)
        if pd.notna(va):
            for g in row['genres_list']:
                if isinstance(g, dict) and 'name' in g:
                    genre_score.setdefault(g['name'], []).append(va)
    genre_avg_score = {k: np.mean(v) for k, v in genre_score.items()}
    genre_score_df = pd.DataFrame(list(genre_avg_score.items()), columns=['Genre', 'Avg_Rating'])
    genre_score_df = genre_score_df.sort_values('Avg_Rating', ascending=False)
    report['genre_avg_rating'] = genre_score_df.to_dict('records')

    fig, ax = plt.subplots(figsize=(14, 7))
    sns.barplot(data=genre_score_df, y='Genre', x='Avg_Rating', ax=ax, hue='Genre', legend=False, palette='coolwarm')
    ax.set_title('Average Rating by Genre', fontsize=14, fontweight='bold')
    ax.set_xlabel('Average Vote (0-10)')
    ax.set_xlim(4, 8)
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '02_genre_avg_rating.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['02_genre_avg_rating.png']
    return report
