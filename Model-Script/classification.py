"""
Classification Models: Predict Movie Success/Failure (Binary) and Rating Tier (Multi-class)
Approach A: Binary classification — whether box office is profitable (revenue > budget)
Approach B: Multi-class classification — rating tier classification (High/Medium/Low)
Models: Logistic Regression / Random Forest / Gradient Boosting
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler, MultiLabelBinarizer, LabelEncoder
from sklearn.metrics import (classification_report, confusion_matrix,
                             accuracy_score, f1_score, roc_auc_score,
                             roc_curve, precision_recall_curve)
import xgboost as xgb
import lightgbm as lgb
import joblib
import warnings
warnings.filterwarnings('ignore')

plt.rcParams['font.sans-serif'] = ['WenQuanYi Micro Hei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'Dataset-Modified')
MODEL_DIR = os.path.join(BASE_DIR, 'Models', 'Classification')


def load_and_preprocess():
    """Load and preprocess data"""
    print("Loading data for classification ...")
    df = pd.read_csv(os.path.join(DATA_DIR, 'movies_metadata.csv'), low_memory=False)

    def parse_json_col(col):
        def _parse(x):
            try:
                return [d['name'] for d in eval(x)] if pd.notna(x) and x != '[]' else []
            except:
                return []
        return col.apply(_parse)

    df['genres_list'] = parse_json_col(df['genres'])
    df['budget'] = pd.to_numeric(df['budget'], errors='coerce')
    df['revenue'] = pd.to_numeric(df['revenue'], errors='coerce')
    df['popularity'] = pd.to_numeric(df['popularity'], errors='coerce')
    df['runtime'] = pd.to_numeric(df['runtime'], errors='coerce')
    df['release_date'] = pd.to_datetime(df['release_date'], errors='coerce')
    df['release_year'] = df['release_date'].dt.year
    df['release_month'] = df['release_date'].dt.month

    # --- Binary classification data ---
    df_binary = df[(df['budget'] > 0) & (df['revenue'] > 0)].copy()
    df_binary['success'] = (df_binary['revenue'] > df_binary['budget']).astype(int)
    print(f"Binary classification samples: {len(df_binary)}")
    print(f"  Success: {(df_binary['success']==1).sum()}, Flop: {(df_binary['success']==0).sum()}")

    # --- Multi-class classification data ---
    df_multi = df[df['vote_count'] >= 50].copy()
    df_multi['rating_tier'] = pd.cut(
        df_multi['vote_average'],
        bins=[0, 4, 6, 10],
        labels=['Low', 'Medium', 'High']
    )
    df_multi = df_multi.dropna(subset=['rating_tier'])
    print(f"Multi-class classification samples: {len(df_multi)}")
    print(f"  Rating distribution:\n{df_multi['rating_tier'].value_counts().to_string()}")

    return df_binary, df_multi


def build_features(df, include_revenue=False):
    """Build feature matrix"""
    mlb = MultiLabelBinarizer()
    genre_dummies = pd.DataFrame(
        mlb.fit_transform(df['genres_list']),
        columns=[f'genre_{g}' for g in mlb.classes_],
        index=df.index
    )

    top_langs = df['original_language'].value_counts().head(10).index.tolist()
    df['lang_grouped'] = df['original_language'].apply(lambda x: x if x in top_langs else 'other')
    lang_dummies = pd.get_dummies(df['lang_grouped'], prefix='lang')

    feature_cols = ['budget', 'runtime', 'popularity', 'vote_average', 'vote_count',
                    'release_year', 'release_month']
    if include_revenue:
        feature_cols.append('revenue')

    numeric_features = df[feature_cols].copy().fillna(df[feature_cols].median())
    numeric_features['genre_count'] = df['genres_list'].apply(len)
    numeric_features['budget_per_minute'] = numeric_features['budget'] / (numeric_features['runtime'] + 1)

    X = pd.concat([numeric_features, genre_dummies, lang_dummies], axis=1)
    return X, mlb


def plot_confusion_matrix(y_true, y_pred, labels, model_name, out_path):
    """Plot confusion matrix"""
    cm = confusion_matrix(y_true, y_pred)
    plt.figure(figsize=(8, 6))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                xticklabels=labels, yticklabels=labels)
    plt.xlabel('Predicted')
    plt.ylabel('Actual')
    plt.title(f'{model_name} - Confusion Matrix')
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()


def plot_roc_curves(y_test, y_proba_dict, out_path):
    """Plot ROC curves"""
    plt.figure(figsize=(10, 8))
    for name, y_proba in y_proba_dict.items():
        fpr, tpr, _ = roc_curve(y_test, y_proba)
        auc = roc_auc_score(y_test, y_proba)
        plt.plot(fpr, tpr, label=f'{name} (AUC={auc:.4f})')
    plt.plot([0, 1], [0, 1], 'k--')
    plt.xlabel('False Positive Rate')
    plt.ylabel('True Positive Rate')
    plt.title('ROC Curves Comparison')
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()


def train_binary_classification(df_binary):
    """Approach A: Binary classification — predict whether box office is profitable"""
    print("\n" + "=" * 60)
    print("Binary Classification: Revenue > Budget ?")
    print("=" * 60)

    X, mlb = build_features(df_binary, include_revenue=False)
    y = df_binary['success']
    feature_names = X.columns.tolist()

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    models = {
        'LogisticRegression': LogisticRegression(max_iter=1000, random_state=42),
        'RandomForest': RandomForestClassifier(n_estimators=200, max_depth=15, n_jobs=-1, random_state=42),
        'XGBoost': xgb.XGBClassifier(n_estimators=200, max_depth=6, learning_rate=0.05,
                                      use_label_encoder=False, eval_metric='logloss',
                                      random_state=42, n_jobs=-1),
        'LightGBM': lgb.LGBMClassifier(n_estimators=200, max_depth=6, learning_rate=0.05,
                                        random_state=42, n_jobs=-1, verbose=-1),
    }

    out_dir = os.path.join(MODEL_DIR, 'BinarySuccess')
    os.makedirs(out_dir, exist_ok=True)

    results = []
    roc_data = {}

    for name, model in models.items():
        if name == 'LogisticRegression':
            model.fit(X_train_scaled, y_train)
            y_pred = model.predict(X_test_scaled)
            y_proba = model.predict_proba(X_test_scaled)[:, 1]
        else:
            model.fit(X_train, y_train)
            y_pred = model.predict(X_test)
            y_proba = model.predict_proba(X_test)[:, 1]

        acc = accuracy_score(y_test, y_pred)
        f1 = f1_score(y_test, y_pred, average='weighted')
        auc = roc_auc_score(y_test, y_proba)
        results.append({'model': name, 'accuracy': acc, 'f1_score': f1, 'auc': auc})
        roc_data[name] = y_proba

        print(f"\n  {name}: Acc={acc:.4f}, F1={f1:.4f}, AUC={auc:.4f}")
        print(classification_report(y_test, y_pred, target_names=['Flop', 'Success']))

        plot_confusion_matrix(y_test, y_pred, ['Flop', 'Success'], name,
                              os.path.join(out_dir, f'{name}_confusion.png'))

        joblib.dump(model, os.path.join(out_dir, f'{name.lower()}_model.joblib'))

    joblib.dump(scaler, os.path.join(out_dir, 'scaler.joblib'))
    plot_roc_curves(y_test, roc_data, os.path.join(out_dir, 'roc_curves.png'))

    # Model comparison chart
    res_df = pd.DataFrame(results)
    fig, axes = plt.subplots(1, 3, figsize=(18, 5))
    for i, metric in enumerate(['accuracy', 'f1_score', 'auc']):
        axes[i].barh(res_df['model'], res_df[metric])
        axes[i].set_title(metric)
    plt.suptitle('Binary Classification: Model Comparison')
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, 'binary_model_comparison.png'), dpi=150)
    plt.close()

    res_df.to_csv(os.path.join(out_dir, 'binary_results.csv'), index=False)
    return results


def train_multiclass_classification(df_multi):
    """Approach B: Multi-class classification — rating tier High/Medium/Low"""
    print("\n" + "=" * 60)
    print("Multi-class Classification: Rating Tier (High/Medium/Low)")
    print("=" * 60)

    X, mlb = build_features(df_multi, include_revenue=False)
    y = df_multi['rating_tier']

    le = LabelEncoder()
    y_encoded = le.fit_transform(y)

    X_train, X_test, y_train, y_test = train_test_split(X, y_encoded, test_size=0.2,
                                                          random_state=42, stratify=y_encoded)

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    models = {
        'LogisticRegression': LogisticRegression(max_iter=1000, random_state=42),
        'RandomForest': RandomForestClassifier(n_estimators=200, max_depth=15, n_jobs=-1, random_state=42),
        'XGBoost': xgb.XGBClassifier(n_estimators=200, max_depth=6, learning_rate=0.05,
                                      use_label_encoder=False, eval_metric='mlogloss',
                                      random_state=42, n_jobs=-1),
        'LightGBM': lgb.LGBMClassifier(n_estimators=200, max_depth=6, learning_rate=0.05,
                                        random_state=42, n_jobs=-1, verbose=-1),
    }

    out_dir = os.path.join(MODEL_DIR, 'MultiClassRating')
    os.makedirs(out_dir, exist_ok=True)

    results = []
    class_labels = le.classes_.tolist()

    for name, model in models.items():
        if name == 'LogisticRegression':
            model.fit(X_train_scaled, y_train)
            y_pred = model.predict(X_test_scaled)
        else:
            model.fit(X_train, y_train)
            y_pred = model.predict(X_test)

        acc = accuracy_score(y_test, y_pred)
        f1 = f1_score(y_test, y_pred, average='weighted')
        results.append({'model': name, 'accuracy': acc, 'f1_score': f1})

        print(f"\n  {name}: Acc={acc:.4f}, F1={f1:.4f}")
        print(classification_report(y_test, y_pred, target_names=class_labels))

        plot_confusion_matrix(y_test, y_pred, class_labels, name,
                              os.path.join(out_dir, f'{name}_confusion.png'))

        joblib.dump(model, os.path.join(out_dir, f'{name.lower()}_model.joblib'))

    joblib.dump(scaler, os.path.join(out_dir, 'scaler.joblib'))
    joblib.dump(le, os.path.join(out_dir, 'label_encoder.joblib'))

    res_df = pd.DataFrame(results)
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for i, metric in enumerate(['accuracy', 'f1_score']):
        axes[i].barh(res_df['model'], res_df[metric])
        axes[i].set_title(metric)
    plt.suptitle('Multi-class Classification: Model Comparison')
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, 'multiclass_model_comparison.png'), dpi=150)
    plt.close()

    res_df.to_csv(os.path.join(out_dir, 'multiclass_results.csv'), index=False)
    return results


def main():
    print("=" * 60)
    print("Classification Models: Movie Success & Rating Prediction")
    print("=" * 60)

    df_binary, df_multi = load_and_preprocess()
    binary_results = train_binary_classification(df_binary)
    multi_results = train_multiclass_classification(df_multi)

    print("\n" + "=" * 60)
    print("All classification models saved to:", MODEL_DIR)
    print("=" * 60)


if __name__ == '__main__':
    main()
