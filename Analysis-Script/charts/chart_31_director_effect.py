import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '31_director_effect',
    'section': 'credits',
    'title': 'Director Effect',
    'description': 'Rating and revenue variation across prolific directors',
    'requires': ['movies', 'credits'],
    'figures': ['31_director_effect.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    credits_df = data.get('credits')
    report = {}
    if credits_df is None:
        report['figures'] = []
        return report

    movies_merged = movies[['id', 'vote_average', 'revenue', 'budget']].copy()
    movies_merged['id'] = pd.to_numeric(movies_merged['id'], errors='coerce')
    credits_df['id'] = pd.to_numeric(credits_df['id'], errors='coerce')
    director_movies = []
    for _, row in credits_df.iterrows():
        crew_list = safe_parse_json(row.get('crew', '[]'))
        for c in crew_list:
            if isinstance(c, dict) and c.get('job') == 'Director' and 'name' in c:
                director_movies.append({'director': c['name'], 'movie_id': row['id']})
    dir_df = pd.DataFrame(director_movies)
    if len(dir_df) > 0:
        dir_merged = dir_df.merge(movies_merged, left_on='movie_id', right_on='id', how='left')
        dir_stats = dir_merged.groupby('director').agg(
            movie_count=('movie_id', 'count'),
            avg_rating=('vote_average', 'mean'),
            avg_revenue=('revenue', 'mean'),
            avg_budget=('budget', 'mean')
        ).reset_index()
        prolific = dir_stats[dir_stats['movie_count'] >= 5].nlargest(15, 'movie_count')
        if len(prolific) > 0:
            fig, axes = plt.subplots(1, 2, figsize=(18, 8))
            prolific_sorted = prolific.sort_values('avg_rating', ascending=True)
            colors = sns.color_palette('RdYlGn_r', len(prolific_sorted))
            axes[0].barh(prolific_sorted['director'], prolific_sorted['avg_rating'], color=colors)
            axes[0].set_title('Avg Rating by Director (5+ movies)', fontweight='bold')
            axes[0].set_xlabel('Average Vote')
            axes[0].set_xlim(4, 9)
            prolific_sorted_rev = prolific.sort_values('avg_revenue', ascending=True)
            axes[1].barh(prolific_sorted_rev['director'],
                         prolific_sorted_rev['avg_revenue'] / 1e6,
                         color=sns.color_palette('YlOrRd_r', len(prolific_sorted_rev)))
            axes[1].set_title('Avg Revenue by Director (5+ movies)', fontweight='bold')
            axes[1].set_xlabel('Average Revenue ($M)')
            plt.suptitle('Director Effect: Same Director, Different Outcomes?', fontsize=14, fontweight='bold')
            plt.tight_layout()
            fig.savefig(os.path.join(output_dir, '31_director_effect.png'), dpi=150, bbox_inches='tight')
            plt.close(fig)
            report['director_effect'] = prolific[['director', 'movie_count', 'avg_rating', 'avg_revenue']].round(2).to_dict('records')
            report['figures'] = ['31_director_effect.png']
        else:
            report['figures'] = []
    else:
        report['figures'] = []
    return report
