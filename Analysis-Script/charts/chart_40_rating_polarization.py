import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '40_rating_polarization',
    'section': 'rating',
    'title': 'Rating Polarization',
    'description': 'Which movies and genres divide audiences most? Std dev vs mean analysis',
    'requires': ['movies', 'ratings'],
    'figures': ['40_rating_polarization.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    ratings = data.get('ratings')
    report = {}
    if ratings is None or len(ratings) == 0:
        report['figures'] = []
        return report

    movie_stats = ratings.groupby('movieId').agg(
        rating_mean=('rating', 'mean'),
        rating_std=('rating', 'std'),
        rating_count=('rating', 'count'),
        rating_median=('rating', 'median')
    ).reset_index()

    movie_stats = movie_stats[movie_stats['rating_count'] >= 30]
    movie_stats = movie_stats[movie_stats['rating_std'].notna()]

    if len(movie_stats) < 10:
        report['figures'] = []
        return report

    links_df = data.get('links')
    if links_df is not None and len(links_df) > 0:
        links = links_df.copy()
        if 'tmdbId' in links.columns:
            movie_stats = movie_stats.merge(links[['movieId', 'tmdbId']], on='movieId', how='left')
            movie_stats['tmdbId'] = movie_stats['tmdbId'].astype('Int64')
            movies_id = movies.copy()
            movies_id['id'] = pd.to_numeric(movies_id['id'], errors='coerce')
            movie_stats = movie_stats.merge(
                movies_id[['id', 'title', 'vote_average', 'revenue', 'genres_list']],
                left_on='tmdbId', right_on='id', how='left'
            )
        else:
            movie_stats['title'] = movie_stats['movieId'].apply(lambda x: f'Movie #{x}')
            movie_stats['genres_list'] = [[] for _ in range(len(movie_stats))]
    else:
        movie_stats['title'] = movie_stats['movieId'].apply(lambda x: f'Movie #{x}')
        movie_stats['genres_list'] = [[] for _ in range(len(movie_stats))]

    movie_stats['primary_genre'] = movie_stats['genres_list'].apply(
        lambda x: x[0]['name'] if isinstance(x, list) and len(x) > 0 and isinstance(x[0], dict) and 'name' in x[0] else 'Unknown'
    )

    fig, axes = plt.subplots(1, 2, figsize=(22, 10))

    ax = axes[0]
    genre_list = movie_stats['primary_genre'].value_counts()
    top_genres = genre_list.head(10).index.tolist()
    plot_df = movie_stats[movie_stats['primary_genre'].isin(top_genres)]

    palette = sns.color_palette('husl', len(top_genres))
    genre_colors = dict(zip(top_genres, palette))

    for genre in top_genres:
        gdf = plot_df[plot_df['primary_genre'] == genre]
        ax.scatter(gdf['rating_mean'], gdf['rating_std'], alpha=0.4, s=30,
                   color=genre_colors[genre], label=genre, edgecolors='none')

    ax.axhline(y=movie_stats['rating_std'].median(), color='gray', linestyle='--', alpha=0.5, linewidth=1)
    ax.axvline(x=movie_stats['rating_mean'].median(), color='gray', linestyle='--', alpha=0.5, linewidth=1)

    ax.text(0.95, 0.95, 'Consensus\nMasterpiece', transform=ax.transAxes,
            ha='right', va='top', fontsize=10, color='green', fontstyle='italic', alpha=0.7)
    ax.text(0.05, 0.95, 'Cult Classic\n(Polarizing)', transform=ax.transAxes,
            ha='left', va='top', fontsize=10, color='orange', fontstyle='italic', alpha=0.7)
    ax.text(0.95, 0.05, 'Consensus\nFlop', transform=ax.transAxes,
            ha='right', va='bottom', fontsize=10, color='red', fontstyle='italic', alpha=0.7)
    ax.text(0.05, 0.05, 'Polarizing\nFlop', transform=ax.transAxes,
            ha='left', va='bottom', fontsize=10, color='darkred', fontstyle='italic', alpha=0.7)

    ax.set_xlabel('Average User Rating', fontsize=12)
    ax.set_ylabel('Rating Std Dev (Polarization)', fontsize=12)
    ax.set_title('Rating Polarization: Mean vs Std Dev', fontsize=14, fontweight='bold')
    ax.legend(fontsize=8, loc='center left', bbox_to_anchor=(0, 0.5))

    ax2 = axes[1]
    genre_polar = plot_df.groupby('primary_genre').agg(
        avg_std=('rating_std', 'mean'),
        avg_mean=('rating_mean', 'mean'),
        count=('rating_std', 'count')
    ).reset_index()
    genre_polar = genre_polar.sort_values('avg_std', ascending=True)

    colors = [genre_colors.get(g, 'gray') for g in genre_polar['primary_genre']]
    bars = ax2.barh(genre_polar['primary_genre'], genre_polar['avg_std'], color=colors, edgecolor='black', linewidth=0.5)
    for bar, (_, row) in zip(bars, genre_polar.iterrows()):
        ax2.text(bar.get_width() + 0.02, bar.get_y() + bar.get_height() / 2,
                 f'{row["avg_std"]:.2f} (n={row["count"]})', va='center', fontsize=9)
    ax2.set_xlabel('Average Rating Std Dev (Higher = More Polarizing)', fontsize=12)
    ax2.set_title('Most Polarizing Genres', fontsize=14, fontweight='bold')

    plt.suptitle('Rating Polarization Analysis: What Divides Audiences?', fontsize=16, fontweight='bold', y=1.01)
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '40_rating_polarization.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    most_polar = movie_stats.nlargest(10, 'rating_std')[['title', 'rating_mean', 'rating_std', 'rating_count', 'primary_genre']].round(2)
    least_polar = movie_stats.nsmallest(10, 'rating_std')[['title', 'rating_mean', 'rating_std', 'rating_count', 'primary_genre']].round(2)
    report['most_polarizing_movies'] = most_polar.to_dict('records')
    report['least_polarizing_movies'] = least_polar.to_dict('records')
    report['genre_polarization'] = genre_polar.round(3).to_dict('records')

    report['figures'] = ['40_rating_polarization.png']
    return report
