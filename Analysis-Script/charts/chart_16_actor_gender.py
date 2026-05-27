import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '16_actor_gender',
    'section': 'credits',
    'title': 'Actor Gender Distribution',
    'description': 'Gender breakdown of cast members across the dataset',
    'requires': ['movies', 'credits'],
    'figures': ['16_actor_gender.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    credits_df = data.get('credits')
    report = {}
    if credits_df is None:
        report['figures'] = []
        return report

    actor_gender = []
    credits_df['cast_list'] = credits_df['cast'].apply(safe_parse_json)
    for _, row in credits_df.iterrows():
        for c in row['cast_list'][:5]:
            if isinstance(c, dict) and 'name' in c:
                if 'gender' in c and c['gender'] in (1, 2):
                    actor_gender.append(c['gender'])

    if actor_gender:
        gender_counts = Counter(actor_gender)
        labels = ['Female' if k == 1 else 'Male' for k in gender_counts.keys()]
        sizes = list(gender_counts.values())
        fig, ax = plt.subplots(figsize=(8, 8))
        ax.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=90, colors=['#ff9999', '#66b3ff'])
        ax.set_title('Actor Gender Distribution (Top 5 Billed)', fontsize=14, fontweight='bold')
        fig.savefig(os.path.join(output_dir, '16_actor_gender.png'), dpi=150, bbox_inches='tight')
        plt.close(fig)
        report['actor_gender_ratio'] = {k: v for k, v in zip(labels, sizes)}

    report['figures'] = ['16_actor_gender.png']
    return report
