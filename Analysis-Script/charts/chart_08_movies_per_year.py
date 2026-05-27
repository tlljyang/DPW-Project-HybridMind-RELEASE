import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '08_movies_per_year',
    'section': 'time',
    'title': 'Movies Released per Year',
    'description': 'Trend of movie production volume over time',
    'requires': ['movies'],
    'figures': ['08_movies_per_year.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    movies_with_date = movies.dropna(subset=['release_year'])
    movies_with_date = movies_with_date[(movies_with_date['release_year'] >= 1900) & (movies_with_date['release_year'] <= 2020)]
    movies_by_year = movies_with_date.groupby('release_year').size().reset_index(name='count')
    report['movies_per_decade'] = movies_with_date.groupby('release_decade').size().to_dict()

    fig, ax = plt.subplots(figsize=(16, 7))
    ax.fill_between(movies_by_year['release_year'], movies_by_year['count'], alpha=0.3, color='steelblue')
    ax.plot(movies_by_year['release_year'], movies_by_year['count'], color='steelblue', linewidth=1.5)
    ax.set_title('Number of Movies Released per Year', fontsize=14, fontweight='bold')
    ax.set_xlabel('Year')
    ax.set_ylabel('Number of Movies')
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '08_movies_per_year.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['08_movies_per_year.png']
    return report
