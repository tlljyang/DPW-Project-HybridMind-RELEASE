import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '26_genre_stacked_area',
    'section': 'genre',
    'title': 'Genre Proportion by Decade (Stacked Area)',
    'description': 'Stacked area chart showing genre share evolution over time',
    'requires': ['movies'],
    'figures': ['26_genre_stacked_area.png'],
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
    top6_genre_year = {}
    for genre in top6_genres:
        if genre in genre_year:
            all_decades = sorted(genre_year[genre].keys())
            top6_genre_year[genre] = {d: genre_year[genre][d] for d in all_decades}
    stacked_df = pd.DataFrame(top6_genre_year).T.fillna(0)
    stacked_pct = stacked_df.div(stacked_df.sum(axis=0), axis=1) * 100
    fig, ax = plt.subplots(figsize=(16, 8))
    decades_order = sorted(stacked_pct.columns)
    ax.stackplot(decades_order, [stacked_pct.loc[g, decades_order].values for g in top6_genres],
                 labels=top6_genres, alpha=0.8, colors=sns.color_palette('Set2', 6))
    ax.set_title('Top 6 Genre Proportion by Decade (Stacked Area)', fontsize=14, fontweight='bold')
    ax.set_xlabel('Decade')
    ax.set_ylabel('Proportion (%)')
    ax.legend(loc='upper left', bbox_to_anchor=(1.01, 1))
    ax.xaxis.set_major_locator(ticker.MultipleLocator(10))
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '26_genre_stacked_area.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['26_genre_stacked_area.png']
    return report
