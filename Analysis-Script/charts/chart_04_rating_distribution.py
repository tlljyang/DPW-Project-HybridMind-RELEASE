import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '04_rating_distribution',
    'section': 'rating',
    'title': 'Rating Distribution',
    'description': 'Distribution of movie ratings across the dataset',
    'requires': ['movies', 'ratings'],
    'figures': ['04_rating_distribution.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    ratings = data.get('ratings')
    report = {}
    report['total_movies'] = len(movies)
    report['total_ratings'] = len(ratings) if ratings is not None else 0
    report['vote_average_stats'] = {
        'mean': round(float(movies['vote_average'].mean()), 2),
        'median': round(float(movies['vote_average'].median()), 2),
        'std': round(float(movies['vote_average'].std()), 2),
        'min': round(float(movies['vote_average'].min()), 2),
        'max': round(float(movies['vote_average'].max()), 2),
    }

    fig, axes = plt.subplots(1, 2, figsize=(16, 7))
    sns.histplot(movies['vote_average'].dropna(), bins=30, kde=True, ax=axes[0], color='steelblue')
    axes[0].set_title('Distribution of Vote Average', fontsize=14, fontweight='bold')
    axes[0].set_xlabel('Vote Average')
    axes[0].set_ylabel('Count')
    if ratings is not None and len(ratings) > 0:
        sns.histplot(ratings['rating'].dropna(), bins=20, kde=True, ax=axes[1], color='coral')
        axes[1].set_title('Distribution of User Ratings', fontsize=14, fontweight='bold')
        axes[1].set_xlabel('Rating')
        axes[1].set_ylabel('Count')
        report['user_rating_stats'] = {
            'mean': round(float(ratings['rating'].mean()), 2),
            'median': round(float(ratings['rating'].median()), 2),
            'std': round(float(ratings['rating'].std()), 2),
        }
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '04_rating_distribution.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['04_rating_distribution.png']
    return report
