import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '33_runtime_vs_rating',
    'section': 'rating',
    'title': 'Runtime vs Rating',
    'description': 'Is there an optimal runtime range for higher ratings?',
    'requires': ['movies'],
    'figures': ['33_runtime_vs_rating.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    runtime_rating = movies.dropna(subset=['runtime', 'vote_average']).copy()
    runtime_rating = runtime_rating[(runtime_rating['runtime'] >= 30) & (runtime_rating['runtime'] <= 300)]
    runtime_rating['runtime_bin'] = pd.cut(runtime_rating['runtime'],
                                            bins=[30, 60, 80, 100, 120, 140, 180, 300],
                                            labels=['30-60', '60-80', '80-100', '100-120',
                                                    '120-140', '140-180', '180-300'])
    fig, axes = plt.subplots(1, 2, figsize=(16, 7))
    sample_rr = runtime_rating.sample(n=min(5000, len(runtime_rating)), random_state=42)
    axes[0].scatter(sample_rr['runtime'], sample_rr['vote_average'], alpha=0.15, s=8, c='teal')
    bin_means = runtime_rating.groupby('runtime_bin', observed=True)['vote_average'].mean()
    axes[0].plot(range(len(bin_means)), bin_means.values, 'r-o', linewidth=2, markersize=8, label='Bin Mean')
    axes[0].set_xticks(range(len(bin_means)))
    axes[0].set_xticklabels(bin_means.index, rotation=30)
    axes[0].set_title('Runtime vs Rating: Is There an Optimal Length?', fontsize=12, fontweight='bold')
    axes[0].set_xlabel('Runtime (min)')
    axes[0].set_ylabel('Vote Average')
    axes[0].legend()
    sns.boxplot(data=runtime_rating, x='runtime_bin', y='vote_average', ax=axes[1],
                hue='runtime_bin', legend=False, palette='coolwarm')
    axes[1].set_title('Rating Distribution by Runtime Bin', fontsize=12, fontweight='bold')
    axes[1].set_xlabel('Runtime (min)')
    axes[1].set_ylabel('Vote Average')
    plt.suptitle('Runtime vs Rating Relationship', fontsize=14, fontweight='bold')
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '33_runtime_vs_rating.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)
    report['runtime_rating_bins'] = bin_means.round(2).to_dict()

    report['figures'] = ['33_runtime_vs_rating.png']
    return report
