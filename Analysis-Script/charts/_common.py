import os
import sys
import json
import ast
import warnings
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import seaborn as sns
from collections import Counter

warnings.filterwarnings('ignore')

CROSS_PLATFORM_FONTS = []
if sys.platform == 'win32':
    CROSS_PLATFORM_FONTS = ['Microsoft YaHei', 'SimHei', 'SimSun', 'KaiTi', 'DejaVu Sans']
elif sys.platform == 'darwin':
    CROSS_PLATFORM_FONTS = ['PingFang SC', 'Heiti SC', 'STHeiti', 'Arial Unicode MS', 'DejaVu Sans']
else:
    CROSS_PLATFORM_FONTS = ['WenQuanYi Micro Hei', 'WenQuanYi Zen Hei', 'Noto Sans CJK SC', 'Droid Sans Fallback', 'DejaVu Sans']

available_font = None
try:
    import matplotlib.font_manager as fm
    system_fonts = {f.name for f in fm.fontManager.ttflist}
    for font in CROSS_PLATFORM_FONTS:
        if font in system_fonts:
            available_font = font
            break
except Exception:
    pass

if available_font:
    plt.rcParams['font.sans-serif'] = [available_font] + CROSS_PLATFORM_FONTS + ['DejaVu Sans']
else:
    plt.rcParams['font.sans-serif'] = CROSS_PLATFORM_FONTS + ['DejaVu Sans']

plt.rcParams['axes.unicode_minus'] = False
sns.set_theme(style="whitegrid", palette="muted")


def safe_parse_json(val):
    if pd.isna(val) or val == '' or val == '[]' or val is None:
        return []
    if isinstance(val, list):
        return val
    try:
        result = json.loads(val)
        if isinstance(result, list):
            return result
        if isinstance(result, dict):
            return [result]
        return []
    except (json.JSONDecodeError, TypeError):
        try:
            result = ast.literal_eval(str(val))
            if isinstance(result, list):
                return result
            if isinstance(result, dict):
                return [result]
        except:
            pass
    return []


def fmt_millions(x, _):
    return f'${x / 1e6:.0f}M'
