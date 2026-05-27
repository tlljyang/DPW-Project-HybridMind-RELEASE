import os
import importlib

_CHARTS_DIR = os.path.dirname(os.path.abspath(__file__))
CHART_REGISTRY = {}
CHART_METAS = {}
SECTION_CHARTS = {}
for fname in sorted(os.listdir(_CHARTS_DIR)):
    if not fname.startswith('chart_') or not fname.endswith('.py'):
        continue
    module_name = fname[:-3]
    try:
        module = importlib.import_module(f'.{module_name}', package=__name__)
    except Exception as e:
        print(f"  [WARN] Failed to import {module_name}: {e}")
        continue
    if not hasattr(module, 'CHART_META') or not hasattr(module, 'plot'):
        continue
    meta = module.CHART_META
    chart_id = meta['id']
    section = meta['section']
    CHART_REGISTRY[chart_id] = module.plot
    CHART_METAS[chart_id] = meta
    if section not in SECTION_CHARTS:
        SECTION_CHARTS[section] = []
    SECTION_CHARTS[section].append(chart_id)
SECTION_TITLES = {
    'genre': 'Genre Analysis',
    'rating': 'Rating Analysis',
    'time': 'Time Trends',
    'revenue': 'Revenue & ROI',
    'credits': 'Cast & Crew',
    'language': 'Language & Country',
    'keywords': 'Keywords',
    'correlation': 'Feature Correlation',
    'collection': 'Collections',
}
