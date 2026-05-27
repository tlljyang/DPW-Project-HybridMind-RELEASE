import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '34_rating_budget_revenue_bubble',
    'section': 'correlation',
    'title': 'Rating-Budget-Revenue Bubble Chart',
    'description': 'Three-dimensional relationship: size=vote count, color=rating',
    'requires': ['movies'],
    'figures': ['34_rating_budget_revenue_bubble.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    movies_with_money = movies.dropna(subset=['budget', 'revenue', 'vote_average', 'vote_count'])
    movies_with_money = movies_with_money[(movies_with_money['budget'] > 0) & (movies_with_money['revenue'] > 0)]
    bubble_sample = movies_with_money.sample(n=min(2000, len(movies_with_money)), random_state=42)
    fig, ax = plt.subplots(figsize=(12, 9))
    scatter = ax.scatter(bubble_sample['budget'], bubble_sample['revenue'],
                         s=bubble_sample['vote_count'] / 20, c=bubble_sample['vote_average'],
                         cmap='RdYlGn', alpha=0.5, edgecolors='grey', linewidth=0.3)
    cbar = plt.colorbar(scatter, ax=ax, label='Vote Average')
    max_val = max(bubble_sample['budget'].max(), bubble_sample['revenue'].max())
    ax.plot([0, max_val], [0, max_val], 'r--', alpha=0.5, label='Break-even')
    ax.set_title('Budget vs Revenue (size=Vote Count, color=Rating)', fontsize=14, fontweight='bold')
    ax.set_xlabel('Budget ($)')
    ax.set_ylabel('Revenue ($)')
    ax.legend()
    ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f'${x / 1e6:.0f}M'))
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f'${x / 1e6:.0f}M'))
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '34_rating_budget_revenue_bubble.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['34_rating_budget_revenue_bubble.png']
    return report
