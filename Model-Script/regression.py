"""
Regression Models: Predict Movie Box Office Revenue
Three approaches: Linear Regression / Random Forest / XGBoost + LightGBM
"""

import os
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.linear_model import LinearRegression, Ridge, Lasso
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler, MultiLabelBinarizer
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import xgboost as xgb
import lightgbm as lgb
import joblib
import warnings
warnings.filterwarnings('ignore')

plt.rcParams['font.sans-serif'] = ['WenQuanYi Micro Hei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'Dataset-Modified')
MODEL_DIR = os.path.join(BASE_DIR, 'Models', 'Regression')


def load_and_preprocess():
    """Load and preprocess data"""
    print("Loading movies_metadata.csv ...")
    df = pd.read_csv(os.path.join(DATA_DIR, 'movies_metadata.csv'), low_memory=False)

    # Parse JSON columns
    def parse_json_col(col):
        def _parse(x):
            try:
                return [d['name'] for d in eval(x)] if pd.notna(x) and x != '[]' else []
            except:
                return []
        return col.apply(_parse)

    df['genres_list'] = parse_json_col(df['genres'])
    df['production_countries_list'] = parse_json_col(df['production_countries'])

    # Basic cleaning
    df['budget'] = pd.to_numeric(df['budget'], errors='coerce')
    df['revenue'] = pd.to_numeric(df['revenue'], errors='coerce')
    df['popularity'] = pd.to_numeric(df['popularity'], errors='coerce')
    df['runtime'] = pd.to_numeric(df['runtime'], errors='coerce')

    # Extract year/month
    df['release_date'] = pd.to_datetime(df['release_date'], errors='coerce')
    df['release_year'] = df['release_date'].dt.year
    df['release_month'] = df['release_date'].dt.month

    # Filter valid samples (records with both budget and revenue)
    df_clean = df[(df['budget'] > 0) & (df['revenue'] > 0)].copy()
    print(f"Valid samples with budget & revenue: {len(df_clean)}")

    # Feature engineering
    # 1. Genre one-hot (top 20)
    mlb = MultiLabelBinarizer()
    genre_dummies = pd.DataFrame(
        mlb.fit_transform(df_clean['genres_list']),
        columns=[f'genre_{g}' for g in mlb.classes_],
        index=df_clean.index
    )

    # 2. Original language (top 10)
    top_langs = df_clean['original_language'].value_counts().head(10).index.tolist()
    df_clean['lang_grouped'] = df_clean['original_language'].apply(
        lambda x: x if x in top_langs else 'other'
    )
    lang_dummies = pd.get_dummies(df_clean['lang_grouped'], prefix='lang')

    # 3. Numeric features
    numeric_features = df_clean[['budget', 'runtime', 'popularity',
                                  'vote_average', 'vote_count',
                                  'release_year', 'release_month']].copy()
    numeric_features = numeric_features.fillna(numeric_features.median())

    # 4. Derived features
    numeric_features['budget_runtime_ratio'] = numeric_features['budget'] / (numeric_features['runtime'] + 1)
    numeric_features['budget_per_vote'] = numeric_features['budget'] / (numeric_features['vote_count'] + 1)
    numeric_features['genre_count'] = df_clean['genres_list'].apply(len)

    # Combine features
    X = pd.concat([numeric_features, genre_dummies, lang_dummies], axis=1)
    y = df_clean['revenue']

    # Log transform
    y_log = np.log1p(y)

    print(f"Feature matrix shape: {X.shape}")
    return X, y, y_log, df_clean


def evaluate_model(y_true, y_pred, name):
    """Evaluate model performance"""
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    mae = mean_absolute_error(y_true, y_pred)
    r2 = r2_score(y_true, y_pred)
    return {'model': name, 'RMSE': rmse, 'MAE': mae, 'R2': r2}


def plot_results(y_test, y_pred, model_name, subdir):
    """Plot predicted vs actual scatter plot + residual plot"""
    out_dir = os.path.join(MODEL_DIR, subdir)
    os.makedirs(out_dir, exist_ok=True)

    fig, axes = plt.subplots(1, 2, figsize=(14, 6))

    # Predicted vs actual
    axes[0].scatter(y_test, y_pred, alpha=0.3, s=10)
    lims = [min(y_test.min(), y_pred.min()), max(y_test.max(), y_pred.max())]
    axes[0].plot(lims, lims, 'r--', linewidth=2)
    axes[0].set_xlabel('Actual Revenue (log)')
    axes[0].set_ylabel('Predicted Revenue (log)')
    axes[0].set_title(f'{model_name}: Predicted vs Actual')

    # Residual distribution
    residuals = y_pred - y_test
    axes[1].hist(residuals, bins=50, edgecolor='black', alpha=0.7)
    axes[1].axvline(0, color='r', linestyle='--')
    axes[1].set_xlabel('Residual')
    axes[1].set_ylabel('Count')
    axes[1].set_title(f'{model_name}: Residual Distribution')

    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, f'{subdir.lower()}_results.png'), dpi=150)
    plt.close()


def plot_feature_importance(importance, feature_names, model_name, subdir, top_n=20):
    """Plot feature importance"""
    out_dir = os.path.join(MODEL_DIR, subdir)
    os.makedirs(out_dir, exist_ok=True)

    indices = np.argsort(importance)[::-1][:top_n]
    plt.figure(figsize=(10, 8))
    plt.barh(range(top_n), importance[indices][::-1])
    plt.yticks(range(top_n), [feature_names[i] for i in indices][::-1])
    plt.xlabel('Feature Importance')
    plt.title(f'{model_name}: Top {top_n} Feature Importance')
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, f'{subdir.lower()}_feature_importance.png'), dpi=150)
    plt.close()


def plot_model_comparison(results):
    """Plot model comparison chart"""
    out_dir = MODEL_DIR
    df_res = pd.DataFrame(results)

    fig, axes = plt.subplots(1, 3, figsize=(18, 6))
    for i, metric in enumerate(['RMSE', 'MAE', 'R2']):
        axes[i].barh(df_res['model'], df_res[metric])
        axes[i].set_title(metric)
        axes[i].set_xlabel(metric)
    plt.suptitle('Regression Model Comparison', fontsize=14)
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, 'regression_model_comparison.png'), dpi=150)
    plt.close()

    return df_res


def train_linear_regression(X, y_log):
    """Approach 1: Linear Regression (including Ridge / Lasso)"""
    print("\n=== Training Linear Regression ===")
    X_train, X_test, y_train, y_test = train_test_split(X, y_log, test_size=0.2, random_state=42)

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    results = []
    best_model = None
    best_r2 = -np.inf
    best_name = None

    for name, model in [('LinearRegression', LinearRegression()),
                        ('Ridge', Ridge(alpha=1.0)),
                        ('Lasso', Lasso(alpha=0.01))]:
        model.fit(X_train_scaled, y_train)
        y_pred = model.predict(X_test_scaled)
        res = evaluate_model(y_test, y_pred, name)
        results.append(res)
        print(f"  {name}: RMSE={res['RMSE']:.4f}, MAE={res['MAE']:.4f}, R2={res['R2']:.4f}")

        if res['R2'] > best_r2:
            best_r2 = res['R2']
            best_model = model
            best_name = name

    # Save best model and result plots
    out_dir = os.path.join(MODEL_DIR, 'LinearRegression')
    os.makedirs(out_dir, exist_ok=True)
    y_pred_best = best_model.predict(X_test_scaled)
    plot_results(y_test, y_pred_best, best_name, 'LinearRegression')
    joblib.dump(best_model, os.path.join(out_dir, 'model.joblib'))
    joblib.dump(scaler, os.path.join(out_dir, 'scaler.joblib'))

    return results


def train_random_forest(X, y_log):
    """Approach 2: Random Forest"""
    print("\n=== Training Random Forest ===")
    X_train, X_test, y_train, y_test = train_test_split(X, y_log, test_size=0.2, random_state=42)

    model = RandomForestRegressor(
        n_estimators=200, max_depth=20, min_samples_split=5,
        n_jobs=-1, random_state=42
    )
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)

    res = evaluate_model(y_test, y_pred, 'RandomForest')
    print(f"  RMSE={res['RMSE']:.4f}, MAE={res['MAE']:.4f}, R2={res['R2']:.4f}")

    out_dir = os.path.join(MODEL_DIR, 'RandomForest')
    os.makedirs(out_dir, exist_ok=True)
    plot_results(y_test, y_pred, 'Random Forest', 'RandomForest')
    plot_feature_importance(model.feature_importances_, X.columns, 'Random Forest', 'RandomForest')
    joblib.dump(model, os.path.join(out_dir, 'model.joblib'))

    return [res]


def train_gradient_boosting(X, y_log):
    """Approach 3: XGBoost + LightGBM"""
    print("\n=== Training Gradient Boosting (XGBoost + LightGBM) ===")
    X_train, X_test, y_train, y_test = train_test_split(X, y_log, test_size=0.2, random_state=42)

    results = []

    # XGBoost
    xgb_model = xgb.XGBRegressor(
        n_estimators=300, max_depth=6, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8,
        random_state=42, n_jobs=-1
    )
    xgb_model.fit(X_train, y_train, eval_set=[(X_test, y_test)], verbose=False)
    y_pred_xgb = xgb_model.predict(X_test)
    res_xgb = evaluate_model(y_test, y_pred_xgb, 'XGBoost')
    results.append(res_xgb)
    print(f"  XGBoost: RMSE={res_xgb['RMSE']:.4f}, MAE={res_xgb['MAE']:.4f}, R2={res_xgb['R2']:.4f}")

    # LightGBM
    lgb_model = lgb.LGBMRegressor(
        n_estimators=300, max_depth=6, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8,
        random_state=42, n_jobs=-1, verbose=-1
    )
    lgb_model.fit(X_train, y_train)
    y_pred_lgb = lgb_model.predict(X_test)
    res_lgb = evaluate_model(y_test, y_pred_lgb, 'LightGBM')
    results.append(res_lgb)
    print(f"  LightGBM: RMSE={res_lgb['RMSE']:.4f}, MAE={res_lgb['MAE']:.4f}, R2={res_lgb['R2']:.4f}")

    out_dir = os.path.join(MODEL_DIR, 'GradientBoosting')
    os.makedirs(out_dir, exist_ok=True)

    # Save both models
    plot_results(y_test, y_pred_xgb, 'XGBoost', 'GradientBoosting')
    plot_feature_importance(xgb_model.feature_importances_, X.columns, 'XGBoost', 'GradientBoosting')
    joblib.dump(xgb_model, os.path.join(out_dir, 'xgboost_model.joblib'))
    joblib.dump(lgb_model, os.path.join(out_dir, 'lightgbm_model.joblib'))

    return results


def main():
    print("=" * 60)
    print("Regression Models: Predict Movie Revenue")
    print("=" * 60)

    X, y, y_log, df_clean = load_and_preprocess()

    all_results = []
    all_results.extend(train_linear_regression(X, y_log))
    all_results.extend(train_random_forest(X, y_log))
    all_results.extend(train_gradient_boosting(X, y_log))

    # Model comparison chart
    comp_df = plot_model_comparison(all_results)

    # Save results
    comp_df.to_csv(os.path.join(MODEL_DIR, 'regression_results.csv'), index=False)

    print("\n" + "=" * 60)
    print("Model Comparison Summary:")
    print(comp_df.to_string(index=False))
    print("=" * 60)
    print(f"\nAll models saved to: {MODEL_DIR}")


if __name__ == '__main__':
    main()
