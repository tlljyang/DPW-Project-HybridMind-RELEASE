import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '36_genre_imbalance',
    'section': 'genre',
    'title': 'Genre Imbalance Diagnosis',
    'description': 'Category frequency imbalance that affects ML model fairness',
    'requires': ['movies'],
    'figures': ['36_genre_imbalance.png'],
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
    genre_df_sorted = genre_df.sort_values('Count', ascending=False)

    fig, axes = plt.subplots(1, 2, figsize=(16, 7))
    axes[0].barh(genre_df_sorted['Genre'].values[::-1], genre_df_sorted['Count'].values[::-1],
                 color=sns.color_palette('viridis', len(genre_df_sorted)))
    axes[0].set_title('Genre Frequency (Absolute)', fontsize=12, fontweight='bold')
    axes[0].set_xlabel('Number of Movies')
    total = genre_df_sorted['Count'].sum()
    axes[1].barh(genre_df_sorted['Genre'].values[::-1],
                 (genre_df_sorted['Count'].values[::-1] / total * 100),
                 color=sns.color_palette('magma', len(genre_df_sorted)))
    axes[1].set_title('Genre Frequency (Proportion %)', fontsize=12, fontweight='bold')
    axes[1].set_xlabel('Proportion (%)')
    axes[1].axvline(x=100 / len(genre_df_sorted), color='red', linestyle='--', alpha=0.7,
                     label=f'Uniform = {100 / len(genre_df_sorted):.1f}%')
    axes[1].legend()
    plt.suptitle('Category Imbalance Diagnosis: Genre Distribution', fontsize=14, fontweight='bold')
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '36_genre_imbalance.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)
    report['genre_imbalance_ratio'] = round(genre_df_sorted['Count'].iloc[0] / genre_df_sorted['Count'].iloc[-1], 1)

    report['figures'] = ['36_genre_imbalance.png']
    return report
