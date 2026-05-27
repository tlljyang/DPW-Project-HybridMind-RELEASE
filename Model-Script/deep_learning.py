#!/usr/bin/env python3
"""
Deep Learning Training Script
NLP Genre+Sentiment (BiLSTM), Autoencoder (Anomaly), Neural Collaborative Filtering
"""

import os
import sys
import json
import re
import numpy as np
import pandas as pd
from collections import Counter

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'Dataset-Modified')
MODEL_DIR = os.path.join(BASE_DIR, 'Models', 'DeepLearning')

os.makedirs(os.path.join(MODEL_DIR, 'NLP'), exist_ok=True)
os.makedirs(os.path.join(MODEL_DIR, 'Autoencoder'), exist_ok=True)
os.makedirs(os.path.join(MODEL_DIR, 'NCF'), exist_ok=True)
os.makedirs(os.path.join(MODEL_DIR, 'FusionRF'), exist_ok=True)
os.makedirs(os.path.join(MODEL_DIR, 'FusionXGB'), exist_ok=True)

device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

# ============================================================
# 1. NLP: Genre Prediction + Sentiment Analysis (BiLSTM)
# ============================================================

ALL_GENRES = ["Action", "Adventure", "Animation", "Comedy", "Crime", "Documentary",
              "Drama", "Family", "Fantasy", "Foreign", "History", "Horror", "Music",
              "Mystery", "Romance", "Science Fiction", "TV Movie", "Thriller", "War", "Western"]
SENTIMENT_NAMES = ["Negative", "Neutral", "Positive"]
MAX_VOCAB = 20000
MAX_SEQ_LEN = 150
EMBED_DIM = 128
HIDDEN_DIM = 128


class TextDataset(Dataset):
    def __init__(self, texts, genre_labels, sentiment_labels, vocab, max_len):
        self.texts = texts
        self.genre_labels = genre_labels
        self.sentiment_labels = sentiment_labels
        self.vocab = vocab
        self.max_len = max_len

    def __len__(self):
        return len(self.texts)

    def _tokenize(self, text):
        tokens = re.findall(r'\b\w+\b', text.lower())
        ids = [self.vocab.get(t, 1) for t in tokens]
        if len(ids) < self.max_len:
            ids += [0] * (self.max_len - len(ids))
        else:
            ids = ids[:self.max_len]
        return ids

    def __getitem__(self, idx):
        ids = self._tokenize(self.texts[idx])
        return (torch.tensor(ids, dtype=torch.long),
                torch.tensor(self.genre_labels[idx], dtype=torch.float),
                torch.tensor(self.sentiment_labels[idx], dtype=torch.long))


class GenreLSTM(nn.Module):
    def __init__(self, vocab_size, embed_dim, hidden_dim, num_genres, num_sentiments):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=0)
        self.lstm = nn.LSTM(embed_dim, hidden_dim, batch_first=True, bidirectional=True)
        self.dropout = nn.Dropout(0.3)
        self.fc_genre = nn.Linear(hidden_dim * 2, num_genres)
        self.fc_sentiment = nn.Linear(hidden_dim * 2, num_sentiments)

    def forward(self, x):
        emb = self.embedding(x)
        lstm_out, _ = self.lstm(emb)
        mask = (x != 0).float().unsqueeze(-1)
        mask_sum = mask.sum(dim=1).clamp(min=1)
        pooled = (lstm_out * mask).sum(dim=1) / mask_sum
        pooled = self.dropout(pooled)
        genre_out = torch.sigmoid(self.fc_genre(pooled))
        sentiment_out = self.fc_sentiment(pooled)
        return genre_out, sentiment_out


def train_nlp():
    print("\n" + "=" * 60)
    print("Training NLP Model (BiLSTM - Genre + Sentiment)")
    print("=" * 60)

    df = pd.read_csv(os.path.join(DATA_DIR, 'movies_metadata.csv'), low_memory=False)
    df = df[df['overview'].notna() & (df['overview'].str.len() > 20)].copy()

    def parse_genres(val):
        try:
            return [d['name'] for d in eval(val)]
        except:
            return []

    df['genre_list'] = df['genres'].apply(parse_genres)
    df = df[df['genre_list'].apply(len) > 0]

    genre_to_idx = {g: i for i, g in enumerate(ALL_GENRES)}
    genre_labels = []
    for genres in df['genre_list']:
        vec = [0.0] * len(ALL_GENRES)
        for g in genres:
            if g in genre_to_idx:
                vec[genre_to_idx[g]] = 1.0
        genre_labels.append(vec)

    def vote_to_sentiment(v):
        try:
            v = float(v)
        except:
            return 1
        if v >= 7.0:
            return 2
        elif v >= 4.0:
            return 1
        return 0

    sentiment_labels = df['vote_average'].apply(vote_to_sentiment).tolist()
    texts = df['overview'].tolist()

    # Build vocab
    word_counts = Counter()
    for t in texts:
        word_counts.update(re.findall(r'\b\w+\b', t.lower()))
    vocab = {'<PAD>': 0, '<UNK>': 1}
    for word, _ in word_counts.most_common(MAX_VOCAB - 2):
        vocab[word] = len(vocab)

    # Split
    n = len(texts)
    indices = np.random.permutation(n)
    split = int(n * 0.8)
    train_idx, test_idx = indices[:split], indices[split:]

    train_ds = TextDataset(
        [texts[i] for i in train_idx],
        [genre_labels[i] for i in train_idx],
        [sentiment_labels[i] for i in train_idx],
        vocab, MAX_SEQ_LEN)
    test_ds = TextDataset(
        [texts[i] for i in test_idx],
        [genre_labels[i] for i in test_idx],
        [sentiment_labels[i] for i in test_idx],
        vocab, MAX_SEQ_LEN)

    train_loader = DataLoader(train_ds, batch_size=64, shuffle=True)
    test_loader = DataLoader(test_ds, batch_size=128)

    model = GenreLSTM(len(vocab), EMBED_DIM, HIDDEN_DIM, len(ALL_GENRES), 3).to(device)
    optimizer = optim.Adam(model.parameters(), lr=0.001)
    bce = nn.BCELoss()
    ce = nn.CrossEntropyLoss()

    best_loss = float('inf')
    patience = 0
    for epoch in range(15):
        model.train()
        total_loss = 0
        for batch in train_loader:
            x, y_genre, y_sent = [b.to(device) for b in batch]
            pred_genre, pred_sent = model(x)
            loss = bce(pred_genre, y_genre) + 0.3 * ce(pred_sent, y_sent)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total_loss += loss.item()

        avg_loss = total_loss / len(train_loader)
        print(f"  Epoch {epoch+1}/15  loss={avg_loss:.4f}")

        if avg_loss < best_loss:
            best_loss = avg_loss
            patience = 0
            torch.save(model.state_dict(), os.path.join(MODEL_DIR, 'NLP', 'genre_lstm.pt'))
        else:
            patience += 1
            if patience >= 3:
                print(f"  Early stopping at epoch {epoch+1}")
                break

    # Evaluate
    model.load_state_dict(torch.load(os.path.join(MODEL_DIR, 'NLP', 'genre_lstm.pt'), weights_only=True))
    model.eval()
    genre_correct = 0
    sent_correct = 0
    total = 0
    with torch.no_grad():
        for batch in test_loader:
            x, y_genre, y_sent = [b.to(device) for b in batch]
            pg, ps = model(x)
            genre_correct += ((pg > 0.5).float() == y_genre).float().mean().item()
            sent_correct += (ps.argmax(1) == y_sent).float().sum().item()
            total += len(y_sent)

    genre_acc = genre_correct / len(test_loader) * 100
    sent_acc = sent_correct / total * 100
    print(f"  Genre accuracy (subset): {genre_acc:.1f}%  Sentiment accuracy: {sent_acc:.1f}%")

    # Save artifacts
    with open(os.path.join(MODEL_DIR, 'NLP', 'vocab.json'), 'w') as f:
        json.dump(vocab, f)
    config = {
        'vocab_size': len(vocab), 'embed_dim': EMBED_DIM, 'hidden_dim': HIDDEN_DIM,
        'num_genres': len(ALL_GENRES), 'num_sentiments': 3, 'max_seq_len': MAX_SEQ_LEN,
        'genre_names': ALL_GENRES, 'sentiment_names': SENTIMENT_NAMES,
    }
    with open(os.path.join(MODEL_DIR, 'NLP', 'model_config.json'), 'w') as f:
        json.dump(config, f, indent=2)

    results = pd.DataFrame([{'genre_subset_acc': round(genre_acc, 2), 'sentiment_acc': round(sent_acc, 2)}])
    results.to_csv(os.path.join(MODEL_DIR, 'NLP', 'nlp_results.csv'), index=False)
    print("  NLP model saved.")


# ============================================================
# 2. Autoencoder: Anomaly Detection
# ============================================================

class MovieAutoencoder(nn.Module):
    def __init__(self, input_dim=41, latent_dim=8):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, 32), nn.ReLU(),
            nn.Linear(32, 16), nn.ReLU(),
            nn.Linear(16, latent_dim),
        )
        self.decoder = nn.Sequential(
            nn.Linear(latent_dim, 16), nn.ReLU(),
            nn.Linear(16, 32), nn.ReLU(),
            nn.Linear(32, input_dim),
        )

    def forward(self, x):
        z = self.encoder(x)
        return self.decoder(z), z


def train_autoencoder():
    import joblib
    from sklearn.preprocessing import StandardScaler

    print("\n" + "=" * 60)
    print("Training Autoencoder (Anomaly Detection)")
    print("=" * 60)

    df = pd.read_csv(os.path.join(DATA_DIR, 'movies_metadata.csv'), low_memory=False)

    # Build features (same as predict.py)
    all_known_genres = ALL_GENRES
    all_known_langs = ['en', 'es', 'fr', 'hi', 'it', 'ja', 'ko', 'other', 'ru', 'ta', 'zh']

    rows = []
    for _, row in df.iterrows():
        try:
            budget = float(row.get('budget', 0))
            runtime = float(row.get('runtime', 100))
            popularity = float(row.get('popularity', 10))
            vote_avg = float(row.get('vote_average', 6))
            vote_cnt = float(row.get('vote_count', 100))
            year = float(str(row.get('release_date', ''))[:4] or 2020)
            month = float(str(row.get('release_date', ''))[5:7] or 6)
        except (ValueError, TypeError):
            continue

        if budget <= 0 or runtime <= 0:
            continue

        genres_list = []
        try:
            genres_list = [d['name'] for d in eval(str(row.get('genres', '[]')))]
        except:
            pass

        lang = str(row.get('original_language', 'en'))
        lang_g = lang if lang in all_known_langs else 'other'
        if lang_g not in all_known_langs:
            lang_g = 'other'

        feat = {
            'budget': budget, 'runtime': runtime, 'popularity': popularity,
            'vote_average': vote_avg, 'vote_count': vote_cnt,
            'release_year': year, 'release_month': month,
            'budget_runtime_ratio': budget / (runtime + 1),
            'budget_per_vote': budget / (vote_cnt + 1),
            'budget_per_minute': budget / (runtime + 1),
            'genre_count': len(genres_list),
        }
        for g in all_known_genres:
            feat[f'genre_{g}'] = 1 if g in genres_list else 0
        for l in all_known_langs:
            feat[f'lang_{l}'] = 1 if l == lang_g else 0
        rows.append(feat)

    data = pd.DataFrame(rows)
    data = data.replace([np.inf, -np.inf], np.nan).dropna()
    print(f"  Dataset: {len(data)} movies, {len(data.columns)} features")

    scaler = StandardScaler()
    X = scaler.fit_transform(data.values).astype(np.float32)
    X = np.clip(X, -10, 10)

    n = len(X)
    split = int(n * 0.8)
    X_train = torch.tensor(X[:split])
    X_test = torch.tensor(X[split:])

    model = MovieAutoencoder(input_dim=X.shape[1]).to(device)
    optimizer = optim.Adam(model.parameters(), lr=0.001)
    criterion = nn.MSELoss()

    best_loss = float('inf')
    patience = 0
    for epoch in range(50):
        model.train()
        perm = torch.randperm(len(X_train))
        total_loss = 0
        batch_size = 128
        for i in range(0, len(X_train), batch_size):
            batch = X_train[perm[i:i+batch_size]].to(device)
            recon, _ = model(batch)
            loss = criterion(recon, batch)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total_loss += loss.item()
        avg_loss = total_loss / (len(X_train) // batch_size + 1)

        if (epoch + 1) % 5 == 0:
            print(f"  Epoch {epoch+1}/50  loss={avg_loss:.6f}")

        if avg_loss < best_loss:
            best_loss = avg_loss
            patience = 0
            torch.save(model.state_dict(), os.path.join(MODEL_DIR, 'Autoencoder', 'autoencoder.pt'))
        else:
            patience += 1
            if patience >= 5:
                print(f"  Early stopping at epoch {epoch+1}")
                break

    # Compute thresholds
    model.load_state_dict(torch.load(os.path.join(MODEL_DIR, 'Autoencoder', 'autoencoder.pt'), weights_only=True))
    model.eval()
    with torch.no_grad():
        recon_train, z_train = model(torch.tensor(X).to(device))
    errors = ((recon_train - torch.tensor(X).to(device)) ** 2).mean(dim=1).cpu().numpy()
    mean_err = float(errors.mean())
    std_err = float(errors.std())
    threshold = mean_err + 2 * std_err

    print(f"  Mean error: {mean_err:.6f}  Std: {std_err:.6f}  Threshold: {threshold:.6f}")
    print(f"  Anomaly count: {(errors > threshold).sum()} / {len(errors)} ({(errors > threshold).mean()*100:.1f}%)")

    # Latent space 2D via PCA
    from sklearn.decomposition import PCA
    z_np = z_train.cpu().numpy()
    pca = PCA(n_components=2)
    z_2d = pca.fit_transform(z_np)

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(10, 8))
    is_anomaly = errors > threshold
    ax.scatter(z_2d[~is_anomaly, 0], z_2d[~is_anomaly, 1], c='#0d9488', s=4, alpha=0.4, label='Normal')
    ax.scatter(z_2d[is_anomaly, 0], z_2d[is_anomaly, 1], c='#ef4444', s=8, alpha=0.6, label='Anomaly')
    ax.set_title('Autoencoder Latent Space (PCA 2D)')
    ax.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(MODEL_DIR, 'Autoencoder', 'latent_2d.png'), dpi=150)
    plt.close()

    # Save artifacts
    joblib.dump(scaler, os.path.join(MODEL_DIR, 'Autoencoder', 'scaler.joblib'))
    config = {
        'input_dim': int(X.shape[1]), 'latent_dim': 8, 'threshold': round(threshold, 6),
        'mean_error': round(mean_err, 6), 'std_error': round(std_err, 6),
        'feature_names': list(data.columns),
        'anomaly_count': int(is_anomaly.sum()), 'total_movies': int(len(errors)),
    }
    with open(os.path.join(MODEL_DIR, 'Autoencoder', 'model_config.json'), 'w') as f:
        json.dump(config, f, indent=2)

    results = pd.DataFrame([{'mean_error': mean_err, 'threshold': threshold, 'anomaly_ratio': float(is_anomaly.mean())}])
    results.to_csv(os.path.join(MODEL_DIR, 'Autoencoder', 'autoencoder_results.csv'), index=False)
    print("  Autoencoder model saved.")


# ============================================================
# 3. Neural Collaborative Filtering
# ============================================================

class NCFDataset(Dataset):
    def __init__(self, users, movies, ratings):
        self.users = torch.tensor(users, dtype=torch.long)
        self.movies = torch.tensor(movies, dtype=torch.long)
        self.ratings = torch.tensor(ratings, dtype=torch.float)

    def __len__(self):
        return len(self.ratings)

    def __getitem__(self, idx):
        return self.users[idx], self.movies[idx], self.ratings[idx]


class NCF(nn.Module):
    def __init__(self, n_users, n_movies, embed_dim=32):
        super().__init__()
        self.user_embed = nn.Embedding(n_users, embed_dim)
        self.movie_embed = nn.Embedding(n_movies, embed_dim)
        self.mlp = nn.Sequential(
            nn.Linear(embed_dim * 2, 64), nn.ReLU(),
            nn.Linear(64, 32), nn.ReLU(),
            nn.Linear(32, 16), nn.ReLU(),
            nn.Linear(16, 1),
        )

    def forward(self, user_ids, movie_ids):
        u = self.user_embed(user_ids)
        m = self.movie_embed(movie_ids)
        x = torch.cat([u, m], dim=1)
        return self.mlp(x).squeeze(1)


def train_ncf():
    print("\n" + "=" * 60)
    print("Training Neural Collaborative Filtering")
    print("=" * 60)

    ratings = pd.read_csv(os.path.join(DATA_DIR, 'ratings_small.csv'))

    unique_users = sorted(ratings['userId'].unique())
    unique_movies = sorted(ratings['movieId'].unique())
    user_map = {uid: i for i, uid in enumerate(unique_users)}
    movie_map = {mid: i for i, mid in enumerate(unique_movies)}
    inv_movie_map = {i: mid for mid, i in movie_map.items()}

    n_users = len(user_map)
    n_movies = len(movie_map)

    ratings['u_idx'] = ratings['userId'].map(user_map)
    ratings['m_idx'] = ratings['movieId'].map(movie_map)

    # Normalize ratings to 0-1 for sigmoid output
    min_r, max_r = ratings['rating'].min(), ratings['rating'].max()
    ratings['rating_norm'] = (ratings['rating'] - min_r) / (max_r - min_r)

    # Split
    n = len(ratings)
    indices = np.random.permutation(n)
    split = int(n * 0.8)
    train_r = ratings.iloc[indices[:split]]
    test_r = ratings.iloc[indices[split:]]

    train_ds = NCFDataset(train_r['u_idx'].values, train_r['m_idx'].values, train_r['rating_norm'].values)
    test_ds = NCFDataset(test_r['u_idx'].values, test_r['m_idx'].values, test_r['rating_norm'].values)
    train_loader = DataLoader(train_ds, batch_size=256, shuffle=True)

    model = NCF(n_users, n_movies, embed_dim=32).to(device)
    optimizer = optim.Adam(model.parameters(), lr=0.001)
    criterion = nn.MSELoss()

    best_loss = float('inf')
    patience = 0
    for epoch in range(30):
        model.train()
        total_loss = 0
        for u, m, r in train_loader:
            u, m, r = u.to(device), m.to(device), r.to(device)
            pred = model(u, m)
            loss = criterion(pred, r)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total_loss += loss.item()
        avg_loss = total_loss / len(train_loader)

        if (epoch + 1) % 5 == 0:
            model.eval()
            with torch.no_grad():
                test_loss = 0
                for u, m, r in DataLoader(test_ds, batch_size=256):
                    u, m, r = u.to(device), m.to(device), r.to(device)
                    test_loss += criterion(model(u, m), r).item()
                test_rmse = np.sqrt(test_loss / len(DataLoader(test_ds, batch_size=256)))
            print(f"  Epoch {epoch+1}/30  train_loss={avg_loss:.4f}  test_rmse={test_rmse:.4f}")

        if avg_loss < best_loss:
            best_loss = avg_loss
            patience = 0
            torch.save(model.state_dict(), os.path.join(MODEL_DIR, 'NCF', 'ncf_model.pt'))
        else:
            patience += 1
            if patience >= 5:
                print(f"  Early stopping at epoch {epoch+1}")
                break

    print(f"  N Users: {n_users}  N Movies: {n_movies}")

    config = {
        'n_users': int(n_users), 'n_movies': int(n_movies), 'embed_dim': 32,
        'user_map': {str(k): int(v) for k, v in user_map.items()},
        'movie_map': {str(k): int(v) for k, v in movie_map.items()},
        'inv_movie_map': {str(k): int(v) for k, v in inv_movie_map.items()},
        'min_rating': float(min_r), 'max_rating': float(max_r),
    }
    with open(os.path.join(MODEL_DIR, 'NCF', 'model_config.json'), 'w') as f:
        json.dump(config, f)

    results = pd.DataFrame([{'train_loss': round(best_loss, 4), 'n_users': n_users, 'n_movies': n_movies}])
    results.to_csv(os.path.join(MODEL_DIR, 'NCF', 'ncf_results.csv'), index=False)
    print("  NCF model saved.")


# ============================================================
# Shared helpers for Fusion models
# ============================================================

ALL_GENRES_FUSION = ["Action", "Adventure", "Animation", "Comedy", "Crime", "Documentary",
                     "Drama", "Family", "Fantasy", "Foreign", "History", "Horror", "Music",
                     "Mystery", "Romance", "Science Fiction", "TV Movie", "Thriller", "War", "Western"]
ALL_LANGS_FUSION = ['en', 'es', 'fr', 'hi', 'it', 'ja', 'ko', 'other', 'ru', 'ta', 'zh']


def _load_fusion_data():
    df = pd.read_csv(os.path.join(DATA_DIR, 'movies_metadata.csv'), low_memory=False)
    df = df[df['overview'].notna() & (df['overview'].str.len() > 20)].copy()
    df = df[df['budget'].notna() & df['revenue'].notna()].copy()
    df['budget'] = pd.to_numeric(df['budget'], errors='coerce').fillna(0)
    df['revenue'] = pd.to_numeric(df['revenue'], errors='coerce').fillna(0)
    df['runtime'] = pd.to_numeric(df['runtime'], errors='coerce').fillna(100)
    df['popularity'] = pd.to_numeric(df['popularity'], errors='coerce').fillna(10)
    df['vote_average'] = pd.to_numeric(df['vote_average'], errors='coerce').fillna(6)
    df['vote_count'] = pd.to_numeric(df['vote_count'], errors='coerce').fillna(100)
    df['release_date'] = df['release_date'].fillna('')
    df['release_year'] = df['release_date'].apply(lambda x: int(x[:4]) if len(x) >= 4 else 2020)
    df['release_month'] = df['release_date'].apply(lambda x: int(x[5:7]) if len(x) >= 7 else 6)
    df = df[(df['budget'] > 0) & (df['revenue'] > 0)].copy()

    def parse_genres(val):
        try:
            return [d['name'] for d in eval(val)]
        except:
            return []

    df['genre_list'] = df['genres'].apply(parse_genres)
    df = df[df['genre_list'].apply(len) > 0].copy()
    df['primary_genre'] = df['genre_list'].apply(lambda g: g[0] if g[0] in ALL_GENRES_FUSION else (g[1] if len(g) > 1 and g[1] in ALL_GENRES_FUSION else 'Drama'))
    return df


def _build_numerical_features(df):
    rows = []
    for _, row in df.iterrows():
        genres_list = row['genre_list']
        lang = str(row.get('original_language', 'en'))
        lang_g = lang if lang in ALL_LANGS_FUSION else 'other'
        if lang_g not in ALL_LANGS_FUSION:
            lang_g = 'other'
        feat = {
            'budget': row['budget'], 'runtime': row['runtime'], 'popularity': row['popularity'],
            'vote_average': row['vote_average'], 'vote_count': row['vote_count'],
            'release_year': row['release_year'], 'release_month': row['release_month'],
            'budget_runtime_ratio': row['budget'] / (row['runtime'] + 1),
            'budget_per_vote': row['budget'] / (row['vote_count'] + 1),
            'budget_per_minute': row['budget'] / (row['runtime'] + 1),
            'genre_count': len(genres_list),
        }
        for g in ALL_GENRES_FUSION:
            feat[f'genre_{g}'] = 1 if g in genres_list else 0
        for l in ALL_LANGS_FUSION:
            feat[f'lang_{l}'] = 1 if l == lang_g else 0
        rows.append(feat)
    return pd.DataFrame(rows).replace([np.inf, -np.inf], np.nan).fillna(0)


def _build_rolling_features(df):
    df_sorted = df.sort_values('release_year').copy()
    genre_year_stats = {}
    for genre in ALL_GENRES_FUSION:
        genre_year_stats[genre] = {}
    for year in range(1970, 2025):
        for genre in ALL_GENRES_FUSION:
            mask = (df_sorted['primary_genre'] == genre) & (df_sorted['release_year'] >= year - 15) & (df_sorted['release_year'] < year)
            subset = df_sorted[mask]
            if len(subset) > 0:
                genre_year_stats[genre][year] = {
                    'rolling_avg_revenue': float(subset['revenue'].mean()),
                    'rolling_avg_rating': float(subset['vote_average'].mean()),
                    'rolling_avg_budget': float(subset['budget'].mean()),
                    'rolling_movie_count': int(len(subset)),
                    'rolling_median_revenue': float(subset['revenue'].median()),
                }

    rolling_rows = []
    for _, row in df_sorted.iterrows():
        genre = row['primary_genre']
        year = row['release_year']
        stats = genre_year_stats.get(genre, {}).get(year, None)
        if stats is None:
            for fallback_year in range(year - 1, year - 20, -1):
                stats = genre_year_stats.get(genre, {}).get(fallback_year, None)
                if stats:
                    break
        if stats is None:
            stats = {'rolling_avg_revenue': 5e7, 'rolling_avg_rating': 6.0, 'rolling_avg_budget': 3e7, 'rolling_movie_count': 100, 'rolling_median_revenue': 3e7}
        rolling_rows.append(stats)

    return pd.DataFrame(rolling_rows)


# ============================================================
# 4. Fusion RF (No Lag)
# ============================================================

def train_fusion_rf():
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.decomposition import TruncatedSVD
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.preprocessing import StandardScaler
    from sklearn.model_selection import train_test_split
    import joblib

    print("\n" + "=" * 60)
    print("Training Fusion RF (No Lag)")
    print("=" * 60)

    df = _load_fusion_data()
    print(f"  Dataset: {len(df)} movies")

    overviews = df['overview'].tolist()
    y = np.log1p(df['revenue'].values)

    tfidf = TfidfVectorizer(max_features=10000, stop_words='english')
    X_text = tfidf.fit_transform(overviews)
    svd = TruncatedSVD(n_components=50, random_state=42)
    X_text_reduced = svd.fit_transform(X_text)
    print(f"  TF-IDF explained variance: {svd.explained_variance_ratio_.sum():.3f}")

    X_num = _build_numerical_features(df).values.astype(np.float32)
    scaler = StandardScaler()
    X_num_scaled = scaler.fit_transform(X_num)

    X_combined = np.hstack([X_text_reduced, X_num_scaled])
    print(f"  Feature vector: {X_combined.shape[1]} dims (50 text + {X_num.shape[1]} numerical)")

    X_train, X_test, y_train, y_test = train_test_split(X_combined, y, test_size=0.2, random_state=42)

    model = RandomForestRegressor(n_estimators=200, max_depth=15, random_state=42, n_jobs=-1)
    model.fit(X_train, y_train)

    from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
    y_pred = model.predict(X_test)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    mae = mean_absolute_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)
    print(f"  RMSE: {rmse:.4f}  MAE: {mae:.4f}  R2: {r2:.4f}")

    save_dir = os.path.join(MODEL_DIR, 'FusionRF')
    joblib.dump(model, os.path.join(save_dir, 'rf_model.joblib'))
    joblib.dump(tfidf, os.path.join(save_dir, 'tfidf_vectorizer.joblib'))
    joblib.dump(svd, os.path.join(save_dir, 'svd.joblib'))
    joblib.dump(scaler, os.path.join(save_dir, 'scaler.joblib'))
    config = {
        'text_dims': 50, 'numerical_features': list(_build_numerical_features(df).columns),
        'total_features': int(X_combined.shape[1]),
    }
    with open(os.path.join(save_dir, 'model_config.json'), 'w') as f:
        json.dump(config, f, indent=2)
    results = pd.DataFrame([{'rmse': round(rmse, 4), 'mae': round(mae, 4), 'r2': round(r2, 4)}])
    results.to_csv(os.path.join(save_dir, 'fusion_rf_results.csv'), index=False)
    print("  Fusion RF model saved.")


# ============================================================
# 5. Fusion XGB Rolling15
# ============================================================

def train_fusion_xgb_rolling():
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.decomposition import TruncatedSVD
    from sklearn.preprocessing import StandardScaler
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
    import xgboost as xgb
    import joblib

    print("\n" + "=" * 60)
    print("Training Fusion XGB Rolling15")
    print("=" * 60)

    df = _load_fusion_data()
    print(f"  Dataset: {len(df)} movies")

    overviews = df['overview'].tolist()
    y = np.log1p(df['revenue'].values)

    tfidf = TfidfVectorizer(max_features=10000, stop_words='english')
    X_text = tfidf.fit_transform(overviews)
    svd = TruncatedSVD(n_components=50, random_state=42)
    X_text_reduced = svd.fit_transform(X_text)

    X_num = _build_numerical_features(df).values.astype(np.float32)
    scaler = StandardScaler()
    X_num_scaled = scaler.fit_transform(X_num)

    X_rolling = _build_rolling_features(df).values.astype(np.float32)
    scaler_rolling = StandardScaler()
    X_rolling_scaled = scaler_rolling.fit_transform(X_rolling)

    X_combined = np.hstack([X_text_reduced, X_num_scaled, X_rolling_scaled])
    print(f"  Feature vector: {X_combined.shape[1]} dims (50 text + {X_num.shape[1]} numerical + {X_rolling.shape[1]} rolling)")

    X_train, X_test, y_train, y_test = train_test_split(X_combined, y, test_size=0.2, random_state=42)

    model = xgb.XGBRegressor(n_estimators=300, max_depth=6, learning_rate=0.1, random_state=42, n_jobs=-1)
    model.fit(X_train, y_train, eval_set=[(X_test, y_test)], verbose=False)

    y_pred = model.predict(X_test)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    mae = mean_absolute_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)
    print(f"  RMSE: {rmse:.4f}  MAE: {mae:.4f}  R2: {r2:.4f}")

    # Build rolling lookup table for prediction time
    df_sorted = df.sort_values('release_year').copy()
    rolling_lookup = {}
    for year in range(1970, 2025):
        for genre in ALL_GENRES_FUSION:
            mask = (df_sorted['primary_genre'] == genre) & (df_sorted['release_year'] >= year - 15) & (df_sorted['release_year'] < year)
            subset = df_sorted[mask]
            if len(subset) > 0:
                key = f"{genre}_{year}"
                rolling_lookup[key] = {
                    'rolling_avg_revenue': float(subset['revenue'].mean()),
                    'rolling_avg_rating': float(subset['vote_average'].mean()),
                    'rolling_avg_budget': float(subset['budget'].mean()),
                    'rolling_movie_count': int(len(subset)),
                    'rolling_median_revenue': float(subset['revenue'].median()),
                }

    save_dir = os.path.join(MODEL_DIR, 'FusionXGB')
    joblib.dump(model, os.path.join(save_dir, 'xgb_model.joblib'))
    joblib.dump(tfidf, os.path.join(save_dir, 'tfidf_vectorizer.joblib'))
    joblib.dump(svd, os.path.join(save_dir, 'svd.joblib'))
    joblib.dump(scaler, os.path.join(save_dir, 'scaler.joblib'))
    joblib.dump(scaler_rolling, os.path.join(save_dir, 'scaler_rolling.joblib'))
    with open(os.path.join(save_dir, 'rolling_lookup.json'), 'w') as f:
        json.dump(rolling_lookup, f)
    config = {
        'text_dims': 50,
        'numerical_features': list(_build_numerical_features(df).columns),
        'rolling_features': ['rolling_avg_revenue', 'rolling_avg_rating', 'rolling_avg_budget', 'rolling_movie_count', 'rolling_median_revenue'],
        'total_features': int(X_combined.shape[1]),
    }
    with open(os.path.join(save_dir, 'model_config.json'), 'w') as f:
        json.dump(config, f, indent=2)
    results = pd.DataFrame([{'rmse': round(rmse, 4), 'mae': round(mae, 4), 'r2': round(r2, 4)}])
    results.to_csv(os.path.join(save_dir, 'fusion_xgb_results.csv'), index=False)
    print("  Fusion XGB Rolling15 model saved.")


# ============================================================
# 6. Content-Based Recommendation
# ============================================================

def train_content_based():
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    import scipy.sparse as sp
    import joblib

    print("\n" + "=" * 60)
    print("Training Content-Based Recommendation")
    print("=" * 60)

    df = pd.read_csv(os.path.join(DATA_DIR, 'movies_metadata.csv'), low_memory=False)
    df = df[df['overview'].notna() & (df['overview'].str.len() > 20)].copy()
    df = df[df['title'].notna()].copy()

    def parse_genres(val):
        try:
            return ' '.join([d['name'] for d in eval(val)])
        except:
            return ''

    df['genre_text'] = df['genres'].apply(parse_genres)
    df['corpus'] = df['overview'].fillna('') + ' ' + df['genre_text'].fillna('') + ' ' + df['genre_text'].fillna('')

    # Keep only needed columns
    movies = df[['title', 'genre_text', 'vote_average', 'id']].copy()
    movies['vote_average'] = pd.to_numeric(movies['vote_average'], errors='coerce').fillna(0)

    print(f"  Movies: {len(movies)}")

    tfidf = TfidfVectorizer(max_features=5000, stop_words='english', min_df=3, max_df=0.9)
    X = tfidf.fit_transform(df['corpus'].tolist())
    print(f"  TF-IDF matrix: {X.shape}")

    save_dir = os.path.join(MODEL_DIR, 'ContentBased')
    os.makedirs(save_dir, exist_ok=True)
    joblib.dump(tfidf, os.path.join(save_dir, 'tfidf_vectorizer.joblib'))
    sp.save_npz(os.path.join(save_dir, 'movie_features.npz'), X)

    # Movie index for lookup
    movie_index = []
    for i, row in movies.iterrows():
        movie_index.append({
            'title': str(row['title']),
            'genres': str(row['genre_text']),
            'vote_average': float(row['vote_average']) if row['vote_average'] else 0,
            'id': str(row['id']),
        })
    with open(os.path.join(save_dir, 'movie_index.json'), 'w', encoding='utf-8') as f:
        json.dump(movie_index, f, ensure_ascii=False)

    config = {
        'num_movies': len(movies),
        'tfidf_features': int(X.shape[1]),
    }
    with open(os.path.join(save_dir, 'model_config.json'), 'w') as f:
        json.dump(config, f, indent=2)

    # Quick quality check: sample similarity
    sample_idx = 0
    sims = cosine_similarity(X[sample_idx], X).flatten()
    top5 = np.argsort(sims)[::-1][1:6]
    print(f"  Sample: '{movie_index[sample_idx]['title']}'")
    for rank, idx in enumerate(top5):
        print(f"    {rank+1}. {movie_index[int(idx)]['title']} (sim={sims[idx]:.3f})")

    print("  Content-based model saved.")


# ============================================================
# 7. Stacking Ensemble (Revenue Prediction)
# ============================================================

def train_stacking():
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.decomposition import TruncatedSVD
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import Ridge
    from sklearn.model_selection import KFold
    from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
    import xgboost as xgb
    import joblib

    print("\n" + "=" * 60)
    print("Training Stacking Ensemble")
    print("=" * 60)

    df = _load_fusion_data()
    print(f"  Dataset: {len(df)} movies")

    overviews = df['overview'].tolist()
    y = np.log1p(df['revenue'].values)

    # Text features
    tfidf = TfidfVectorizer(max_features=10000, stop_words='english')
    X_text = tfidf.fit_transform(overviews)
    svd = TruncatedSVD(n_components=50, random_state=42)
    X_text_reduced = svd.fit_transform(X_text)

    # Numerical features
    X_num = _build_numerical_features(df).values.astype(np.float32)
    scaler_num = StandardScaler()
    X_num_scaled = scaler_num.fit_transform(X_num)

    # Rolling features
    X_rolling = _build_rolling_features(df).values.astype(np.float32)
    scaler_roll = StandardScaler()
    X_rolling_scaled = scaler_roll.fit_transform(X_rolling)

    # Combined for fusion models
    X_fusion = np.hstack([X_text_reduced, X_num_scaled])
    X_fusion_rolling = np.hstack([X_text_reduced, X_num_scaled, X_rolling_scaled])

    # Also build pure numerical features for ML models
    ml_scaler = StandardScaler()
    X_num_ml_scaled = ml_scaler.fit_transform(X_num)

    print(f"  Features: ML({X_num_ml_scaled.shape[1]}), Fusion({X_fusion.shape[1]}), FusionRolling({X_fusion_rolling.shape[1]})")

    # Split for final evaluation
    n = len(y)
    indices = np.random.RandomState(42).permutation(n)
    split = int(n * 0.8)
    train_idx, test_idx = indices[:split], indices[split:]

    # Train base models on training set
    print("  Training base models...")
    rf_model = RandomForestRegressor(n_estimators=200, max_depth=15, random_state=42, n_jobs=-1)
    rf_model.fit(X_num_ml_scaled[train_idx], y[train_idx])

    xgb_model = xgb.XGBRegressor(n_estimators=300, max_depth=6, learning_rate=0.1, random_state=42, n_jobs=-1)
    xgb_model.fit(X_num_ml_scaled[train_idx], y[train_idx])

    fusion_rf_model = RandomForestRegressor(n_estimators=200, max_depth=15, random_state=42, n_jobs=-1)
    fusion_rf_model.fit(X_fusion[train_idx], y[train_idx])

    fusion_xgb_model = xgb.XGBRegressor(n_estimators=300, max_depth=6, learning_rate=0.1, random_state=42, n_jobs=-1)
    fusion_xgb_model.fit(X_fusion_rolling[train_idx], y[train_idx])

    # Generate OOF predictions via 5-fold CV on training set
    print("  Generating OOF predictions...")
    kf = KFold(n_splits=5, shuffle=True, random_state=42)
    oof_preds = np.zeros((len(train_idx), 4))

    for fold_i, (fi_train, fi_val) in enumerate(kf.split(train_idx)):
        tr, va = train_idx[fi_train], train_idx[fi_val]
        # RF
        m = RandomForestRegressor(n_estimators=200, max_depth=15, random_state=42, n_jobs=-1)
        m.fit(X_num_ml_scaled[tr], y[tr])
        oof_preds[fi_val, 0] = m.predict(X_num_ml_scaled[va])
        # XGB
        m = xgb.XGBRegressor(n_estimators=300, max_depth=6, learning_rate=0.1, random_state=42, n_jobs=-1)
        m.fit(X_num_ml_scaled[tr], y[tr])
        oof_preds[fi_val, 1] = m.predict(X_num_ml_scaled[va])
        # Fusion RF
        m = RandomForestRegressor(n_estimators=200, max_depth=15, random_state=42, n_jobs=-1)
        m.fit(X_fusion[tr], y[tr])
        oof_preds[fi_val, 2] = m.predict(X_fusion[va])
        # Fusion XGB Rolling
        m = xgb.XGBRegressor(n_estimators=300, max_depth=6, learning_rate=0.1, random_state=42, n_jobs=-1)
        m.fit(X_fusion_rolling[tr], y[tr])
        oof_preds[fi_val, 3] = m.predict(X_fusion_rolling[va])
        print(f"    Fold {fold_i+1}/5 done")

    # Train meta-learner on OOF predictions
    meta = Ridge(alpha=1.0)
    meta.fit(oof_preds, y[train_idx])
    print(f"  Meta-learner coefficients: {dict(zip(['ML_RF', 'ML_XGB', 'Fusion_RF', 'Fusion_XGB'], np.round(meta.coef_, 4)))}")

    # Evaluate on test set
    test_preds_base = np.column_stack([
        rf_model.predict(X_num_ml_scaled[test_idx]),
        xgb_model.predict(X_num_ml_scaled[test_idx]),
        fusion_rf_model.predict(X_fusion[test_idx]),
        fusion_xgb_model.predict(X_fusion_rolling[test_idx]),
    ])
    y_pred_stacking = meta.predict(test_preds_base)
    rmse = np.sqrt(mean_squared_error(y[test_idx], y_pred_stacking))
    mae = mean_absolute_error(y[test_idx], y_pred_stacking)
    r2 = r2_score(y[test_idx], y_pred_stacking)
    print(f"  Stacking RMSE: {rmse:.4f}  MAE: {mae:.4f}  R2: {r2:.4f}")

    # Also evaluate each base model for comparison
    for name, preds in [('ML_RF', test_preds_base[:,0]), ('ML_XGB', test_preds_base[:,1]),
                         ('Fusion_RF', test_preds_base[:,2]), ('Fusion_XGB', test_preds_base[:,3])]:
        r2_b = r2_score(y[test_idx], preds)
        print(f"    {name} R2: {r2_b:.4f}")

    save_dir = os.path.join(MODEL_DIR, 'Stacking')
    os.makedirs(save_dir, exist_ok=True)
    joblib.dump(meta, os.path.join(save_dir, 'meta_learner.joblib'))
    # Save all 4 base models
    joblib.dump(rf_model, os.path.join(save_dir, 'rf_base.joblib'))
    joblib.dump(xgb_model, os.path.join(save_dir, 'xgb_base.joblib'))
    joblib.dump(fusion_rf_model, os.path.join(save_dir, 'fusion_rf_base.joblib'))
    joblib.dump(fusion_xgb_model, os.path.join(save_dir, 'fusion_xgb_base.joblib'))
    # Save transformers
    joblib.dump(tfidf, os.path.join(save_dir, 'tfidf_vectorizer.joblib'))
    joblib.dump(svd, os.path.join(save_dir, 'svd.joblib'))
    joblib.dump(scaler_num, os.path.join(save_dir, 'scaler_num.joblib'))
    joblib.dump(scaler_roll, os.path.join(save_dir, 'scaler_rolling.joblib'))
    joblib.dump(ml_scaler, os.path.join(save_dir, 'ml_scaler.joblib'))

    config = {
        'numerical_features': list(_build_numerical_features(df).columns),
        'rolling_features': ['rolling_avg_revenue', 'rolling_avg_rating', 'rolling_avg_budget', 'rolling_movie_count', 'rolling_median_revenue'],
        'text_dims': 50,
        'meta_coefs': {n: float(c) for n, c in zip(['ML_RF', 'ML_XGB', 'Fusion_RF', 'Fusion_XGB'], meta.coef_)},
    }
    with open(os.path.join(save_dir, 'model_config.json'), 'w') as f:
        json.dump(config, f, indent=2)
    results = pd.DataFrame([{'rmse': round(rmse, 4), 'mae': round(mae, 4), 'r2': round(r2, 4)}])
    results.to_csv(os.path.join(save_dir, 'stacking_results.csv'), index=False)
    print("  Stacking model saved.")


# ============================================================
# 8. Time Series Forecasting
# ============================================================

def train_timeseries():
    from sklearn.metrics import mean_absolute_error, mean_squared_error
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    print("\n" + "=" * 60)
    print("Training Time Series Models")
    print("=" * 60)

    df = pd.read_csv(os.path.join(DATA_DIR, 'movies_metadata.csv'), low_memory=False)
    df['revenue'] = pd.to_numeric(df['revenue'], errors='coerce').fillna(0)
    df['budget'] = pd.to_numeric(df['budget'], errors='coerce').fillna(0)
    df['vote_average'] = pd.to_numeric(df['vote_average'], errors='coerce').fillna(0)
    df['release_date'] = df['release_date'].fillna('')
    df['release_year'] = df['release_date'].apply(lambda x: int(x[:4]) if len(x) >= 4 and x[:4].isdigit() else None)
    df = df[df['release_year'].notna() & (df['revenue'] > 0)].copy()
    df['release_year'] = df['release_year'].astype(int)
    df = df[(df['release_year'] >= 1970) & (df['release_year'] <= 2020)].copy()

    # Aggregate by year
    yearly = df.groupby('release_year').agg(
        total_revenue=('revenue', 'sum'),
        avg_revenue=('revenue', 'mean'),
        movie_count=('revenue', 'count'),
        avg_rating=('vote_average', 'mean'),
        avg_budget=('budget', 'mean'),
    ).reset_index()

    print(f"  Yearly data: {len(yearly)} years ({yearly['release_year'].min()}-{yearly['release_year'].max()})")

    # Train/test split: last 5 years for test
    split_year = yearly['release_year'].max() - 5
    train_data = yearly[yearly['release_year'] <= split_year]
    test_data = yearly[yearly['release_year'] > split_year]
    print(f"  Train: {len(train_data)} years, Test: {len(test_data)} years")

    save_dir = os.path.join(MODEL_DIR, 'TimeSeries')
    os.makedirs(save_dir, exist_ok=True)

    # --- SARIMAX (from statsmodels) ---
    try:
        from statsmodels.tsa.statespace.sarimax import SARIMAX
        sarimax_results = {}
        sarimax_forecasts = {}
        for metric in ['total_revenue', 'movie_count', 'avg_rating']:
            y_train = train_data[metric].values
            y_test = test_data[metric].values
            try:
                model = SARIMAX(y_train, order=(1, 1, 1), seasonal_order=(1, 0, 0, 5), enforce_stationarity=False)
                fitted = model.fit(disp=False)
                forecast = fitted.forecast(steps=len(test_data))
                mae = mean_absolute_error(y_test, forecast)
                rmse = np.sqrt(mean_squared_error(y_test, forecast))
                mape = np.mean(np.abs((y_test - forecast) / (y_test + 1))) * 100
                sarimax_results[metric] = {'mae': float(mae), 'rmse': float(rmse), 'mape': float(mape)}
                sarimax_forecasts[metric] = forecast.tolist()
                print(f"  SARIMAX {metric}: MAPE={mape:.2f}%  MAE={mae:.2f}")
            except Exception as e:
                print(f"  SARIMAX {metric} failed: {e}")
                sarimax_results[metric] = {'mae': float('inf'), 'rmse': float('inf'), 'mape': float('inf')}
                sarimax_forecasts[metric] = [0] * len(test_data)

        import joblib
        joblib.dump({'model_params': (1,1,1), 'seasonal_params': (1,0,0,5)}, os.path.join(save_dir, 'sarimax_config.joblib'))
        sarimax_fitted = {}
        for metric in ['total_revenue', 'movie_count', 'avg_rating']:
            y_all = yearly[metric].values
            try:
                m = SARIMAX(y_all, order=(1, 1, 1), seasonal_order=(1, 0, 0, 5), enforce_stationarity=False)
                sarimax_fitted[metric] = m.fit(disp=False)
            except Exception:
                pass
        joblib.dump(sarimax_fitted, os.path.join(save_dir, 'sarimax_fitted.joblib'))
    except ImportError:
        print("  statsmodels not available, skipping SARIMAX")
        sarimax_results = {'total_revenue': {'mape': 999}, 'movie_count': {'mape': 999}, 'avg_rating': {'mape': 999}}
        sarimax_forecasts = {}

    # --- Prophet ---
    prophet_results = {}
    prophet_forecasts = {}
    try:
        from prophet import Prophet
        prophet_models = {}
        for metric in ['total_revenue', 'movie_count', 'avg_rating']:
            y_train = train_data[['release_year', metric]].rename(columns={'release_year': 'ds', metric: 'y'})
            y_test = test_data[metric].values
            try:
                m = Prophet(yearly_seasonality=False, daily_seasonality=False, weekly_seasonality=False)
                m.fit(y_train)
                future = pd.DataFrame({'ds': test_data['release_year'].values})
                fc = m.predict(future)
                forecast = fc['yhat'].values
                mae = mean_absolute_error(y_test, forecast)
                rmse = np.sqrt(mean_squared_error(y_test, forecast))
                mape = np.mean(np.abs((y_test - forecast) / (y_test + 1))) * 100
                prophet_results[metric] = {'mae': float(mae), 'rmse': float(rmse), 'mape': float(mape)}
                prophet_forecasts[metric] = forecast.tolist()
                print(f"  Prophet {metric}: MAPE={mape:.2f}%  MAE={mae:.2f}")
                y_all = yearly[['release_year', metric]].rename(columns={'release_year': 'ds', metric: 'y'})
                m_full = Prophet(yearly_seasonality=False, daily_seasonality=False, weekly_seasonality=False)
                m_full.fit(y_all)
                prophet_models[metric] = m_full
            except Exception as e:
                print(f"  Prophet {metric} failed: {e}")
                prophet_results[metric] = {'mae': float('inf'), 'rmse': float('inf'), 'mape': float('inf')}
        import joblib
        joblib.dump(prophet_models, os.path.join(save_dir, 'prophet_models.joblib'))
    except ImportError:
        print("  prophet not available, skipping Prophet")
        prophet_results = {'total_revenue': {'mape': 999}, 'movie_count': {'mape': 999}, 'avg_rating': {'mape': 999}}

    # Determine winner per metric
    winners = {}
    for metric in ['total_revenue', 'movie_count', 'avg_rating']:
        s_mape = sarimax_results.get(metric, {}).get('mape', 999)
        p_mape = prophet_results.get(metric, {}).get('mape', 999)
        winners[metric] = 'Prophet' if p_mape < s_mape else 'SARIMAX'
        print(f"  Winner for {metric}: {winners[metric]}")

    overall_winner = 'Prophet' if sum(1 for w in winners.values() if w == 'Prophet') >= 2 else 'SARIMAX'
    print(f"  Overall winner: {overall_winner}")

    # Generate forecast chart
    fig, axes = plt.subplots(3, 1, figsize=(12, 12))
    metrics_display = {'total_revenue': 'Total Revenue', 'movie_count': 'Movie Count', 'avg_rating': 'Avg Rating'}
    for i, metric in enumerate(['total_revenue', 'movie_count', 'avg_rating']):
        ax = axes[i]
        all_years = yearly['release_year'].values
        all_vals = yearly[metric].values
        ax.plot(all_years, all_vals, 'k-', linewidth=1.5, label='Actual')
        test_years = test_data['release_year'].values
        if metric in sarimax_forecasts:
            ax.plot(test_years, sarimax_forecasts[metric], 'r--', label='SARIMAX', alpha=0.7)
        if metric in prophet_forecasts:
            ax.plot(test_years, prophet_forecasts[metric], 'b--', label='Prophet', alpha=0.7)
        ax.axvline(x=split_year, color='gray', linestyle=':', alpha=0.5)
        ax.set_title(f'{metrics_display[metric]} Forecast')
        ax.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(save_dir, 'forecast_comparison.png'), dpi=150)
    plt.close()

    # Save yearly data for UI
    yearly.to_csv(os.path.join(save_dir, 'yearly_data.csv'), index=False)

    # Save forecasts
    forecast_data = []
    for i, year in enumerate(test_data['release_year'].values):
        row = {'year': int(year), 'actual_total_revenue': float(test_data['total_revenue'].values[i])}
        if metric in sarimax_forecasts and i < len(sarimax_forecasts.get('total_revenue', [])):
            row['sarimax_total_revenue'] = float(sarimax_forecasts['total_revenue'][i])
        if metric in prophet_forecasts and i < len(prophet_forecasts.get('total_revenue', [])):
            row['prophet_total_revenue'] = float(prophet_forecasts['total_revenue'][i])
        forecast_data.append(row)

    # Generate future forecast (5 years beyond data)
    future_years = list(range(yearly['release_year'].max() + 1, yearly['release_year'].max() + 6))

    config = {
        'winner': overall_winner,
        'metrics_winners': winners,
        'sarimax_results': sarimax_results,
        'prophet_results': prophet_results,
        'year_range': [int(yearly['release_year'].min()), int(yearly['release_year'].max())],
        'test_years': [int(y) for y in test_data['release_year'].values],
        'future_years': future_years,
    }
    with open(os.path.join(save_dir, 'model_config.json'), 'w') as f:
        json.dump(config, f, indent=2)

    results = pd.DataFrame([{
        'winner': overall_winner,
        'sarimax_mape_avg': np.mean([sarimax_results.get(m, {}).get('mape', 999) for m in ['total_revenue', 'movie_count', 'avg_rating']]),
        'prophet_mape_avg': np.mean([prophet_results.get(m, {}).get('mape', 999) for m in ['total_revenue', 'movie_count', 'avg_rating']]),
    }])
    results.to_csv(os.path.join(save_dir, 'timeseries_results.csv'), index=False)
    print("  Time series models saved.")


# ============================================================
# Main
# ============================================================

if __name__ == '__main__':
    print("Deep Learning Training")
    print(f"Device: {device}")
    print(f"Data: {DATA_DIR}")
    print(f"Output: {MODEL_DIR}")

    train_nlp()
    train_autoencoder()
    train_ncf()
    train_fusion_rf()
    train_fusion_xgb_rolling()
    train_content_based()
    train_stacking()
    train_timeseries()

    print("\n" + "=" * 60)
    print("All models trained successfully!")
    print("=" * 60)
