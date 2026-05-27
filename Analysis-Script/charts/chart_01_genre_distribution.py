import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '01_genre_distribution',
    'section': 'genre',
    'title': 'Genre Distribution',
    'description': 'Distribution of movie genres across the dataset',
    'requires': ['movies'],
    'figures': ['01_genre_distribution.png'],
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
    genre_df = pd.DataFrame(genre_counts.most_common(), columns=['Genre', 'Count'])
    report['genre_distribution'] = genre_df.to_dict('records')
    report['total_unique_genres'] = len(genre_counts)
    report['top_10_genres'] = genre_df.head(10).to_dict('records')

    fig, axes = plt.subplots(1, 2, figsize=(18, 8))
    top_genres = genre_df.head(15)
    sns.barplot(data=top_genres, y='Genre', x='Count', ax=axes[0], hue='Genre', legend=False, palette='viridis')
    axes[0].set_title('Top 15 Movie Genres by Count', fontsize=14, fontweight='bold')
    axes[0].set_xlabel('Number of Movies')
    top5 = genre_df.head(5)
    axes[1].pie(top5['Count'], labels=top5['Genre'], autopct='%1.1f%%', startangle=140,
                colors=sns.color_palette('Set2', 5))
    axes[1].set_title('Top 5 Genres Proportion', fontsize=14, fontweight='bold')
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '01_genre_distribution.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['01_genre_distribution.png']
    return report
