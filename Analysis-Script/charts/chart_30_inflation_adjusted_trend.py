import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *



CHART_META = {
    'id': '30_inflation_adjusted_trend',
    'section': 'revenue',
    'title': 'Inflation-Adjusted Budget & Revenue Trends',
    'description': 'Real vs nominal growth in budgets and revenues over time',
    'requires': ['movies'],
    'figures': ['30_inflation_adjusted_trend.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}
    movies_with_money = movies.dropna(subset=['budget', 'revenue'])
    movies_with_money = movies_with_money[(movies_with_money['budget'] > 0) & (movies_with_money['revenue'] > 0)]
    CPI = {1970: 38.8, 1975: 53.8, 1980: 82.4, 1985: 107.6, 1990: 130.7,
           1995: 152.4, 2000: 172.2, 2005: 195.3, 2010: 218.1, 2015: 237.0, 2020: 258.8}
    inflation_df = movies_with_money.dropna(subset=['release_year']).copy()
    inflation_df = inflation_df[(inflation_df['release_year'] >= 1970) & (inflation_df['release_year'] <= 2020)]
    inflation_df['cpi'] = inflation_df['release_year'].apply(
        lambda y: CPI.get(int(y), CPI.get(int(y) - int(y) % 5, None)))
    inflation_df = inflation_df.dropna(subset=['cpi'])
    inflation_df['budget_adj'] = inflation_df['budget'] * (258.8 / inflation_df['cpi'])
    inflation_df['revenue_adj'] = inflation_df['revenue'] * (258.8 / inflation_df['cpi'])
    yearly_avg = inflation_df.groupby('release_year').agg(
        avg_budget=('budget', 'mean'), avg_revenue=('revenue', 'mean'),
        avg_budget_adj=('budget_adj', 'mean'), avg_revenue_adj=('revenue_adj', 'mean')
    ).reset_index()
    fig, axes = plt.subplots(1, 2, figsize=(18, 7))
    axes[0].plot(yearly_avg['release_year'], yearly_avg['avg_budget'] / 1e6, 'b-', label='Nominal Budget', linewidth=2)
    axes[0].plot(yearly_avg['release_year'], yearly_avg['avg_budget_adj'] / 1e6, 'b--', label='Inflation-Adjusted Budget', linewidth=2)
    axes[0].set_title('Average Budget: Nominal vs Inflation-Adjusted', fontweight='bold')
    axes[0].set_xlabel('Year')
    axes[0].set_ylabel('Budget ($M)')
    axes[0].legend()
    axes[1].plot(yearly_avg['release_year'], yearly_avg['avg_revenue'] / 1e6, 'g-', label='Nominal Revenue', linewidth=2)
    axes[1].plot(yearly_avg['release_year'], yearly_avg['avg_revenue_adj'] / 1e6, 'g--', label='Inflation-Adjusted Revenue', linewidth=2)
    axes[1].set_title('Average Revenue: Nominal vs Inflation-Adjusted', fontweight='bold')
    axes[1].set_xlabel('Year')
    axes[1].set_ylabel('Revenue ($M)')
    axes[1].legend()
    plt.suptitle('Inflation-Adjusted Budget & Revenue Trends (Base: 2020)', fontsize=14, fontweight='bold')
    plt.tight_layout()
    fig.savefig(os.path.join(output_dir, '30_inflation_adjusted_trend.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['figures'] = ['30_inflation_adjusted_trend.png']
    return report
