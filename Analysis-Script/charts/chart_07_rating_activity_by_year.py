import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '07_rating_activity_by_year',
    'section': 'rating',
    'title': 'Rating Activity by Year',
    'description': 'Number of ratings given per year from user data',
    'requires': ['movies', 'ratings'],
    'figures': ['07_rating_activity_by_year.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    ratings = data.get('ratings')
    report = {}
    if ratings is not None and len(ratings) > 0 and 'timestamp' in ratings.columns:
        ratings_copy = ratings.copy()
        ratings_copy['datetime'] = pd.to_datetime(ratings_copy['timestamp'], unit='s', errors='coerce')
        ratings_copy['year'] = ratings_copy['datetime'].dt.year
        rating_by_year = ratings_copy.groupby('year').size().reset_index(name='count')
        fig, ax = plt.subplots(figsize=(14, 6))
        sns.barplot(data=rating_by_year, x='year', y='count', ax=ax, hue='year', legend=False, palette='Blues_d')
        ax.set_title('User Rating Activity by Year', fontsize=14, fontweight='bold')
        ax.set_xlabel('Year')
        ax.set_ylabel('Number of Ratings')
        plt.xticks(rotation=45)
        plt.tight_layout()
        fig.savefig(os.path.join(output_dir, '07_rating_activity_by_year.png'), dpi=150, bbox_inches='tight')
        plt.close(fig)
        report['figures'] = ['07_rating_activity_by_year.png']
    else:
        report['figures'] = []

    return report
