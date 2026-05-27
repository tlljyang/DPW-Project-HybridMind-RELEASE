import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '15_top_actors_directors',
    'section': 'credits',
    'title': 'Top Actors & Directors',
    'description': 'Most frequently appearing actors and directors',
    'requires': ['movies', 'credits'],
    'figures': ['15_top_actors_directors.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    credits_df = data.get('credits')
    report = {}
    if credits_df is None:
        report['error'] = 'No credits data available'
        report['figures'] = []
        return report

    all_actors = []
    all_directors = []
    actor_gender = []
    credits_df['cast_list'] = credits_df['cast'].apply(safe_parse_json)
    credits_df['crew_list'] = credits_df['crew'].apply(safe_parse_json)

    for _, row in credits_df.iterrows():
        for c in row['cast_list'][:5]:
            if isinstance(c, dict) and 'name' in c:
                all_actors.append(c['name'])
                if 'gender' in c and c['gender'] in (1, 2):
                    actor_gender.append(c['gender'])
        for c in row['crew_list']:
            if isinstance(c, dict) and c.get('job') == 'Director' and 'name' in c:
                all_directors.append(c['name'])

    actor_counts = Counter(all_actors)
    director_counts = Counter(all_directors)
    top_actors = pd.DataFrame(actor_counts.most_common(15), columns=['Actor', 'Movie_Count'])
    top_directors = pd.DataFrame(director_counts.most_common(15), columns=['Director', 'Movie_Count'])
    report['top_15_actors'] = top_actors.to_dict('records')
    report['top_15_directors'] = top_directors.to_dict('records')

    fig, axes = plt.subplots(1, 2, figsize=(20, 8))
    sns.barplot(data=top_actors, y='Actor', x='Movie_Count', ax=axes[0], hue='Actor', legend=False, palette='mako')
    axes[0].set_title('Top 15 Most Frequent Actors', fontsize=14, fontweight='bold')
    axes[0].set_xlabel('Number of Movies (Top 5 billed)')
    sns.barplot(data=top_directors, y='Director', x='Movie_Count', ax=axes[1], hue='Director', legend=False, palette='flare')
    axes[1].set_title('Top 15 Most Frequent Directors', fontsize=14, fontweight='bold')
    axes[1].set_xlabel('Number of Movies Directed')
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '15_top_actors_directors.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['15_top_actors_directors.png']
    return report
