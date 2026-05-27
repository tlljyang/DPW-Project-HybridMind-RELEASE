import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '05_vote_count_vs_average',
    'section': 'rating',
    'title': 'Vote Count vs Average Rating',
    'description': 'Relationship between number of votes and average rating',
    'requires': ['movies'],
    'figures': ['05_vote_count_vs_average.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    fig, ax = plt.subplots(figsize=(10, 7))
    sample = movies.dropna(subset=['vote_average', 'vote_count'])
    sample = sample[sample['vote_count'] > 50]
    ax.scatter(sample['vote_count'], sample['vote_average'], alpha=0.3, s=10, c='teal')
    ax.set_title('Vote Count vs Vote Average (vote_count > 50)', fontsize=14, fontweight='bold')
    ax.set_xlabel('Vote Count')
    ax.set_ylabel('Vote Average')
    ax.set_xscale('log')
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '05_vote_count_vs_average.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['05_vote_count_vs_average.png']
    return report
