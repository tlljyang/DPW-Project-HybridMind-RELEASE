"""
Clustering Models: Movie Grouping and User Grouping
Approach A: Movie feature clustering (K-Means / DBSCAN / Hierarchical Clustering + PCA visualization)
Approach B: User-movie rating clustering
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.preprocessing import StandardScaler, MultiLabelBinarizer
from sklearn.cluster import KMeans, DBSCAN, AgglomerativeClustering
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
from sklearn.metrics import silhouette_score, calinski_harabasz_score, davies_bouldin_score
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import svds
import joblib
import warnings
warnings.filterwarnings('ignore')

plt.rcParams['font.sans-serif'] = ['WenQuanYi Micro Hei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'Dataset-Modified')
MODEL_DIR = os.path.join(BASE_DIR, 'Models', 'Clustering')


def load_movie_data():
    """Load movie data"""
    print("Loading movie data for clustering ...")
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

    # Filter valid data
    df_clean = df[(df['vote_count'] >= 10) & (df['runtime'] > 0)].copy()
    df_clean = df_clean.dropna(subset=['vote_average', 'runtime', 'release_year'])
    print(f"Valid movie samples: {len(df_clean)}")

    return df_clean


def build_movie_features(df):
    """Build movie clustering features"""
    mlb = MultiLabelBinarizer()
    genre_dummies = pd.DataFrame(
        mlb.fit_transform(df['genres_list']),
        columns=[f'genre_{g}' for g in mlb.classes_],
        index=df.index
    )

    numeric_cols = ['budget', 'popularity', 'runtime', 'vote_average', 'vote_count', 'release_year']
    numeric_features = df[numeric_cols].copy().fillna(df[numeric_cols].median())

    # Log-transform skewed features
    for col in ['budget', 'popularity', 'vote_count']:
        numeric_features[col] = np.log1p(numeric_features[col])

    X = pd.concat([numeric_features, genre_dummies], axis=1)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    return X_scaled, X.columns.tolist(), scaler, mlb


def find_optimal_k(X, k_range=range(2, 16)):
    """Elbow + Silhouette method to find optimal K"""
    inertias = []
    silhouettes = []

    for k in k_range:
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = km.fit_predict(X)
        inertias.append(km.inertia_)
        silhouettes.append(silhouette_score(X, labels, sample_size=min(5000, len(X))))

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    axes[0].plot(list(k_range), inertias, 'bo-')
    axes[0].set_xlabel('K')
    axes[0].set_ylabel('Inertia')
    axes[0].set_title('Elbow Method')

    axes[1].plot(list(k_range), silhouettes, 'ro-')
    axes[1].set_xlabel('K')
    axes[1].set_ylabel('Silhouette Score')
    axes[1].set_title('Silhouette Method')

    plt.tight_layout()
    return inertias, silhouettes


def cluster_movie_features():
    """Approach A: Movie feature clustering"""
    print("\n" + "=" * 60)
    print("Movie Feature Clustering")
    print("=" * 60)

    df = load_movie_data()
    X_scaled, feature_names, scaler, mlb = build_movie_features(df)

    out_dir = os.path.join(MODEL_DIR, 'MovieClustering')
    os.makedirs(out_dir, exist_ok=True)

    # Find optimal K
    print("Finding optimal K ...")
    inertias, silhouettes = find_optimal_k(X_scaled)
    best_k = list(range(2, 16))[np.argmax(silhouettes)]
    print(f"Optimal K (by silhouette): {best_k}")

    plt.savefig(os.path.join(out_dir, 'optimal_k_analysis.png'), dpi=150)
    plt.close()

    # --- K-Means ---
    print(f"\nTraining K-Means (K={best_k}) ...")
    kmeans = KMeans(n_clusters=best_k, random_state=42, n_init=10)
    labels_km = kmeans.fit_predict(X_scaled)
    sil_km = silhouette_score(X_scaled, labels_km, sample_size=min(5000, len(X_scaled)))
    ch_km = calinski_harabasz_score(X_scaled, labels_km)
    print(f"  K-Means: silhouette={sil_km:.4f}, CH={ch_km:.2f}")

    # --- Hierarchical clustering ---
    print("Training Agglomerative Clustering ...")
    sample_idx = np.random.choice(len(X_scaled), min(10000, len(X_scaled)), replace=False)
    X_sample = X_scaled[sample_idx]
    agg = AgglomerativeClustering(n_clusters=best_k)
    labels_agg = agg.fit_predict(X_sample)
    sil_agg = silhouette_score(X_sample, labels_agg)
    print(f"  Agglomerative: silhouette={sil_agg:.4f}")

    # --- DBSCAN ---
    print("Training DBSCAN ...")
    dbscan = DBSCAN(eps=2.0, min_samples=10, n_jobs=-1)
    labels_db = dbscan.fit_predict(X_sample)
    n_clusters_db = len(set(labels_db)) - (1 if -1 in labels_db else 0)
    if n_clusters_db > 1:
        sil_db = silhouette_score(X_sample, labels_db)
        print(f"  DBSCAN: clusters={n_clusters_db}, silhouette={sil_db:.4f}")
    else:
        sil_db = -1
        print(f"  DBSCAN: clusters={n_clusters_db} (too few)")

    # PCA visualization
    print("Computing PCA visualization ...")
    pca = PCA(n_components=2, random_state=42)
    X_pca = pca.fit_transform(X_scaled)

    fig, axes = plt.subplots(1, 3, figsize=(20, 6))
    for ax, labels, title in [
        (axes[0], labels_km, f'K-Means (K={best_k})'),
        (axes[1], np.pad(labels_agg, (0, len(X_scaled)-len(labels_agg)), constant_values=-1),
         f'Agglomerative (K={best_k})'),
        (axes[2], np.pad(labels_db, (0, len(X_scaled)-len(labels_db)), constant_values=-1),
         f'DBSCAN (clusters={n_clusters_db})'),
    ]:
        scatter = ax.scatter(X_pca[:, 0], X_pca[:, 1], c=labels[:len(X_pca)],
                             cmap='tab10', alpha=0.3, s=5)
        ax.set_title(title)
        ax.set_xlabel(f'PC1 ({pca.explained_variance_ratio_[0]*100:.1f}%)')
        ax.set_ylabel(f'PC2 ({pca.explained_variance_ratio_[1]*100:.1f}%)')

    plt.suptitle('Movie Clustering: PCA Visualization', fontsize=14)
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, 'movie_clustering_pca.png'), dpi=150)
    plt.close()

    # t-SNE visualization (subsampled)
    print("Computing t-SNE visualization (subsample) ...")
    tsne_idx = np.random.choice(len(X_scaled), min(5000, len(X_scaled)), replace=False)
    X_tsne_sample = X_scaled[tsne_idx]
    tsne = TSNE(n_components=2, random_state=42, perplexity=30)
    X_tsne = tsne.fit_transform(X_tsne_sample)

    plt.figure(figsize=(10, 8))
    scatter = plt.scatter(X_tsne[:, 0], X_tsne[:, 1], c=labels_km[tsne_idx],
                          cmap='tab10', alpha=0.5, s=10)
    plt.colorbar(scatter, label='Cluster')
    plt.title('Movie Clustering: t-SNE (K-Means)')
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, 'movie_clustering_tsne.png'), dpi=150)
    plt.close()

    # Cluster profile analysis
    df['cluster'] = labels_km
    cluster_profile = df.groupby('cluster').agg({
        'budget': 'mean', 'revenue': 'mean', 'vote_average': 'mean',
        'runtime': 'mean', 'popularity': 'mean', 'title': 'count'
    }).rename(columns={'title': 'movie_count'}).round(2)
    cluster_profile.to_csv(os.path.join(out_dir, 'cluster_profiles.csv'))

    # Cluster profile chart
    fig, axes = plt.subplots(2, 3, figsize=(18, 10))
    for ax, col in zip(axes.flat, ['budget', 'revenue', 'vote_average', 'runtime', 'popularity', 'movie_count']):
        cluster_profile[col].plot(kind='bar', ax=ax)
        ax.set_title(f'Avg {col} by Cluster')
        ax.set_xlabel('Cluster')
    plt.suptitle('Cluster Profiles (K-Means)')
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, 'cluster_profiles.png'), dpi=150)
    plt.close()

    # Save models
    joblib.dump(kmeans, os.path.join(out_dir, 'kmeans_model.joblib'))
    joblib.dump(scaler, os.path.join(out_dir, 'scaler.joblib'))
    joblib.dump(pca, os.path.join(out_dir, 'pca.joblib'))

    results = [
        {'model': 'K-Means', 'k': best_k, 'silhouette': sil_km, 'calinski_harabasz': ch_km},
        {'model': 'Agglomerative', 'k': best_k, 'silhouette': sil_agg, 'calinski_harabasz': 'N/A'},
        {'model': 'DBSCAN', 'k': n_clusters_db, 'silhouette': sil_db, 'calinski_harabasz': 'N/A'},
    ]
    pd.DataFrame(results).to_csv(os.path.join(out_dir, 'clustering_results.csv'), index=False)
    print(f"Movie clustering results saved to {out_dir}")


def cluster_users():
    """Approach B: User clustering (based on rating behavior)"""
    print("\n" + "=" * 60)
    print("User Clustering (based on rating behavior)")
    print("=" * 60)

    out_dir = os.path.join(MODEL_DIR, 'UserClustering')
    os.makedirs(out_dir, exist_ok=True)

    print("Loading ratings_small.csv ...")
    ratings = pd.read_csv(os.path.join(DATA_DIR, 'ratings_small.csv'))
    print(f"Ratings: {len(ratings)} records, {ratings['userId'].nunique()} users, {ratings['movieId'].nunique()} movies")

    # Build user feature vectors
    user_features = ratings.groupby('userId').agg({
        'rating': ['mean', 'std', 'count'],
        'movieId': 'nunique',
        'timestamp': ['min', 'max']
    })
    user_features.columns = ['avg_rating', 'rating_std', 'rating_count',
                              'unique_movies', 'first_ts', 'last_ts']
    user_features = user_features.fillna(0)
    user_features['activity_span'] = user_features['last_ts'] - user_features['first_ts']

    # Load movie metadata to get user genre preferences
    movies = pd.read_csv(os.path.join(DATA_DIR, 'movies_metadata.csv'), low_memory=False)
    links = pd.read_csv(os.path.join(DATA_DIR, 'links_small.csv'))

    # movieId -> id mapping (tmdbId)
    def parse_json_col(col):
        def _parse(x):
            try:
                return [d['name'] for d in eval(x)] if pd.notna(x) and x != '[]' else []
            except:
                return []
        return col.apply(_parse)

    movies['genres_list'] = parse_json_col(movies['genres'])
    movie_genres = movies[['id', 'genres_list']].copy()
    movie_genres['id'] = pd.to_numeric(movie_genres['id'], errors='coerce')

    # Merge ratings with genres
    ratings_with_genre = ratings.merge(links, on='movieId', how='left')
    ratings_with_genre['tmdbId'] = pd.to_numeric(ratings_with_genre['tmdbId'], errors='coerce')
    ratings_with_genre = ratings_with_genre.merge(
        movie_genres, left_on='tmdbId', right_on='id', how='left'
    )

    # User genre preferences
    user_genre_prefs = {}
    for uid, group in ratings_with_genre.groupby('userId'):
        genre_scores = {}
        for _, row in group.iterrows():
            weight = row['rating']
            if isinstance(row['genres_list'], list):
                for g in row['genres_list']:
                    genre_scores[g] = genre_scores.get(g, 0) + weight
        if genre_scores:
            total = sum(genre_scores.values())
            user_genre_prefs[uid] = {g: s / total for g, s in genre_scores.items()}
        else:
            user_genre_prefs[uid] = {}

    genre_df = pd.DataFrame.from_dict(user_genre_prefs, orient='index').fillna(0)

    # Combine all user features
    user_full = pd.concat([user_features, genre_df], axis=1).fillna(0)
    user_full = user_full.drop(columns=['first_ts', 'last_ts'], errors='ignore')

    scaler = StandardScaler()
    X_user = scaler.fit_transform(user_full)

    # K-Means clustering
    print("Clustering users with K-Means ...")
    sil_scores = []
    k_range = range(2, 11)
    for k in k_range:
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = km.fit_predict(X_user)
        sil_scores.append(silhouette_score(X_user, labels))

    best_k = list(k_range)[np.argmax(sil_scores)]
    print(f"Optimal K: {best_k}")

    kmeans_user = KMeans(n_clusters=best_k, random_state=42, n_init=10)
    user_labels = kmeans_user.fit_predict(X_user)

    # PCA visualization
    pca = PCA(n_components=2, random_state=42)
    X_pca = pca.fit_transform(X_user)

    plt.figure(figsize=(10, 8))
    scatter = plt.scatter(X_pca[:, 0], X_pca[:, 1], c=user_labels, cmap='tab10', alpha=0.6, s=20)
    plt.colorbar(scatter, label='Cluster')
    plt.title(f'User Clustering (K={best_k}) - PCA')
    plt.xlabel(f'PC1 ({pca.explained_variance_ratio_[0]*100:.1f}%)')
    plt.ylabel(f'PC2 ({pca.explained_variance_ratio_[1]*100:.1f}%)')
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, 'user_clustering_pca.png'), dpi=150)
    plt.close()

    # User cluster profiles
    user_full['cluster'] = user_labels
    user_profile = user_full.groupby('cluster').agg({
        'avg_rating': 'mean', 'rating_std': 'mean', 'rating_count': 'mean',
        'unique_movies': 'mean', 'activity_span': 'mean'
    }).round(3)
    user_profile.to_csv(os.path.join(out_dir, 'user_cluster_profiles.csv'))

    # Save models
    joblib.dump(kmeans_user, os.path.join(out_dir, 'user_kmeans_model.joblib'))
    joblib.dump(scaler, os.path.join(out_dir, 'user_scaler.joblib'))

    print(f"User clustering results saved to {out_dir}")


def main():
    print("=" * 60)
    print("Clustering Models: Movie & User Grouping")
    print("=" * 60)

    cluster_movie_features()
    cluster_users()

    print("\n" + "=" * 60)
    print("All clustering models saved to:", MODEL_DIR)
    print("=" * 60)


if __name__ == '__main__':
    main()
