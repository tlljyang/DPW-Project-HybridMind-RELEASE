import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '19_en_vs_non_en_rating',
    'section': 'language',
    'title': 'English vs Non-English Rating',
    'description': 'Comparison of ratings between English and non-English films',
    'requires': ['movies'],
    'figures': ['19_en_vs_non_en_rating.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    en_movies = movies[movies['original_language'] == 'en']['vote_average'].dropna()
    non_en_movies = movies[movies['original_language'] != 'en']['vote_average'].dropna()
    report['english_vs_non_english_rating'] = {
        'english_avg': round(float(en_movies.mean()), 2) if len(en_movies) > 0 else None,
        'non_english_avg': round(float(non_en_movies.mean()), 2) if len(non_en_movies) > 0 else None,
        'english_count': len(en_movies),
        'non_english_count': len(non_en_movies),
    }

    fig, ax = plt.subplots(figsize=(10, 6))
    data_to_plot = [en_movies[en_movies > 0], non_en_movies[non_en_movies > 0]]
    bp = ax.boxplot(data_to_plot, labels=['English', 'Non-English'], patch_artist=True)
    bp['boxes'][0].set_facecolor('#66b3ff')
    bp['boxes'][1].set_facecolor('#ff9999')
    ax.set_title('Rating Comparison: English vs Non-English Movies', fontsize=14, fontweight='bold')
    ax.set_ylabel('Vote Average')
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '19_en_vs_non_en_rating.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['19_en_vs_non_en_rating.png']
    return report
