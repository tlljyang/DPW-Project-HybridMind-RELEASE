import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '29_genre_budget_revenue',
    'section': 'revenue',
    'title': 'Genre x Budget x Revenue Interaction',
    'description': 'How budget and revenue interact differently across genres',
    'requires': ['movies'],
    'figures': ['29_genre_budget_revenue.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    movies_with_money = movies.dropna(subset=['budget', 'revenue'])
    movies_with_money = movies_with_money[(movies_with_money['budget'] > 0) & (movies_with_money['revenue'] > 0)]
    movies_with_money['roi'] = (movies_with_money['revenue'] - movies_with_money['budget']) / movies_with_money['budget']

    all_genres = []
    for genres in movies['genres_list']:
        for g in genres:
            if isinstance(g, dict) and 'name' in g:
                all_genres.append(g['name'])
    genre_counts = Counter(all_genres)
    top_genres_for_interaction = [g for g, _ in genre_counts.most_common(8)]
    genre_budget_rev = {}
    for _, row in movies_with_money.iterrows():
        for g in row['genres_list']:
            if isinstance(g, dict) and 'name' in g and g['name'] in top_genres_for_interaction:
                genre_budget_rev.setdefault(g['name'], {'budget': [], 'revenue': [], 'roi': []})
                genre_budget_rev[g['name']]['budget'].append(row['budget'])
                genre_budget_rev[g['name']]['revenue'].append(row['revenue'])
                genre_budget_rev[g['name']]['roi'].append(row['roi'])
    genre_stats = []
    for g in top_genres_for_interaction:
        if g in genre_budget_rev:
            genre_stats.append({
                'Genre': g,
                'Avg Budget': np.mean(genre_budget_rev[g]['budget']),
                'Avg Revenue': np.mean(genre_budget_rev[g]['revenue']),
                'Avg ROI': np.mean(genre_budget_rev[g]['roi']),
            })
    genre_stats_df = pd.DataFrame(genre_stats)
    fig, axes = plt.subplots(1, 3, figsize=(20, 7))
    sns.barplot(data=genre_stats_df, y='Genre', x='Avg Budget', ax=axes[0], hue='Genre', legend=False, palette='Blues_d')
    axes[0].set_title('Avg Budget by Genre', fontweight='bold')
    axes[0].xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f'${x / 1e6:.0f}M'))
    sns.barplot(data=genre_stats_df, y='Genre', x='Avg Revenue', ax=axes[1], hue='Genre', legend=False, palette='Greens_d')
    axes[1].set_title('Avg Revenue by Genre', fontweight='bold')
    axes[1].xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f'${x / 1e6:.0f}M'))
    sns.barplot(data=genre_stats_df, y='Genre', x='Avg ROI', ax=axes[2], hue='Genre', legend=False, palette='Oranges_d')
    axes[2].set_title('Avg ROI by Genre', fontweight='bold')
    plt.suptitle('Genre x Budget x Revenue Interaction', fontsize=14, fontweight='bold')
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '29_genre_budget_revenue.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)
    report['genre_budget_revenue_stats'] = genre_stats

    report['figures'] = ['29_genre_budget_revenue.png']
    return report
