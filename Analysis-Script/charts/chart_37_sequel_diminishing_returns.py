import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '37_sequel_diminishing_returns',
    'section': 'collection',
    'title': 'Sequel Diminishing Returns',
    'description': 'Revenue/Budget/Rating/ROI decay across sequels in franchises',
    'requires': ['movies'],
    'figures': ['37_sequel_diminishing_returns.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    collection_movies = movies[movies['belongs_to_collection_parsed'].apply(lambda x: len(x) > 0)].copy()
    collection_movies = collection_movies[collection_movies['revenue'].notna() & collection_movies['budget'].notna()]
    collection_movies = collection_movies[collection_movies['revenue'] > 0]
    collection_movies = collection_movies[collection_movies['release_date'].notna()]

    if len(collection_movies) < 10:
        report['figures'] = []
        return report

    rows = []
    for _, row in collection_movies.iterrows():
        coll = row['belongs_to_collection_parsed']
        if coll and isinstance(coll, list) and len(coll) > 0 and isinstance(coll[0], dict) and 'name' in coll[0]:
            rows.append({
                'collection': coll[0]['name'],
                'collection_id': coll[0].get('id', coll[0]['name']),
                'title': row.get('title', ''),
                'release_date': row['release_date'],
                'revenue': row['revenue'],
                'budget': row['budget'],
                'vote_average': row.get('vote_average', np.nan),
                'roi': (row['revenue'] - row['budget']) / row['budget'] if row['budget'] > 0 else np.nan,
            })

    df = pd.DataFrame(rows)
    if len(df) < 10:
        report['figures'] = []
        return report

    df = df.sort_values(['collection', 'release_date'])
    df['seq_num'] = df.groupby('collection').cumcount() + 1
    df['first_revenue'] = df.groupby('collection')['revenue'].transform('first')
    df['first_budget'] = df.groupby('collection')['budget'].transform('first')
    df['first_rating'] = df.groupby('collection')['vote_average'].transform('first')
    df['rev_pct'] = df['revenue'] / df['first_revenue'] * 100
    df['budget_pct'] = df['budget'] / df['first_budget'] * 100
    df['rating_pct'] = df['vote_average'] / df['first_rating'] * 100

    coll_sizes = df.groupby('collection')['seq_num'].max()
    valid_collections = coll_sizes[coll_sizes >= 3].index
    df_valid = df[df['collection'].isin(valid_collections)]

    if len(df_valid) < 5:
        report['figures'] = []
        return report

    top_collections = df_valid.groupby('collection')['revenue'].sum().nlargest(12).index
    df_plot = df_valid[df_valid['collection'].isin(top_collections)]

    fig, axes = plt.subplots(2, 2, figsize=(20, 16))

    ax = axes[0, 0]
    for coll_name, group in df_plot.groupby('collection'):
        label = coll_name if len(coll_name) <= 25 else coll_name[:22] + '...'
        ax.plot(group['seq_num'], group['rev_pct'], marker='o', alpha=0.6, label=label, linewidth=1.5)
    mean_curve = df_valid.groupby('seq_num')['rev_pct'].mean()
    ax.plot(mean_curve.index, mean_curve.values, 'k--', linewidth=3, marker='s', markersize=8, label='Mean', zorder=10)
    ax.axhline(y=100, color='gray', linestyle=':', alpha=0.5)
    ax.set_title('Revenue vs 1st Installment (%)', fontsize=13, fontweight='bold')
    ax.set_xlabel('Sequel Number')
    ax.set_ylabel('Revenue % of 1st Film')
    ax.legend(fontsize=7, ncol=2, loc='upper right')
    ax.set_xlim(0.5, 15.5)

    ax = axes[0, 1]
    for coll_name, group in df_plot.groupby('collection'):
        label = coll_name if len(coll_name) <= 25 else coll_name[:22] + '...'
        ax.plot(group['seq_num'], group['budget_pct'], marker='o', alpha=0.6, label=label, linewidth=1.5)
    mean_budget = df_valid.groupby('seq_num')['budget_pct'].mean()
    ax.plot(mean_budget.index, mean_budget.values, 'k--', linewidth=3, marker='s', markersize=8, label='Mean', zorder=10)
    ax.axhline(y=100, color='gray', linestyle=':', alpha=0.5)
    ax.set_title('Budget vs 1st Installment (%)', fontsize=13, fontweight='bold')
    ax.set_xlabel('Sequel Number')
    ax.set_ylabel('Budget % of 1st Film')
    ax.legend(fontsize=7, ncol=2, loc='upper right')
    ax.set_xlim(0.5, 15.5)

    ax = axes[1, 0]
    for coll_name, group in df_plot.groupby('collection'):
        label = coll_name if len(coll_name) <= 25 else coll_name[:22] + '...'
        ax.plot(group['seq_num'], group['vote_average'], marker='o', alpha=0.6, label=label, linewidth=1.5)
    mean_rating = df_valid.groupby('seq_num')['vote_average'].mean()
    ax.plot(mean_rating.index, mean_rating.values, 'k--', linewidth=3, marker='s', markersize=8, label='Mean', zorder=10)
    ax.set_title('Rating by Sequel Number', fontsize=13, fontweight='bold')
    ax.set_xlabel('Sequel Number')
    ax.set_ylabel('Vote Average')
    ax.legend(fontsize=7, ncol=2, loc='upper right')
    ax.set_xlim(0.5, 15.5)

    ax = axes[1, 1]
    for coll_name, group in df_plot.groupby('collection'):
        label = coll_name if len(coll_name) <= 25 else coll_name[:22] + '...'
        roi_vals = group['roi'].dropna()
        if len(roi_vals) > 0:
            ax.plot(group.loc[roi_vals.index, 'seq_num'], roi_vals, marker='o', alpha=0.6, label=label, linewidth=1.5)
    mean_roi = df_valid.groupby('seq_num')['roi'].mean()
    ax.plot(mean_roi.index, mean_roi.values, 'k--', linewidth=3, marker='s', markersize=8, label='Mean', zorder=10)
    ax.axhline(y=0, color='red', linestyle=':', alpha=0.5)
    ax.set_title('ROI by Sequel Number', fontsize=13, fontweight='bold')
    ax.set_xlabel('Sequel Number')
    ax.set_ylabel('ROI (x)')
    ax.legend(fontsize=7, ncol=2, loc='upper right')
    ax.set_xlim(0.5, 15.5)

    plt.suptitle('Sequel Diminishing Returns: Revenue / Budget / Rating / ROI', fontsize=16, fontweight='bold', y=1.01)
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '37_sequel_diminishing_returns.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    summary = df_valid.groupby('seq_num').agg(
        avg_revenue_pct=('rev_pct', 'mean'),
        avg_budget_pct=('budget_pct', 'mean'),
        avg_rating=('vote_average', 'mean'),
        avg_roi=('roi', 'mean'),
        count=('revenue', 'count')
    ).round(2).reset_index()
    report['sequel_summary'] = summary.to_dict('records')
    report['total_collections_analyzed'] = len(valid_collections)

    report['figures'] = ['37_sequel_diminishing_returns.png']
    return report
