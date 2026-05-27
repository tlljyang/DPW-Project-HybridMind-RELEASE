import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '27_runtime_violin_by_decade',
    'section': 'time',
    'title': 'Runtime Distribution by Decade (Violin)',
    'description': 'Violin+boxplot overlay showing runtime distribution shape per decade',
    'requires': ['movies'],
    'figures': ['27_runtime_violin_by_decade.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    movies_with_date = movies.dropna(subset=['release_year'])
    movies_with_date = movies_with_date[(movies_with_date['release_year'] >= 1900) & (movies_with_date['release_year'] <= 2020)]
    runtime_violin = movies_with_date.dropna(subset=['runtime'])
    runtime_violin = runtime_violin[(runtime_violin['runtime'] >= 30) & (runtime_violin['runtime'] <= 300)]
    runtime_violin = runtime_violin[runtime_violin['release_decade'] >= 1930]
    fig, ax = plt.subplots(figsize=(14, 7))
    decades_v = sorted(runtime_violin['release_decade'].unique())
    data_for_violin = [runtime_violin[runtime_violin['release_decade'] == d]['runtime'].values for d in decades_v]
    parts = ax.violinplot(data_for_violin, positions=range(len(decades_v)), showmeans=True, showmedians=True)
    for pc in parts['bodies']:
        pc.set_alpha(0.6)
        pc.set_facecolor(sns.color_palette('pastel')[0])
    parts['cmeans'].set_color('red')
    parts['cmedians'].set_color('blue')
    bp = ax.boxplot(data_for_violin, positions=range(len(decades_v)), widths=0.15,
                    patch_artist=True, zorder=3)
    for patch in bp['boxes']:
        patch.set_facecolor('white')
        patch.set_alpha(0.7)
    ax.set_xticks(range(len(decades_v)))
    ax.set_xticklabels([str(int(d)) for d in decades_v])
    ax.set_title('Movie Runtime by Decade: Violin + Boxplot Overlay', fontsize=14, fontweight='bold')
    ax.set_xlabel('Decade')
    ax.set_ylabel('Runtime (minutes)')
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '27_runtime_violin_by_decade.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['27_runtime_violin_by_decade.png']
    return report
