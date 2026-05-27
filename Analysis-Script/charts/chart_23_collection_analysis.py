import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '23_collection_analysis',
    'section': 'collection',
    'title': 'Collection Analysis',
    'description': 'Basic statistics on franchise/collection membership',
    'requires': ['movies'],
    'figures': ['23_collection_analysis.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    collection_movies = movies[movies['belongs_to_collection_parsed'].apply(lambda x: len(x) > 0)]
    report['movies_in_collection'] = len(collection_movies)
    report['movies_standalone'] = len(movies) - len(collection_movies)
    report['collection_ratio'] = round(len(collection_movies) / len(movies) * 100, 1) if len(movies) > 0 else 0

    collection_names = []
    for coll in movies['belongs_to_collection_parsed']:
        if coll and isinstance(coll, list) and len(coll) > 0:
            if isinstance(coll[0], dict) and 'name' in coll[0]:
                collection_names.append(coll[0]['name'])
        elif isinstance(coll, dict) and 'name' in coll:
            collection_names.append(coll['name'])
    coll_counts = Counter(collection_names)
    top_collections = pd.DataFrame(coll_counts.most_common(10), columns=['Collection', 'Movie_Count'])
    report['top_10_collections'] = top_collections.to_dict('records')

    fig, axes = plt.subplots(1, 2, figsize=(18, 7))
    axes[0].pie([len(collection_movies), len(movies) - len(collection_movies)],
                labels=['In Collection', 'Standalone'], autopct='%1.1f%%',
                colors=['#ff9999', '#66b3ff'], startangle=90)
    axes[0].set_title('Collection vs Standalone Movies', fontsize=14, fontweight='bold')
    if len(top_collections) > 0:
        sns.barplot(data=top_collections, y='Collection', x='Movie_Count', ax=axes[1],
                    hue='Collection', legend=False, palette='muted')
        axes[1].set_title('Top 10 Largest Collections', fontsize=14, fontweight='bold')
        axes[1].set_xlabel('Number of Movies')
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '23_collection_analysis.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['23_collection_analysis.png']
    return report
