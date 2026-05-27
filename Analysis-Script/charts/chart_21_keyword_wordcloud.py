import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '21_keyword_wordcloud',
    'section': 'keywords',
    'title': 'Keyword Word Cloud',
    'description': 'Visual word cloud of movie plot keywords',
    'requires': ['movies', 'keywords'],
    'figures': ['21_keyword_wordcloud.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    keywords_df = data.get('keywords')
    report = {}
    if keywords_df is None:
        report['figures'] = []
        return report

    all_keywords = []
    keywords_df['keywords_list'] = keywords_df['keywords'].apply(safe_parse_json)
    for _, row in keywords_df.iterrows():
        for kw in row['keywords_list']:
            if isinstance(kw, dict) and 'name' in kw:
                all_keywords.append(kw['name'])
    kw_counts = Counter(all_keywords)

    try:
        from wordcloud import WordCloud
        wc = WordCloud(width=1600, height=800, background_color='white', max_words=100,
                       colormap='viridis').generate_from_frequencies(kw_counts)
        fig, ax = plt.subplots(figsize=(16, 8))
        ax.imshow(wc, interpolation='bilinear')
        ax.axis('off')
        ax.set_title('Movie Keywords Word Cloud', fontsize=16, fontweight='bold')
        fig.savefig(os.path.join(output_dir, '21_keyword_wordcloud.png'), dpi=150, bbox_inches='tight')
        plt.close(fig)
        report['has_wordcloud'] = True
        report['figures'] = ['21_keyword_wordcloud.png']
    except Exception:
        report['has_wordcloud'] = False
        report['figures'] = []
    return report
