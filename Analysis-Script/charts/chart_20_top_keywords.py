import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '20_top_keywords',
    'section': 'keywords',
    'title': 'Top Keywords',
    'description': 'Most frequently used plot keywords',
    'requires': ['movies', 'keywords'],
    'figures': ['20_top_keywords.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    keywords_df = data.get('keywords')
    report = {}
    if keywords_df is None:
        report['error'] = 'No keywords data available'
        report['figures'] = []
        return report

    all_keywords = []
    keywords_df['keywords_list'] = keywords_df['keywords'].apply(safe_parse_json)
    for _, row in keywords_df.iterrows():
        for kw in row['keywords_list']:
            if isinstance(kw, dict) and 'name' in kw:
                all_keywords.append(kw['name'])

    kw_counts = Counter(all_keywords)
    kw_df = pd.DataFrame(kw_counts.most_common(20), columns=['Keyword', 'Count'])
    report['top_20_keywords'] = kw_df.to_dict('records')
    report['total_unique_keywords'] = len(kw_counts)

    fig, ax = plt.subplots(figsize=(14, 8))
    sns.barplot(data=kw_df, y='Keyword', x='Count', ax=ax, hue='Keyword', legend=False, palette='viridis')
    ax.set_title('Top 20 Most Frequent Keywords', fontsize=14, fontweight='bold')
    ax.set_xlabel('Frequency')
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '20_top_keywords.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['20_top_keywords.png']
    return report
