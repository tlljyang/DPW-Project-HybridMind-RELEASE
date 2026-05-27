import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '09_movies_by_month',
    'section': 'time',
    'title': 'Movie Releases by Month',
    'description': 'Seasonal patterns in movie release timing',
    'requires': ['movies'],
    'figures': ['09_movies_by_month.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    movies_with_date = movies.dropna(subset=['release_year'])
    movies_with_date = movies_with_date[(movies_with_date['release_year'] >= 1900) & (movies_with_date['release_year'] <= 2020)]
    movies_with_month = movies_with_date.dropna(subset=['release_month'])
    month_counts = movies_with_month.groupby('release_month').size().reset_index(name='count')
    month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    month_counts['month_name'] = month_counts['release_month'].apply(lambda x: month_names[int(x) - 1] if pd.notna(x) else '')

    fig, ax = plt.subplots(figsize=(12, 6))
    sns.barplot(data=month_counts, x='month_name', y='count', ax=ax, hue='month_name', legend=False, palette='coolwarm')
    ax.set_title('Movie Release Distribution by Month', fontsize=14, fontweight='bold')
    ax.set_xlabel('Month')
    ax.set_ylabel('Number of Movies')
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '09_movies_by_month.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['09_movies_by_month.png']
    return report
