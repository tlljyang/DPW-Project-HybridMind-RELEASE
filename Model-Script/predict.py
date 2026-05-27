#!/usr/bin/env python3
"""
Unified ML Prediction Script for Electron Integration
Usage: python predict.py <command> <json_input>
Commands:
  regression          - Predict box office revenue
  classify-binary     - Predict if movie breaks even
  classify-rating     - Predict rating tier
  cluster-movie       - Movie cluster classification
  cluster-info        - Get cluster profile info
  recommend           - Get movie recommendations
  recommend-users     - Get available user list
  model-info          - Get model overview info
  dl-nlp              - NLP text analysis (genre + sentiment)
  dl-anomaly          - Autoencoder anomaly detection
  dl-ncf-recommend    - Neural collaborative filtering recommendation
  dl-ncf-users        - NCF available user list
  dl-model-info       - Deep learning model overview
"""

import sys
import os
import json
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import svds as sparse_svds
from sklearn.metrics.pairwise import cosine_similarity

# Recommender system class definitions (needed for joblib deserialization)
class UserBasedCF:
    def __init__(self, k_neighbors=20):
        self.k_neighbors = k_neighbors
    def predict_rating(self, user_id, movie_id):
        if user_id not in self.user_map or movie_id not in self.movie_map:
            return None
        u_idx = self.user_map[user_id]
        m_idx = self.movie_map[movie_id]
        sim = self.user_similarity[u_idx]
        rated = self.user_item_matrix[:, m_idx].toarray().flatten()
        rated_mask = rated != 0
        if not rated_mask.any():
            return float(self.user_means[u_idx])
        sim_rated = sim[rated_mask]
        rated_vals = rated[rated_mask]
        top_k_idx = np.argsort(sim_rated)[-self.k_neighbors:]
        top_sim = sim_rated[top_k_idx]
        top_ratings = rated_vals[top_k_idx]
        denom = np.abs(top_sim).sum()
        if denom == 0:
            return float(self.user_means[u_idx])
        return float(self.user_means[u_idx] + (top_sim * (top_ratings - self.user_means[rated_mask][top_k_idx])).sum() / denom)
    def recommend(self, user_id, top_k=10):
        if user_id not in self.user_map:
            return None
        u_idx = self.user_map[user_id]
        rated = self.user_item_matrix[u_idx].toarray().flatten()
        unrated = np.where(rated == 0)[0]
        scores = []
        for m_idx in unrated[:200]:
            mid = self.inv_movie_map[m_idx]
            pred = self.predict_rating(user_id, mid)
            if pred is not None:
                scores.append((mid, pred))
        scores.sort(key=lambda x: x[1], reverse=True)
        return [s[0] for s in scores[:top_k]]

class ItemBasedCF:
    def __init__(self, k_neighbors=20):
        self.k_neighbors = k_neighbors
    def predict_rating(self, user_id, movie_id):
        if user_id not in self.user_map or movie_id not in self.movie_map:
            return None
        u_idx = self.user_map[user_id]
        m_idx = self.movie_map[movie_id]
        user_ratings = self.user_item_matrix[u_idx].toarray().flatten()
        rated_mask = user_ratings != 0
        if not rated_mask.any():
            return 3.0
        sim = self.item_similarity[m_idx]
        sim_rated = sim[rated_mask]
        rated_vals = user_ratings[rated_mask]
        top_k_idx = np.argsort(sim_rated)[-self.k_neighbors:]
        top_sim = sim_rated[top_k_idx]
        top_ratings = rated_vals[top_k_idx]
        denom = np.abs(top_sim).sum()
        if denom == 0:
            return 3.0
        return float((top_sim * top_ratings).sum() / denom)
    def recommend(self, user_id, top_k=10):
        if user_id not in self.user_map:
            return None
        u_idx = self.user_map[user_id]
        rated = self.user_item_matrix[u_idx].toarray().flatten()
        unrated = np.where(rated == 0)[0]
        scores = []
        for m_idx in unrated[:200]:
            mid = self.inv_movie_map[m_idx]
            pred = self.predict_rating(user_id, mid)
            if pred is not None:
                scores.append((mid, pred))
        scores.sort(key=lambda x: x[1], reverse=True)
        return [s[0] for s in scores[:top_k]]

class MatrixFactorization:
    def __init__(self, n_factors=50):
        self.n_factors = n_factors
    def predict_rating(self, user_id, movie_id):
        if user_id not in self.user_map or movie_id not in self.movie_map:
            return None
        u_idx = self.user_map[user_id]
        m_idx = self.movie_map[movie_id]
        return float(self.global_mean + self.U[u_idx] @ self.V[m_idx])
    def recommend(self, user_id, top_k=10):
        if user_id not in self.user_map:
            return None
        u_idx = self.user_map[user_id]
        scores = self.global_mean + self.V @ self.U[u_idx]
        top_indices = np.argsort(scores)[::-1][:top_k]
        return [self.inv_movie_map[i] for i in top_indices]

# ---- PyTorch model definitions (needed for deserialization) ----
import torch
import torch.nn as _nn
import re as _re

class _GenreLSTM(_nn.Module):
    def __init__(self, vocab_size, embed_dim, hidden_dim, num_genres, num_sentiments):
        super().__init__()
        self.embedding = _nn.Embedding(vocab_size, embed_dim, padding_idx=0)
        self.lstm = _nn.LSTM(embed_dim, hidden_dim, batch_first=True, bidirectional=True)
        self.dropout = _nn.Dropout(0.3)
        self.fc_genre = _nn.Linear(hidden_dim * 2, num_genres)
        self.fc_sentiment = _nn.Linear(hidden_dim * 2, num_sentiments)
    def forward(self, x):
        emb = self.embedding(x)
        out, _ = self.lstm(emb)
        mask = (x != 0).float().unsqueeze(-1)
        mask_sum = mask.sum(dim=1).clamp(min=1)
        pooled = self.dropout((out * mask).sum(dim=1) / mask_sum)
        return torch.sigmoid(self.fc_genre(pooled)), self.fc_sentiment(pooled)

class _MovieAutoencoder(_nn.Module):
    def __init__(self, input_dim=41, latent_dim=8):
        super().__init__()
        self.encoder = _nn.Sequential(_nn.Linear(input_dim, 32), _nn.ReLU(), _nn.Linear(32, 16), _nn.ReLU(), _nn.Linear(16, latent_dim))
        self.decoder = _nn.Sequential(_nn.Linear(latent_dim, 16), _nn.ReLU(), _nn.Linear(16, 32), _nn.ReLU(), _nn.Linear(32, input_dim))
    def forward(self, x):
        z = self.encoder(x)
        return self.decoder(z), z

class _NCF(_nn.Module):
    def __init__(self, n_users, n_movies, embed_dim=32):
        super().__init__()
        self.user_embed = _nn.Embedding(n_users, embed_dim)
        self.movie_embed = _nn.Embedding(n_movies, embed_dim)
        self.mlp = _nn.Sequential(_nn.Linear(embed_dim*2, 64), _nn.ReLU(), _nn.Linear(64, 32), _nn.ReLU(), _nn.Linear(32, 16), _nn.ReLU(), _nn.Linear(16, 1))
    def forward(self, u, m):
        x = torch.cat([self.user_embed(u), self.movie_embed(m)], dim=1)
        return self.mlp(x).squeeze(1)

_DL_DEVICE = torch.device('cpu')

def _find_project_root():
    """Find project root containing Models/ and Dataset-Modified/"""
    # 1. Check env vars from Electron
    env_model = os.environ.get('MODEL_DIR')
    if env_model and os.path.exists(env_model):
        return os.path.dirname(env_model)
    # 2. Default: two levels up from script (dev mode)
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if os.path.exists(os.path.join(base, 'Models')):
        return base
    # 3. Search upward from script location (portable exe)
    current = os.path.dirname(os.path.abspath(__file__))
    for _ in range(5):
        parent = os.path.dirname(current)
        if not parent or parent == current:
            break
        if os.path.exists(os.path.join(parent, 'Models')):
            return parent
        current = parent
    return base


BASE_DIR = _find_project_root()
MODEL_DIR = os.environ.get('MODEL_DIR', os.path.join(BASE_DIR, 'Models'))
DATA_DIR = os.environ.get('DATA_DIR', os.path.join(BASE_DIR, 'Dataset-Modified'))


def get_all_genres():
    """Get all genre categories from training data"""
    df = pd.read_csv(os.path.join(DATA_DIR, 'movies_metadata.csv'), low_memory=False)
    all_genres = set()
    for val in df['genres'].dropna():
        try:
            for d in eval(val):
                all_genres.add(d['name'])
        except:
            pass
    return sorted(all_genres)


def get_all_languages():
    """Get top 10 languages"""
    df = pd.read_csv(os.path.join(DATA_DIR, 'movies_metadata.csv'), low_memory=False)
    return df['original_language'].value_counts().head(10).index.tolist()


def get_cached_metadata():
    """Get cached feature metadata (consistent with training)"""
    cache_path = os.path.join(MODEL_DIR, 'feature_metadata.json')
    if os.path.exists(cache_path):
        with open(cache_path) as f:
            return json.load(f)

    # Derive from model feature names
    import joblib
    model_path = os.path.join(MODEL_DIR, 'Regression', 'RandomForest', 'model.joblib')
    if not os.path.exists(model_path):
        model_path = os.path.join(MODEL_DIR, 'Classification', 'BinarySuccess', 'xgboost_model.joblib')
    model = joblib.load(model_path)
    feature_names = list(model.feature_names_in_)

    genres = sorted([f.replace('genre_', '') for f in feature_names if f.startswith('genre_')])
    langs = sorted([f.replace('lang_', '') for f in feature_names if f.startswith('lang_')])

    meta = {'genres': genres, 'languages': langs}
    with open(cache_path, 'w') as f:
        json.dump(meta, f)
    return meta


def build_feature_vector(params, feature_names=None):
    """Build full feature vector from UI input params (all possible features, filtered by build_model_input)"""
    genres = params.get('genres', [])

    numeric_features = {
        'budget': float(params.get('budget', 0)),
        'runtime': float(params.get('runtime', 100)),
        'popularity': float(params.get('popularity', 10)),
        'vote_average': float(params.get('vote_average', 6.0)),
        'vote_count': float(params.get('vote_count', 100)),
        'release_year': float(params.get('release_year', 2020)),
        'release_month': float(params.get('release_month', 6)),
    }

    # Derived features (covers all derived features for both regression and classification)
    numeric_features['budget_runtime_ratio'] = numeric_features['budget'] / (numeric_features['runtime'] + 1)
    numeric_features['budget_per_vote'] = numeric_features['budget'] / (numeric_features['vote_count'] + 1)
    numeric_features['budget_per_minute'] = numeric_features['budget'] / (numeric_features['runtime'] + 1)
    numeric_features['genre_count'] = len(genres)

    # Genre one-hot (all known genres)
    all_known_genres = ["Action", "Adventure", "Animation", "Comedy", "Crime", "Documentary",
                        "Drama", "Family", "Fantasy", "Foreign", "History", "Horror", "Music",
                        "Mystery", "Romance", "Science Fiction", "TV Movie", "Thriller", "War", "Western"]
    genre_dummies = {f'genre_{g}': (1 if g in genres else 0) for g in all_known_genres}

    # Language one-hot (covers all possible language columns)
    all_known_langs = ['en', 'es', 'fr', 'hi', 'it', 'ja', 'ko', 'other', 'ru', 'ta', 'zh']
    lang = params.get('original_language', 'en')
    lang_grouped = lang if lang in ['en', 'fr', 'it', 'ja', 'de', 'es', 'ru', 'hi', 'ko', 'zh', 'ta'] else 'other'
    if lang_grouped not in all_known_langs:
        lang_grouped = 'other'
    lang_dummies = {f'lang_{l}': (1 if l == lang_grouped else 0) for l in all_known_langs}

    # Merge all features
    feature_dict = {**numeric_features, **genre_dummies, **lang_dummies}
    return feature_dict


def build_model_input(params, model, scaler=None):
    """Build model input with exactly the same feature order as during training (returns numpy array)"""
    features = build_feature_vector(params)

    # Get feature names: prefer model, then scaler
    if hasattr(model, 'feature_names_in_'):
        feature_names = list(model.feature_names_in_)
    elif scaler is not None and hasattr(scaler, 'feature_names_in_'):
        feature_names = list(scaler.feature_names_in_)
    else:
        feature_names = list(features.keys())

    # Build numpy array in the feature order required by the model
    values = [float(features.get(k, 0)) for k in feature_names]
    X = np.array([values])

    if scaler is not None:
        X = scaler.transform(X)

    return X


def cmd_regression(params):
    """Regression: predict box office revenue"""
    import joblib

    features = build_feature_vector(params)

    results = {}
    model_configs = [
        ('RandomForest', os.path.join(MODEL_DIR, 'Regression', 'RandomForest', 'model.joblib'), False),
        ('XGBoost', os.path.join(MODEL_DIR, 'Regression', 'GradientBoosting', 'xgboost_model.joblib'), False),
        ('LightGBM', os.path.join(MODEL_DIR, 'Regression', 'GradientBoosting', 'lightgbm_model.joblib'), False),
        ('Linear', os.path.join(MODEL_DIR, 'Regression', 'LinearRegression', 'model.joblib'), True),
    ]

    for name, model_path, needs_scaling in model_configs:
        if not os.path.exists(model_path):
            continue
        model = joblib.load(model_path)

        scaler = None
        if needs_scaling:
            scaler = joblib.load(os.path.join(MODEL_DIR, 'Regression', 'LinearRegression', 'scaler.joblib'))

        X = build_model_input(params, model, scaler)

        pred_log = model.predict(X)[0]
        pred_revenue = np.expm1(pred_log)

        results[name] = {
            'predicted_revenue': round(float(pred_revenue), 2),
            'predicted_revenue_display': f"${pred_revenue:,.0f}",
            'log_prediction': round(float(pred_log), 4),
        }

    if not results:
        return {'error': 'No regression models found. Train them first.'}

    return results


def cmd_classify_binary(params):
    """Binary classification: predict if movie breaks even"""
    import joblib

    features = build_feature_vector(params)

    results = {}
    model_configs = [
        ('XGBoost', os.path.join(MODEL_DIR, 'Classification', 'BinarySuccess', 'xgboost_model.joblib'), False),
        ('LightGBM', os.path.join(MODEL_DIR, 'Classification', 'BinarySuccess', 'lightgbm_model.joblib'), False),
        ('RandomForest', os.path.join(MODEL_DIR, 'Classification', 'BinarySuccess', 'randomforest_model.joblib'), False),
        ('LogisticRegression', os.path.join(MODEL_DIR, 'Classification', 'BinarySuccess', 'logisticregression_model.joblib'), True),
    ]

    for name, model_path, needs_scaling in model_configs:
        if not os.path.exists(model_path):
            continue
        model = joblib.load(model_path)

        scaler = None
        if needs_scaling:
            scaler = joblib.load(os.path.join(MODEL_DIR, 'Classification', 'BinarySuccess', 'scaler.joblib'))

        X = build_model_input(params, model, scaler)

        pred = model.predict(X)[0]
        proba = model.predict_proba(X)[0]

        results[name] = {
            'prediction': 'Success' if pred == 1 else 'Flop',
            'success_probability': round(float(proba[1]) * 100, 2),
            'flop_probability': round(float(proba[0]) * 100, 2),
        }

    if not results:
        return {'error': 'No classification models found. Train them first.'}

    return results


def cmd_classify_rating(params):
    """Multi-class classification: predict rating tier"""
    import joblib

    le_path = os.path.join(MODEL_DIR, 'Classification', 'MultiClassRating', 'label_encoder.joblib')
    if not os.path.exists(le_path):
        return {'error': 'Label encoder not found. Train classification models first.'}

    features = build_feature_vector(params)
    le = joblib.load(le_path)

    results = {}
    model_configs = [
        ('XGBoost', os.path.join(MODEL_DIR, 'Classification', 'MultiClassRating', 'xgboost_model.joblib'), False),
        ('LightGBM', os.path.join(MODEL_DIR, 'Classification', 'MultiClassRating', 'lightgbm_model.joblib'), False),
        ('RandomForest', os.path.join(MODEL_DIR, 'Classification', 'MultiClassRating', 'randomforest_model.joblib'), False),
        ('LogisticRegression', os.path.join(MODEL_DIR, 'Classification', 'MultiClassRating', 'logisticregression_model.joblib'), True),
    ]

    for name, model_path, needs_scaling in model_configs:
        if not os.path.exists(model_path):
            continue
        model = joblib.load(model_path)

        scaler = None
        if needs_scaling:
            scaler = joblib.load(os.path.join(MODEL_DIR, 'Classification', 'MultiClassRating', 'scaler.joblib'))

        X = build_model_input(params, model, scaler)

        pred = model.predict(X)[0]
        label = le.inverse_transform([pred])[0]
        proba = model.predict_proba(X)[0]

        results[name] = {
            'prediction': label,
            'probabilities': {le.inverse_transform([i])[0]: round(float(p) * 100, 2) for i, p in enumerate(proba)},
        }

    if not results:
        return {'error': 'No classification models found. Train them first.'}

    return results


def cmd_cluster_movie(params):
    """Movie clustering: assign movie to a cluster"""
    import joblib

    kmeans_path = os.path.join(MODEL_DIR, 'Clustering', 'MovieClustering', 'kmeans_model.joblib')
    scaler_path = os.path.join(MODEL_DIR, 'Clustering', 'MovieClustering', 'scaler.joblib')
    profiles_path = os.path.join(MODEL_DIR, 'Clustering', 'MovieClustering', 'cluster_profiles.csv')
    for p in [kmeans_path, scaler_path, profiles_path]:
        if not os.path.exists(p):
            return {'error': 'Clustering model not found. Train it first.'}

    features = build_feature_vector(params)

    kmeans = joblib.load(kmeans_path)
    scaler = joblib.load(scaler_path)

    X = build_model_input(params, kmeans, scaler)
    cluster = kmeans.predict(X)[0]

    profiles = pd.read_csv(profiles_path)
    profile = profiles.iloc[cluster].to_dict() if cluster < len(profiles) else {}

    return {
        'cluster': int(cluster),
        'profile': {k: round(v, 2) if isinstance(v, float) else v for k, v in profile.items()},
    }


def cmd_cluster_info():
    """Get cluster profile info"""
    movie_profiles_path = os.path.join(MODEL_DIR, 'Clustering', 'MovieClustering', 'cluster_profiles.csv')
    if not os.path.exists(movie_profiles_path):
        return {'error': 'Clustering model not found. Train it first.'}
    profiles = pd.read_csv(movie_profiles_path)
    user_profiles_path = os.path.join(MODEL_DIR, 'Clustering', 'UserClustering', 'user_cluster_profiles.csv')
    user_profiles = pd.read_csv(user_profiles_path) if os.path.exists(user_profiles_path) else pd.DataFrame()

    return {
        'movie_clusters': profiles.to_dict(orient='records'),
        'user_clusters': user_profiles.to_dict(orient='records') if not user_profiles.empty else [],
        'movie_cluster_count': len(profiles),
        'user_cluster_count': len(user_profiles),
    }


def cmd_recommend(params):
    """Recommend movies"""
    import joblib

    user_id = int(params.get('user_id', 1))
    top_k = int(params.get('top_k', 10))
    method = params.get('method', 'matrix_factorization')

    model_map = {
        'user_based': os.path.join(MODEL_DIR, 'Bonus', 'UserBasedCF', 'user_based_cf_model.joblib'),
        'item_based': os.path.join(MODEL_DIR, 'Bonus', 'ItemBasedCF', 'item_based_cf_model.joblib'),
        'matrix_factorization': os.path.join(MODEL_DIR, 'Bonus', 'MatrixFactorization', 'mf_svd_model.joblib'),
    }

    model_path = model_map.get(method, model_map['matrix_factorization'])
    if not os.path.exists(model_path):
        return {'error': f'Model not found: {model_path}'}

    model = joblib.load(model_path)
    movie_ids = model.recommend(user_id, top_k=top_k)

    # Get movie titles
    movies = pd.read_csv(os.path.join(DATA_DIR, 'movies_metadata.csv'), low_memory=False)
    links = pd.read_csv(os.path.join(DATA_DIR, 'links_small.csv'))
    movies['id'] = pd.to_numeric(movies['id'], errors='coerce')
    merged = links.merge(movies[['id', 'title', 'vote_average', 'genres']], left_on='tmdbId', right_on='id', how='left')

    title_map = dict(zip(merged['movieId'], merged['title']))
    rating_map = dict(zip(merged['movieId'], merged['vote_average']))

    recommendations = []
    for mid in (movie_ids or []):
        title = title_map.get(mid, f'Movie #{mid}')
        rating = rating_map.get(mid)
        rec = {'movie_id': mid, 'title': title}
        if rating and not pd.isna(rating):
            rec['vote_average'] = round(float(rating), 1)
        recommendations.append(rec)

    # Predict rating
    pred_rating = None
    try:
        pred_rating = model.predict_rating(user_id, movie_ids[0] if movie_ids else 1)
        if pred_rating is not None:
            pred_rating = round(float(pred_rating), 2)
    except:
        pass

    return {
        'user_id': user_id,
        'method': method,
        'recommendations': recommendations,
        'top_predicted_rating': pred_rating,
    }


def cmd_recommend_users():
    """Get available user list"""
    ratings = pd.read_csv(os.path.join(DATA_DIR, 'ratings_small.csv'))
    user_stats = ratings.groupby('userId').agg({
        'rating': ['count', 'mean'],
        'movieId': 'nunique'
    }).reset_index()
    user_stats.columns = ['user_id', 'rating_count', 'avg_rating', 'unique_movies']
    user_stats = user_stats.sort_values('rating_count', ascending=False)
    return {'users': user_stats.to_dict(orient='records')}


def cmd_model_info():
    """Get model overview info"""
    info = {
        'regression': {
            'available': os.path.exists(os.path.join(MODEL_DIR, 'Regression', 'regression_results.csv')),
            'models': [],
        },
        'classification_binary': {
            'available': os.path.exists(os.path.join(MODEL_DIR, 'Classification', 'BinarySuccess', 'binary_results.csv')),
        },
        'classification_rating': {
            'available': os.path.exists(os.path.join(MODEL_DIR, 'Classification', 'MultiClassRating', 'multiclass_results.csv')),
        },
        'clustering': {
            'available': os.path.exists(os.path.join(MODEL_DIR, 'Clustering', 'MovieClustering', 'kmeans_model.joblib')),
        },
        'recommendation': {
            'available': os.path.exists(os.path.join(MODEL_DIR, 'Bonus', 'MatrixFactorization', 'mf_svd_model.joblib')),
        },
    }

    # Load regression model results
    reg_csv = os.path.join(MODEL_DIR, 'Regression', 'regression_results.csv')
    if os.path.exists(reg_csv):
        info['regression']['models'] = pd.read_csv(reg_csv).to_dict(orient='records')

    # Load cluster profiles
    cluster_csv = os.path.join(MODEL_DIR, 'Clustering', 'MovieClustering', 'cluster_profiles.csv')
    if os.path.exists(cluster_csv):
        info['clustering']['profiles'] = pd.read_csv(cluster_csv).to_dict(orient='records')

    # Get available genres and languages
    info['genres'] = get_all_genres()
    info['languages'] = get_all_languages()

    return info


def _dl_dir(sub):
    return os.path.join(MODEL_DIR, 'DeepLearning', sub)


def cmd_dl_nlp(params):
    nlp_dir = _dl_dir('NLP')
    config_path = os.path.join(nlp_dir, 'model_config.json')
    model_path = os.path.join(nlp_dir, 'genre_lstm.pt')
    vocab_path = os.path.join(nlp_dir, 'vocab.json')
    for p in [config_path, model_path, vocab_path]:
        if not os.path.exists(p):
            return {'error': f'NLP model not found. Run deep_learning.py first.'}

    with open(config_path) as f:
        cfg = json.load(f)
    with open(vocab_path) as f:
        vocab = json.load(f)

    model = _GenreLSTM(cfg['vocab_size'], cfg['embed_dim'], cfg['hidden_dim'], cfg['num_genres'], cfg['num_sentiments'])
    model.load_state_dict(torch.load(model_path, map_location=_DL_DEVICE, weights_only=True))
    model.eval()

    text = params.get('text', '')
    tokens = _re.findall(r'\b\w+\b', text.lower())
    ids = [vocab.get(t, 1) for t in tokens]
    max_len = cfg['max_seq_len']
    ids = ids[:max_len] + [0] * max(0, max_len - len(ids))
    x = torch.tensor([ids], dtype=torch.long)

    with torch.no_grad():
        genre_probs, sent_logits = model(x)
    genre_probs = genre_probs[0].tolist()
    sent_probs = torch.softmax(sent_logits[0], dim=0).tolist()

    genre_names = cfg['genre_names']
    sent_names = cfg['sentiment_names']
    genres = sorted([{'genre': genre_names[i], 'probability': round(p, 4)} for i, p in enumerate(genre_probs) if p > 0.15], key=lambda x: -x['probability'])
    sentiment = {
        'label': sent_names[int(np.argmax(sent_probs))],
        'confidence': round(float(max(sent_probs)), 4),
        'scores': {sent_names[i]: round(p, 4) for i, p in enumerate(sent_probs)},
    }
    return {'genres': genres, 'sentiment': sentiment, 'word_count': len(tokens)}


def cmd_dl_anomaly(params):
    import joblib
    ae_dir = _dl_dir('Autoencoder')
    config_path = os.path.join(ae_dir, 'model_config.json')
    model_path = os.path.join(ae_dir, 'autoencoder.pt')
    scaler_path = os.path.join(ae_dir, 'scaler.joblib')
    for p in [config_path, model_path, scaler_path]:
        if not os.path.exists(p):
            return {'error': 'Autoencoder model not found. Run deep_learning.py first.'}

    with open(config_path) as f:
        cfg = json.load(f)
    scaler = joblib.load(scaler_path)
    model = _MovieAutoencoder(input_dim=cfg['input_dim'], latent_dim=cfg['latent_dim'])
    model.load_state_dict(torch.load(model_path, map_location=_DL_DEVICE, weights_only=True))
    model.eval()

    features = build_feature_vector(params)
    feature_names = cfg['feature_names']
    values = np.array([[float(features.get(k, 0)) for k in feature_names]])
    X = scaler.transform(values).astype(np.float32)
    x_tensor = torch.tensor(X)

    with torch.no_grad():
        recon, _ = model(x_tensor)
    mse = float(((recon - x_tensor) ** 2).mean().item())
    threshold = cfg['threshold']
    mean_err = cfg['mean_error']
    std_err = cfg['std_error']
    percentile = round(min(100, max(0, (1.0 - mse / (threshold + 0.001)) * 100)), 1)

    return {
        'reconstruction_error': round(mse, 6),
        'is_anomaly': mse > threshold,
        'threshold': threshold,
        'percentile_rank': percentile,
        'status': 'ANOMALOUS' if mse > threshold else 'NORMAL',
    }


def cmd_dl_ncf_recommend(params):
    ncf_dir = _dl_dir('NCF')
    config_path = os.path.join(ncf_dir, 'model_config.json')
    model_path = os.path.join(ncf_dir, 'ncf_model.pt')
    for p in [config_path, model_path]:
        if not os.path.exists(p):
            return {'error': 'NCF model not found. Run deep_learning.py first.'}

    with open(config_path) as f:
        cfg = json.load(f)

    user_map = {int(k): v for k, v in cfg['user_map'].items()}
    inv_movie_map = {int(k): v for k, v in cfg['inv_movie_map'].items()}

    user_id = int(params.get('user_id', 1))
    top_k = int(params.get('top_k', 10))

    if user_id not in user_map:
        return {'error': f'User {user_id} not found'}

    model = _NCF(cfg['n_users'], cfg['n_movies'], cfg['embed_dim'])
    model.load_state_dict(torch.load(model_path, map_location=_DL_DEVICE, weights_only=True))
    model.eval()

    u_idx = user_map[user_id]
    all_movies = list(range(cfg['n_movies']))
    u_tensor = torch.tensor([u_idx] * len(all_movies))
    m_tensor = torch.tensor(all_movies)

    with torch.no_grad():
        scores = torch.sigmoid(model(u_tensor, m_tensor)).numpy()

    top_indices = np.argsort(scores)[::-1][:top_k]
    min_r, max_r = cfg['min_rating'], cfg['max_rating']

    movies = pd.read_csv(os.path.join(DATA_DIR, 'movies_metadata.csv'), low_memory=False)
    links = pd.read_csv(os.path.join(DATA_DIR, 'links_small.csv'))
    movies['id'] = pd.to_numeric(movies['id'], errors='coerce')
    merged = links.merge(movies[['id', 'title', 'vote_average']], left_on='tmdbId', right_on='id', how='left')
    title_map = dict(zip(merged['movieId'], merged['title']))
    rating_map = dict(zip(merged['movieId'], merged['vote_average']))

    recommendations = []
    for idx in top_indices:
        mid = inv_movie_map[int(idx)]
        pred_r = float(scores[idx] * (max_r - min_r) + min_r)
        rec = {'movie_id': mid, 'title': title_map.get(mid, f'Movie #{mid}'), 'predicted_rating': round(pred_r, 2)}
        r = rating_map.get(mid)
        if r and not pd.isna(r):
            rec['vote_average'] = round(float(r), 1)
        recommendations.append(rec)

    return {'user_id': user_id, 'method': 'ncf', 'recommendations': recommendations,
            'top_predicted_rating': recommendations[0]['predicted_rating'] if recommendations else None}


def cmd_dl_ncf_users():
    ncf_dir = _dl_dir('NCF')
    config_path = os.path.join(ncf_dir, 'model_config.json')
    if not os.path.exists(config_path):
        return {'error': 'NCF model not found'}
    ratings = pd.read_csv(os.path.join(DATA_DIR, 'ratings_small.csv'))
    user_stats = ratings.groupby('userId').agg({'rating': ['count', 'mean']}).reset_index()
    user_stats.columns = ['user_id', 'rating_count', 'avg_rating']
    user_stats = user_stats.sort_values('rating_count', ascending=False)
    return {'users': user_stats.to_dict(orient='records')}


def cmd_dl_model_info():
    info = {}
    nlp_dir = _dl_dir('NLP')
    nlp_config = os.path.join(nlp_dir, 'model_config.json')
    info['nlp'] = {'available': os.path.exists(nlp_config)}
    if os.path.exists(nlp_config):
        with open(nlp_config) as f:
            cfg = json.load(f)
        info['nlp'].update({'vocab_size': cfg['vocab_size'], 'genres': cfg['genre_names'], 'max_seq_len': cfg['max_seq_len']})

    ae_dir = _dl_dir('Autoencoder')
    ae_config = os.path.join(ae_dir, 'model_config.json')
    info['autoencoder'] = {'available': os.path.exists(ae_config)}
    if os.path.exists(ae_config):
        with open(ae_config) as f:
            cfg = json.load(f)
        info['autoencoder'].update({'input_dim': cfg['input_dim'], 'latent_dim': cfg['latent_dim'],
                                     'threshold': cfg['threshold'], 'anomaly_count': cfg.get('anomaly_count', 0)})

    ncf_dir = _dl_dir('NCF')
    ncf_config = os.path.join(ncf_dir, 'model_config.json')
    info['ncf'] = {'available': os.path.exists(ncf_config)}
    if os.path.exists(ncf_config):
        with open(ncf_config) as f:
            cfg = json.load(f)
        info['ncf'].update({'n_users': cfg['n_users'], 'n_movies': cfg['n_movies'], 'embed_dim': cfg['embed_dim']})

    return info


# ---- Fusion Model Commands ----

def cmd_fusion_rf(params):
    fusion_dir = _dl_dir('FusionRF')
    model_path = os.path.join(fusion_dir, 'rf_model.joblib')
    tfidf_path = os.path.join(fusion_dir, 'tfidf_vectorizer.joblib')
    svd_path = os.path.join(fusion_dir, 'svd.joblib')
    scaler_path = os.path.join(fusion_dir, 'scaler.joblib')
    config_path = os.path.join(fusion_dir, 'model_config.json')
    for p in [model_path, tfidf_path, svd_path, scaler_path, config_path]:
        if not os.path.exists(p):
            return {'error': 'Fusion RF model not found. Train it first.'}

    import joblib
    model = joblib.load(model_path)
    tfidf = joblib.load(tfidf_path)
    svd = joblib.load(svd_path)
    scaler = joblib.load(scaler_path)
    with open(config_path) as f:
        cfg = json.load(f)

    overview = params.get('overview', '')
    if not overview:
        return {'error': 'Please provide a movie overview (text).'}

    # Text features
    X_text = tfidf.transform([overview])
    X_text_reduced = svd.transform(X_text)

    # Numerical features
    feat_dict = build_feature_vector(params)
    num_features = cfg['numerical_features']
    X_num = np.array([[feat_dict.get(f, 0) for f in num_features]], dtype=np.float32)
    X_num_scaled = scaler.transform(X_num)

    # Combine and predict
    X_combined = np.hstack([X_text_reduced, X_num_scaled])
    pred_log = model.predict(X_combined)[0]
    pred_revenue = float(np.expm1(pred_log))

    return {
        'predicted_revenue': round(pred_revenue, 2),
        'predicted_revenue_display': f"${pred_revenue:,.0f}",
        'log_prediction': round(float(pred_log), 4),
        'model': 'Fusion RF (TF-IDF + Numerical)',
    }


def cmd_fusion_xgb(params):
    fusion_dir = _dl_dir('FusionXGB')
    model_path = os.path.join(fusion_dir, 'xgb_model.joblib')
    tfidf_path = os.path.join(fusion_dir, 'tfidf_vectorizer.joblib')
    svd_path = os.path.join(fusion_dir, 'svd.joblib')
    scaler_path = os.path.join(fusion_dir, 'scaler.joblib')
    scaler_rolling_path = os.path.join(fusion_dir, 'scaler_rolling.joblib')
    lookup_path = os.path.join(fusion_dir, 'rolling_lookup.json')
    config_path = os.path.join(fusion_dir, 'model_config.json')
    for p in [model_path, tfidf_path, svd_path, scaler_path, scaler_rolling_path, lookup_path, config_path]:
        if not os.path.exists(p):
            return {'error': 'Fusion XGB model not found. Train it first.'}

    import joblib
    model = joblib.load(model_path)
    tfidf = joblib.load(tfidf_path)
    svd = joblib.load(svd_path)
    scaler = joblib.load(scaler_path)
    scaler_rolling = joblib.load(scaler_rolling_path)
    with open(lookup_path) as f:
        rolling_lookup = json.load(f)
    with open(config_path) as f:
        cfg = json.load(f)

    overview = params.get('overview', '')
    if not overview:
        return {'error': 'Please provide a movie overview (text).'}

    # Text features
    X_text = tfidf.transform([overview])
    X_text_reduced = svd.transform(X_text)

    # Numerical features
    feat_dict = build_feature_vector(params)
    num_features = cfg['numerical_features']
    X_num = np.array([[feat_dict.get(f, 0) for f in num_features]], dtype=np.float32)
    X_num_scaled = scaler.transform(X_num)

    # Rolling features
    genres = params.get('genres', [])
    primary_genre = genres[0] if genres else 'Drama'
    release_year = int(params.get('release_year', 2020))
    rolling = _lookup_rolling(rolling_lookup, primary_genre, release_year)
    rolling_features = cfg['rolling_features']
    X_rolling = np.array([[rolling.get(f, 0) for f in rolling_features]], dtype=np.float32)
    X_rolling_scaled = scaler_rolling.transform(X_rolling)

    # Combine and predict
    X_combined = np.hstack([X_text_reduced, X_num_scaled, X_rolling_scaled])
    pred_log = model.predict(X_combined)[0]
    pred_revenue = float(np.expm1(pred_log))

    return {
        'predicted_revenue': round(pred_revenue, 2),
        'predicted_revenue_display': f"${pred_revenue:,.0f}",
        'log_prediction': round(float(pred_log), 4),
        'model': 'Fusion XGB Rolling15',
        'rolling_features_used': {f: round(rolling.get(f, 0), 2) for f in rolling_features},
    }


def _lookup_rolling(lookup, genre, year):
    key = f"{genre}_{year}"
    if key in lookup:
        return lookup[key]
    for fallback in range(year - 1, year - 20, -1):
        key = f"{genre}_{fallback}"
        if key in lookup:
            return lookup[key]
    return {'rolling_avg_revenue': 5e7, 'rolling_avg_rating': 6.0, 'rolling_avg_budget': 3e7, 'rolling_movie_count': 100, 'rolling_median_revenue': 3e7}


# ---- Content-Based Recommendation Commands ----

def cmd_recommend_content(params):
    import joblib
    from sklearn.metrics.pairwise import cosine_similarity
    import scipy.sparse as sp

    cb_dir = _dl_dir('ContentBased')
    config_path = os.path.join(cb_dir, 'model_config.json')
    if not os.path.exists(config_path):
        return {'error': 'Content-based model not found. Train it first.'}

    tfidf = joblib.load(os.path.join(cb_dir, 'tfidf_vectorizer.joblib'))
    X = sp.load_npz(os.path.join(cb_dir, 'movie_features.npz'))
    with open(os.path.join(cb_dir, 'movie_index.json'), encoding='utf-8') as f:
        movie_index = json.load(f)

    title = params.get('title', '').strip().lower()
    top_k = int(params.get('top_k', 10))
    if not title:
        return {'error': 'Please provide a movie title.'}

    # Fuzzy match title
    best_idx = -1
    best_score = 0
    for i, m in enumerate(movie_index):
        t = m['title'].lower()
        if t == title:
            best_idx = i
            break
        score = 0
        for word in title.split():
            if word in t:
                score += 1
        if score > best_score:
            best_score = score
            best_idx = i

    if best_idx < 0:
        return {'error': f'Movie "{params.get("title", "")}" not found.'}

    sims = cosine_similarity(X[best_idx], X).flatten()
    top_indices = np.argsort(sims)[::-1][1:top_k + 1]

    recommendations = []
    for idx in top_indices:
        m = movie_index[int(idx)]
        recommendations.append({
            'title': m['title'],
            'similarity': round(float(sims[idx]), 4),
            'genres': m.get('genres', ''),
            'vote_average': m.get('vote_average', 0),
        })

    return {
        'query_movie': movie_index[best_idx]['title'],
        'recommendations': recommendations,
    }


def cmd_recommend_content_search(params):
    import joblib
    from sklearn.metrics.pairwise import cosine_similarity
    import scipy.sparse as sp

    cb_dir = _dl_dir('ContentBased')
    config_path = os.path.join(cb_dir, 'model_config.json')
    if not os.path.exists(config_path):
        return {'error': 'Content-based model not found. Train it first.'}

    tfidf = joblib.load(os.path.join(cb_dir, 'tfidf_vectorizer.joblib'))
    X = sp.load_npz(os.path.join(cb_dir, 'movie_features.npz'))
    with open(os.path.join(cb_dir, 'movie_index.json'), encoding='utf-8') as f:
        movie_index = json.load(f)

    text = params.get('text', '').strip()
    top_k = int(params.get('top_k', 10))
    if not text:
        return {'error': 'Please provide search text.'}

    query_vec = tfidf.transform([text])
    sims = cosine_similarity(query_vec, X).flatten()
    top_indices = np.argsort(sims)[::-1][:top_k]

    recommendations = []
    for idx in top_indices:
        m = movie_index[int(idx)]
        recommendations.append({
            'title': m['title'],
            'similarity': round(float(sims[idx]), 4),
            'genres': m.get('genres', ''),
            'vote_average': m.get('vote_average', 0),
        })

    return {'recommendations': recommendations}


# ---- Stacking Ensemble Command ----

def cmd_fusion_stacking(params):
    import joblib
    stack_dir = _dl_dir('Stacking')
    config_path = os.path.join(stack_dir, 'model_config.json')
    if not os.path.exists(config_path):
        return {'error': 'Stacking model not found. Train it first.'}

    meta = joblib.load(os.path.join(stack_dir, 'meta_learner.joblib'))
    rf_base = joblib.load(os.path.join(stack_dir, 'rf_base.joblib'))
    xgb_base = joblib.load(os.path.join(stack_dir, 'xgb_base.joblib'))
    fusion_rf_base = joblib.load(os.path.join(stack_dir, 'fusion_rf_base.joblib'))
    fusion_xgb_base = joblib.load(os.path.join(stack_dir, 'fusion_xgb_base.joblib'))
    tfidf = joblib.load(os.path.join(stack_dir, 'tfidf_vectorizer.joblib'))
    svd = joblib.load(os.path.join(stack_dir, 'svd.joblib'))
    scaler_num = joblib.load(os.path.join(stack_dir, 'scaler_num.joblib'))
    scaler_roll = joblib.load(os.path.join(stack_dir, 'scaler_rolling.joblib'))
    ml_scaler = joblib.load(os.path.join(stack_dir, 'ml_scaler.joblib'))
    with open(config_path) as f:
        cfg = json.load(f)

    overview = params.get('overview', '')
    if not overview:
        return {'error': 'Please provide a movie overview (text).'}

    # Text features
    X_text = tfidf.transform([overview])
    X_text_reduced = svd.transform(X_text)

    # Numerical features
    feat_dict = build_feature_vector(params)
    num_features = cfg['numerical_features']
    X_num = np.array([[feat_dict.get(f, 0) for f in num_features]], dtype=np.float32)

    X_num_scaled = scaler_num.transform(X_num)
    X_num_ml_scaled = ml_scaler.transform(X_num)

    # Rolling features (for Fusion XGB)
    genres = params.get('genres', [])
    primary_genre = genres[0] if genres else 'Drama'
    release_year = int(params.get('release_year', 2020))
    rolling_lookup_path = os.path.join(_dl_dir('FusionXGB'), 'rolling_lookup.json')
    rolling = {'rolling_avg_revenue': 5e7, 'rolling_avg_rating': 6.0, 'rolling_avg_budget': 3e7, 'rolling_movie_count': 100, 'rolling_median_revenue': 3e7}
    if os.path.exists(rolling_lookup_path):
        with open(rolling_lookup_path) as f:
            rolling_lookup = json.load(f)
        rolling = _lookup_rolling(rolling_lookup, primary_genre, release_year)
    rolling_features = cfg['rolling_features']
    X_rolling = np.array([[rolling.get(f, 0) for f in rolling_features]], dtype=np.float32)
    X_rolling_scaled = scaler_roll.transform(X_rolling)

    # Fusion features
    X_fusion = np.hstack([X_text_reduced, X_num_scaled])
    X_fusion_rolling = np.hstack([X_text_reduced, X_num_scaled, X_rolling_scaled])

    # Base model predictions
    pred_rf = float(rf_base.predict(X_num_ml_scaled)[0])
    pred_xgb = float(xgb_base.predict(X_num_ml_scaled)[0])
    pred_frf = float(fusion_rf_base.predict(X_fusion)[0])
    pred_fxgb = float(fusion_xgb_base.predict(X_fusion_rolling)[0])

    # Meta-learner
    base_preds = np.array([[pred_rf, pred_xgb, pred_frf, pred_fxgb]])
    pred_stacking = float(meta.predict(base_preds)[0])
    pred_revenue = float(np.expm1(pred_stacking))

    base_details = {}
    for name, pred in [('ML_RF', pred_rf), ('ML_XGB', pred_xgb), ('Fusion_RF', pred_frf), ('Fusion_XGB', pred_fxgb)]:
        rev = float(np.expm1(pred))
        base_details[name] = {'log_prediction': round(pred, 4), 'predicted_revenue_display': f"${rev:,.0f}"}

    return {
        'predicted_revenue': round(pred_revenue, 2),
        'predicted_revenue_display': f"${pred_revenue:,.0f}",
        'log_prediction': round(pred_stacking, 4),
        'model': 'Stacking Ensemble (4-model Ridge meta-learner)',
        'base_predictions': base_details,
    }


# ---- Time Series Commands ----

def cmd_timeseries_forecast(params):
    ts_dir = _dl_dir('TimeSeries')
    config_path = os.path.join(ts_dir, 'model_config.json')
    if not os.path.exists(config_path):
        return {'error': 'Time series model not found. Train it first.'}

    with open(config_path) as f:
        cfg = json.load(f)

    yearly = pd.read_csv(os.path.join(ts_dir, 'yearly_data.csv'))

    metric = params.get('metric', 'total_revenue')
    if metric not in ['total_revenue', 'movie_count', 'avg_rating', 'avg_budget', 'avg_revenue']:
        metric = 'total_revenue'

    target_year = params.get('year')
    data = yearly[['release_year', metric]].rename(columns={'release_year': 'year', metric: 'value'})
    data = data.sort_values('year')
    last_year = int(data['year'].max())

    non_negative = metric in ('total_revenue', 'movie_count', 'avg_budget', 'avg_revenue')

    result = {
        'metric': metric,
        'winner': cfg['winner'],
        'historical': [{'year': int(r['year']), 'value': round(float(r['value']), 2)} for _, r in data.iterrows()],
    }

    if target_year is not None:
        target_year = int(target_year)
        if target_year <= last_year:
            row = data[data['year'] == target_year]
            if not row.empty:
                result['prediction'] = {'year': target_year, 'value': round(float(row['value'].values[0]), 2), 'source': 'historical'}
            else:
                result['prediction'] = {'year': target_year, 'value': None, 'source': 'no_data'}
        else:
            steps_ahead = target_year - last_year
            predictions = {}
            try:
                import joblib
                sarimax_path = os.path.join(ts_dir, 'sarimax_fitted.joblib')
                if os.path.exists(sarimax_path):
                    fitted_models = joblib.load(sarimax_path)
                    if metric in fitted_models:
                        fc = fitted_models[metric].forecast(steps=steps_ahead)
                        val = float(fc[-1])
                        if non_negative and val < 0:
                            val = 0.0
                        predictions['SARIMAX'] = round(val, 2)
            except Exception:
                pass
            try:
                import joblib
                prophet_path = os.path.join(ts_dir, 'prophet_models.joblib')
                if os.path.exists(prophet_path):
                    prophet_models = joblib.load(prophet_path)
                    if metric in prophet_models:
                        future_df = pd.DataFrame({'ds': list(range(last_year + 1, target_year + 1))})
                        fc = prophet_models[metric].predict(future_df)
                        val = float(fc['yhat'].values[-1])
                        if non_negative and val < 0:
                            val = 0.0
                        predictions['Prophet'] = round(val, 2)
            except Exception:
                pass

            if not predictions:
                return {'error': f'No trained model files found for forecasting. Please retrain the time series model.'}

            winner = cfg.get('metrics_winners', {}).get(metric, cfg.get('winner', 'SARIMAX'))
            best_value = predictions.get(winner)
            if best_value is None:
                best_value = list(predictions.values())[0] if predictions else None
                winner = list(predictions.keys())[0] if predictions else winner

            result['prediction'] = {
                'year': target_year,
                'models': predictions,
                'best_model': winner,
                'best_value': best_value,
                'source': 'forecast',
                'steps_ahead': steps_ahead,
            }

    return result


def cmd_timeseries_info(params):
    ts_dir = _dl_dir('TimeSeries')
    config_path = os.path.join(ts_dir, 'model_config.json')
    if not os.path.exists(config_path):
        return {'error': 'Time series model not found.'}
    with open(config_path) as f:
        cfg = json.load(f)
    return {
        'available': True,
        'winner': cfg['winner'],
        'metrics_winners': cfg.get('metrics_winners', {}),
        'sarimax_results': cfg.get('sarimax_results', {}),
        'prophet_results': cfg.get('prophet_results', {}),
        'year_range': cfg.get('year_range', []),
        'forecast_image_exists': os.path.exists(os.path.join(ts_dir, 'forecast_comparison.png')),
    }


def main():
    if len(sys.argv) < 2:
        print(json.dumps({'error': 'Usage: predict.py <command> [json_input]'}))
        sys.exit(1)

    command = sys.argv[1]
    print(f"[DEBUG] command={command}, MODEL_DIR={MODEL_DIR}, DATA_DIR={DATA_DIR}", file=sys.stderr)
    print(f"[DEBUG] argv={sys.argv[1:]}", file=sys.stderr)
    params = {}
    if len(sys.argv) >= 3:
        try:
            params = json.loads(sys.argv[2])
        except json.JSONDecodeError:
            params = {}
    else:
        try:
            import select
            if hasattr(select, 'select'):
                ready, _, _ = select.select([sys.stdin], [], [], 2.0)
                if ready:
                    stdin_data = sys.stdin.read().strip()
                    if stdin_data:
                        params = json.loads(stdin_data)
            else:
                import msvcrt
                import time
                deadline = time.time() + 2.0
                buf = []
                while time.time() < deadline:
                    if msvcrt.kbhit():
                        ch = sys.stdin.read(1)
                        if ch:
                            buf.append(ch)
                        else:
                            break
                    else:
                        time.sleep(0.05)
                stdin_data = ''.join(buf).strip()
                if stdin_data:
                    params = json.loads(stdin_data)
        except (json.JSONDecodeError, EOFError, Exception):
            params = {}

    commands = {
        'regression': lambda: cmd_regression(params),
        'classify-binary': lambda: cmd_classify_binary(params),
        'classify-rating': lambda: cmd_classify_rating(params),
        'cluster-movie': lambda: cmd_cluster_movie(params),
        'cluster-info': lambda: cmd_cluster_info(),
        'recommend': lambda: cmd_recommend(params),
        'recommend-users': lambda: cmd_recommend_users(),
        'model-info': lambda: cmd_model_info(),
        'dl-nlp': lambda: cmd_dl_nlp(params),
        'dl-anomaly': lambda: cmd_dl_anomaly(params),
        'dl-ncf-recommend': lambda: cmd_dl_ncf_recommend(params),
        'dl-ncf-users': lambda: cmd_dl_ncf_users(),
        'dl-model-info': lambda: cmd_dl_model_info(),
        'fusion-rf': lambda: cmd_fusion_rf(params),
        'fusion-xgb': lambda: cmd_fusion_xgb(params),
        'recommend-content': lambda: cmd_recommend_content(params),
        'recommend-content-search': lambda: cmd_recommend_content_search(params),
        'fusion-stacking': lambda: cmd_fusion_stacking(params),
        'timeseries-forecast': lambda: cmd_timeseries_forecast(params),
        'timeseries-info': lambda: cmd_timeseries_info(params),
    }

    if command not in commands:
        print(json.dumps({'error': f'Unknown command: {command}'}))
        sys.exit(1)

    try:
        result = commands[command]()
        print(json.dumps({'success': True, 'data': result}, default=str))
    except Exception as e:
        print(json.dumps({'success': False, 'error': str(e)}))
        sys.exit(1)


if __name__ == '__main__':
    main()
