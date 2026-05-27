import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '39_collaboration_network_revenue',
    'section': 'credits',
    'title': 'Collaboration Network (Revenue)',
    'description': 'Director-actor collaboration network colored by average revenue',
    'requires': ['movies', 'credits'],
    'figures': ['39_collaboration_network_revenue.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    credits_df = data.get('credits')
    report = {}
    if credits_df is None:
        report['figures'] = []
        return report

    movies_merged = movies[['id', 'vote_average', 'revenue']].copy()
    movies_merged['id'] = pd.to_numeric(movies_merged['id'], errors='coerce')
    credits_df = credits_df.copy()
    credits_df['id'] = pd.to_numeric(credits_df['id'], errors='coerce')

    director_actors = []
    for _, row in credits_df.iterrows():
        crew_list = safe_parse_json(row.get('crew', '[]'))
        cast_list = safe_parse_json(row.get('cast', '[]'))
        directors = [c['name'] for c in crew_list if isinstance(c, dict) and c.get('job') == 'Director' and 'name' in c]
        actors = [c['name'] for c in cast_list if isinstance(c, dict) and 'name' in c]
        for d in directors:
            for a in actors[:10]:
                director_actors.append({
                    'director': d, 'actor': a, 'movie_id': row['id']
                })

    da_df = pd.DataFrame(director_actors)
    if len(da_df) == 0:
        report['figures'] = []
        return report

    da_merged = da_df.merge(movies_merged, left_on='movie_id', right_on='id', how='left')
    da_merged = da_merged[da_merged['revenue'].notna() & (da_merged['revenue'] > 0)]
    if len(da_merged) == 0:
        report['figures'] = []
        return report

    collab = da_merged.groupby(['director', 'actor']).agg(
        collab_count=('movie_id', 'count'),
        avg_rating=('vote_average', 'mean'),
        avg_revenue=('revenue', 'mean')
    ).reset_index()

    top_collabs = collab.nlargest(60, 'collab_count')
    if len(top_collabs) < 5:
        report['figures'] = []
        return report

    try:
        import networkx as nx
    except ImportError:
        report['figures'] = []
        return report

    G = nx.Graph()
    for _, row in top_collabs.iterrows():
        d = row['director']
        a = row['actor']
        G.add_node(d, node_type='director')
        G.add_node(a, node_type='actor')
        G.add_edge(d, a, weight=row['collab_count'], avg_rating=row['avg_rating'], avg_revenue=row['avg_revenue'])

    all_people = list(G.nodes())
    person_stats = collab.groupby(collab.columns[0]).agg(
        total_collabs=('collab_count', 'sum'),
        avg_revenue=('avg_revenue', 'mean')
    ).reset_index()
    person_stats2 = collab.groupby(collab.columns[1]).agg(
        total_collabs=('collab_count', 'sum'),
        avg_revenue=('avg_revenue', 'mean')
    ).reset_index()
    person_stats2.columns = person_stats.columns
    person_stats = pd.concat([person_stats, person_stats2]).groupby(person_stats.columns[0]).agg(
        total_collabs=('total_collabs', 'sum'),
        avg_revenue=('avg_revenue', 'mean')
    ).reset_index()

    revenue_map = dict(zip(person_stats.iloc[:, 0], person_stats['avg_revenue']))
    collab_map = dict(zip(person_stats.iloc[:, 0], person_stats['total_collabs']))

    node_sizes = [max(100, min(1500, collab_map.get(n, 1) * 80)) for n in all_people]
    node_revenues = [revenue_map.get(n, 0) for n in all_people]

    edge_widths = [G[u][v]['weight'] * 0.8 for u, v in G.edges()]
    edge_revenues = [G[u][v]['avg_revenue'] for u, v in G.edges()]

    pos = nx.spring_layout(G, k=2.5, iterations=80, seed=42)

    fig, ax = plt.subplots(figsize=(20, 16))
    nx.draw_networkx_nodes(G, pos, node_size=node_sizes,
                           node_color=node_revenues, cmap='YlOrRd',
                           alpha=0.85, ax=ax)
    nx.draw_networkx_edges(G, pos, width=edge_widths, alpha=0.4,
                           edge_color=edge_revenues, edge_cmap=plt.cm.YlOrRd,
                           ax=ax)

    label_map = {}
    for n in all_people:
        if G.nodes[n].get('node_type') == 'director':
            label_map[n] = n
        elif collab_map.get(n, 0) >= 5:
            label_map[n] = n
    nx.draw_networkx_labels(G, pos, labels=label_map, font_size=8, font_weight='bold', ax=ax)

    sm = plt.cm.ScalarMappable(cmap='YlOrRd', norm=plt.Normalize(vmin=0, vmax=max(node_revenues) if node_revenues else 1e8))
    sm.set_array([])
    cbar = plt.colorbar(sm, ax=ax, shrink=0.6, pad=0.02, format=ticker.FuncFormatter(fmt_millions))
    cbar.set_label('Average Revenue', fontsize=12)

    ax.set_title('Director-Actor Collaboration Network (Color = Avg Revenue)', fontsize=16, fontweight='bold')
    ax.axis('off')
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '39_collaboration_network_revenue.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['39_collaboration_network_revenue.png']
    return report
