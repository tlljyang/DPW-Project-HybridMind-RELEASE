import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '17_language_distribution',
    'section': 'language',
    'title': 'Language Distribution',
    'description': 'Distribution of original languages in movies',
    'requires': ['movies'],
    'figures': ['17_language_distribution.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    lang_counts = movies['original_language'].dropna().value_counts().head(15)
    lang_df = pd.DataFrame({'Language': lang_counts.index, 'Count': lang_counts.values})
    lang_map = {'en': 'English', 'fr': 'French', 'it': 'Italian', 'de': 'German', 'es': 'Spanish',
                'hi': 'Hindi', 'ru': 'Russian', 'ja': 'Japanese', 'ko': 'Korean', 'zh': 'Chinese',
                'pt': 'Portuguese', 'sv': 'Swedish', 'da': 'Danish', 'cn': 'Chinese', 'nl': 'Dutch'}
    lang_df['Language_Name'] = lang_df['Language'].map(lang_map).fillna(lang_df['Language'])
    report['top_15_languages'] = lang_df.to_dict('records')

    fig, ax = plt.subplots(figsize=(14, 7))
    sns.barplot(data=lang_df, y='Language_Name', x='Count', ax=ax, hue='Language_Name', legend=False, palette='Set2')
    ax.set_title('Top 15 Original Languages', fontsize=14, fontweight='bold')
    ax.set_xlabel('Number of Movies')
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '17_language_distribution.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['17_language_distribution.png']
    return report
