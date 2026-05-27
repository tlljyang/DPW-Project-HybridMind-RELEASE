import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '18_country_distribution',
    'section': 'language',
    'title': 'Country Distribution',
    'description': 'Distribution of production countries',
    'requires': ['movies'],
    'figures': ['18_country_distribution.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    all_countries = []
    for countries in movies['production_countries_list']:
        for c in countries:
            if isinstance(c, dict) and 'name' in c:
                all_countries.append(c['name'])
    country_counts = Counter(all_countries)
    country_df = pd.DataFrame(country_counts.most_common(15), columns=['Country', 'Count'])
    report['top_15_countries'] = country_df.to_dict('records')

    fig, ax = plt.subplots(figsize=(14, 7))
    sns.barplot(data=country_df, y='Country', x='Count', ax=ax, hue='Country', legend=False, palette='husl')
    ax.set_title('Top 15 Production Countries', fontsize=14, fontweight='bold')
    ax.set_xlabel('Number of Movies')
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '18_country_distribution.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['18_country_distribution.png']
    return report
