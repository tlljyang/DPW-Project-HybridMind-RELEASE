"""
Recommendation System (Bonus)
Approach A: User-based Collaborative Filtering
Approach B: Item-based Collaborative Filtering
Approach C: Matrix Factorization (SVD)

Implemented manually with scikit-learn and scipy, no surprise library required
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.decomposition import TruncatedSVD
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import svds
import joblib
import json
import warnings
warnings.filterwarnings('ignore')

plt.rcParams['font.sans-serif'] = ['WenQuanYi Micro Hei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'Dataset-Modified')
MODEL_DIR = os.path.join(BASE_DIR, 'Models', 'Bonus')


def load_data():
    """Load ratings and movie data"""
    print("Loading data for recommendation system ...")
    ratings = pd.read_csv(os.path.join(DATA_DIR, 'ratings_small.csv'))
    movies = pd.read_csv(os.path.join(DATA_DIR, 'movies_metadata.csv'), low_memory=False)

    print(f"Ratings: {len(ratings)} records")
    print(f"  Users: {ratings['userId'].nunique()}, Movies: {ratings['movieId'].nunique()}")

    return ratings, movies


def get_movie_titles(movies_df):
    """Build movieId -> title mapping"""
    links = pd.read_csv(os.path.join(DATA_DIR, 'links_small.csv'))
    movies_df = movies_df.copy()
    movies_df['id'] = pd.to_numeric(movies_df['id'], errors='coerce')
    merged = links.merge(movies_df[['id', 'title']], left_on='tmdbId', right_on='id', how='left')
    return dict(zip(merged['movieId'], merged['title']))


def train_test_split_ratings(ratings, test_size=0.2, random_state=42):
    """Split train/test sets per user"""
    np.random.seed(random_state)
    test_indices = []
    for uid in ratings['userId'].unique():
        user_ratings = ratings[ratings['userId'] == uid]
        if len(user_ratings) > 5:
            n_test = max(1, int(len(user_ratings) * test_size))
            test_idx = np.random.choice(user_ratings.index, n_test, replace=False)
            test_indices.extend(test_idx)

    train = ratings.drop(test_indices)
    test = ratings.loc[test_indices]
    return train, test


def evaluate_recommendations(train, test, predict_func, k=10):
    """Evaluate recommendation performance (Precision@K, Recall@K, RMSE)"""
    # RMSE
    y_true = []
    y_pred = []
    for _, row in test.iterrows():
        pred = predict_func(row['userId'], row['movieId'])
        if pred is not None:
            y_true.append(row['rating'])
            y_pred.append(pred)

    rmse = np.sqrt(np.mean((np.array(y_true) - np.array(y_pred)) ** 2)) if y_true else None

    # Precision@K / Recall@K
    precisions = []
    recalls = []
    test_relevant = test[test['rating'] >= 4.0].groupby('userId')['movieId'].apply(set)

    for uid in test_relevant.index:
        recommended = predict_func(uid, top_k=k)
        if recommended is not None:
            recommended_set = set(recommended)
            relevant_set = test_relevant.get(uid, set())
            if len(recommended_set) > 0:
                precisions.append(len(recommended_set & relevant_set) / len(recommended_set))
            if len(relevant_set) > 0:
                recalls.append(len(recommended_set & relevant_set) / len(relevant_set))

    return {
        'RMSE': round(rmse, 4) if rmse else None,
        f'Precision@{k}': round(np.mean(precisions), 4) if precisions else None,
        f'Recall@{k}': round(np.mean(recalls), 4) if recalls else None,
        'evaluated_pairs': len(y_true)
    }


class UserBasedCF:
    """User-based Collaborative Filtering"""

    def __init__(self, k_neighbors=20):
        self.k_neighbors = k_neighbors
        self.user_similarity = None
        self.user_item_matrix = None
        self.user_map = None
        self.movie_map = None

    def fit(self, train_ratings):
        print("  Building user-item matrix ...")
        self.user_map = {uid: i for i, uid in enumerate(train_ratings['userId'].unique())}
        self.movie_map = {mid: i for i, mid in enumerate(train_ratings['movieId'].unique())}
        self.inv_movie_map = {v: k for k, v in self.movie_map.items()}

        rows = [self.user_map[uid] for uid in train_ratings['userId']]
        cols = [self.movie_map[mid] for mid in train_ratings['movieId']]
        data = train_ratings['rating'].values

        self.user_item_matrix = csr_matrix(
            (data, (rows, cols)),
            shape=(len(self.user_map), len(self.movie_map))
        )

        print("  Computing user similarity ...")
        dense = self.user_item_matrix.toarray()
        self.user_similarity = cosine_similarity(dense)
        self.user_means = np.array([d[d != 0].mean() if (d != 0).any() else 0 for d in dense])
        return self

    def predict_rating(self, user_id, movie_id):
        if user_id not in self.user_map or movie_id not in self.movie_map:
            return None
        u_idx = self.user_map[user_id]
        m_idx = self.movie_map[movie_id]

        sim = self.user_similarity[u_idx]
        rated = self.user_item_matrix[:, m_idx].toarray().flatten()
        rated_mask = rated != 0

        if not rated_mask.any():
            return self.user_means[u_idx]

        sim_rated = sim[rated_mask]
        rated_vals = rated[rated_mask]

        top_k_idx = np.argsort(sim_rated)[-self.k_neighbors:]
        top_sim = sim_rated[top_k_idx]
        top_ratings = rated_vals[top_k_idx]

        denom = np.abs(top_sim).sum()
        if denom == 0:
            return self.user_means[u_idx]

        return self.user_means[u_idx] + (top_sim * (top_ratings - self.user_means[rated_mask][top_k_idx])).sum() / denom

    def recommend(self, user_id, top_k=10):
        if user_id not in self.user_map:
            return None
        u_idx = self.user_map[user_id]
        rated = self.user_item_matrix[u_idx].toarray().flatten()
        unrated = np.where(rated == 0)[0]

        scores = []
        for m_idx in unrated[:200]:  # Limit candidate count for speed
            mid = self.inv_movie_map[m_idx]
            pred = self.predict_rating(user_id, mid)
            if pred is not None:
                scores.append((mid, pred))

        scores.sort(key=lambda x: x[1], reverse=True)
        return [s[0] for s in scores[:top_k]]


class ItemBasedCF:
    """Item-based Collaborative Filtering"""

    def __init__(self, k_neighbors=20):
        self.k_neighbors = k_neighbors
        self.item_similarity = None
        self.user_item_matrix = None
        self.user_map = None
        self.movie_map = None

    def fit(self, train_ratings):
        print("  Building user-item matrix ...")
        self.user_map = {uid: i for i, uid in enumerate(train_ratings['userId'].unique())}
        self.movie_map = {mid: i for i, mid in enumerate(train_ratings['movieId'].unique())}
        self.inv_movie_map = {v: k for k, v in self.movie_map.items()}

        rows = [self.user_map[uid] for uid in train_ratings['userId']]
        cols = [self.movie_map[mid] for mid in train_ratings['movieId']]
        data = train_ratings['rating'].values

        self.user_item_matrix = csr_matrix(
            (data, (rows, cols)),
            shape=(len(self.user_map), len(self.movie_map))
        )

        print("  Computing item similarity ...")
        dense = self.user_item_matrix.toarray()
        self.item_similarity = cosine_similarity(dense.T)
        return self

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

        return (top_sim * top_ratings).sum() / denom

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
    """Matrix Factorization (SVD)"""

    def __init__(self, n_factors=50):
        self.n_factors = n_factors
        self.U = None
        self.V = None
        self.user_map = None
        self.movie_map = None

    def fit(self, train_ratings):
        print("  Building user-item matrix ...")
        self.user_map = {uid: i for i, uid in enumerate(train_ratings['userId'].unique())}
        self.movie_map = {mid: i for i, mid in enumerate(train_ratings['movieId'].unique())}
        self.inv_movie_map = {v: k for k, v in self.movie_map.items()}

        rows = [self.user_map[uid] for uid in train_ratings['userId']]
        cols = [self.movie_map[mid] for mid in train_ratings['movieId']]
        data = train_ratings['rating'].values

        mat = csr_matrix((data, (rows, cols)),
                         shape=(len(self.user_map), len(self.movie_map)))

        # Mean centering
        dense = mat.toarray()
        mask = dense != 0
        global_mean = data.mean()
        dense_centered = np.where(mask, dense - global_mean, 0)

        print(f"  Computing SVD (n_factors={self.n_factors}) ...")
        k = min(self.n_factors, min(dense_centered.shape) - 1)
        U, sigma, Vt = svds(csr_matrix(dense_centered), k=k)
        sigma = np.diag(sigma)

        self.U = U @ sigma
        self.V = Vt.T
        self.global_mean = global_mean
        return self

    def predict_rating(self, user_id, movie_id):
        if user_id not in self.user_map or movie_id not in self.movie_map:
            return None
        u_idx = self.user_map[user_id]
        m_idx = self.movie_map[movie_id]
        return self.global_mean + self.U[u_idx] @ self.V[m_idx]

    def recommend(self, user_id, top_k=10):
        if user_id not in self.user_map:
            return None
        u_idx = self.user_map[user_id]
        scores = self.global_mean + self.V @ self.U[u_idx]
        top_indices = np.argsort(scores)[::-1][:top_k]
        return [self.inv_movie_map[i] for i in top_indices]


def demo_recommendations(model, title_map, model_name, out_dir, sample_users=None):
    """Generate and display recommendations for sample users"""
    if sample_users is None:
        sample_users = [1, 5, 10, 50, 100]

    recommendations = {}
    for uid in sample_users:
        try:
            rec_ids = model.recommend(uid, top_k=10)
            if rec_ids:
                rec_titles = [title_map.get(mid, f"Movie#{mid}") for mid in rec_ids]
                recommendations[f"User_{uid}"] = rec_titles
        except:
            pass

    out_path = os.path.join(out_dir, f'{model_name}_recommendations.json')
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(recommendations, f, ensure_ascii=False, indent=2)

    print(f"\n  Sample recommendations ({model_name}):")
    for uid, titles in list(recommendations.items())[:3]:
        print(f"    {uid}: {titles[:5]} ...")

    return recommendations


def plot_sparsity(ratings, out_dir):
    """Plot rating matrix sparsity visualization"""
    sample_users = ratings['userId'].value_counts().head(30).index
    sample_movies = ratings['movieId'].value_counts().head(30).index
    sample = ratings[ratings['userId'].isin(sample_users) & ratings['movieId'].isin(sample_movies)]

    pivot = sample.pivot_table(index='userId', columns='movieId', values='rating')

    plt.figure(figsize=(12, 8))
    sns.heatmap(pivot, cmap='YlOrRd', cbar_kws={'label': 'Rating'})
    plt.title('Rating Matrix Sparsity (30 Users x 30 Movies)')
    plt.xlabel('MovieId')
    plt.ylabel('UserId')
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, 'rating_matrix_sparsity.png'), dpi=150)
    plt.close()


def main():
    print("=" * 60)
    print("Recommendation System: Collaborative Filtering & Matrix Factorization")
    print("=" * 60)

    ratings, movies = load_data()
    title_map = get_movie_titles(movies)

    # Sparsity visualization
    plot_sparsity(ratings, MODEL_DIR)

    # Split into train/test sets
    train, test = train_test_split_ratings(ratings)
    print(f"\nTrain: {len(train)}, Test: {len(test)}")

    results = {}

    # --- User-based CF ---
    print("\n--- User-based Collaborative Filtering ---")
    out_ub = os.path.join(MODEL_DIR, 'UserBasedCF')
    os.makedirs(out_ub, exist_ok=True)

    ub_model = UserBasedCF(k_neighbors=20)
    ub_model.fit(train)
    joblib.dump(ub_model, os.path.join(out_ub, 'user_based_cf_model.joblib'))

    eval_ub = evaluate_recommendations(train, test,
                                        lambda uid, mid=None, top_k=10:
                                        ub_model.predict_rating(uid, mid) if mid else ub_model.recommend(uid, top_k))
    results['User-based CF'] = eval_ub
    print(f"  Eval: {eval_ub}")
    demo_recommendations(ub_model, title_map, 'user_based', out_ub)

    # --- Item-based CF ---
    print("\n--- Item-based Collaborative Filtering ---")
    out_ib = os.path.join(MODEL_DIR, 'ItemBasedCF')
    os.makedirs(out_ib, exist_ok=True)

    ib_model = ItemBasedCF(k_neighbors=20)
    ib_model.fit(train)
    joblib.dump(ib_model, os.path.join(out_ib, 'item_based_cf_model.joblib'))

    eval_ib = evaluate_recommendations(train, test,
                                        lambda uid, mid=None, top_k=10:
                                        ib_model.predict_rating(uid, mid) if mid else ib_model.recommend(uid, top_k))
    results['Item-based CF'] = eval_ib
    print(f"  Eval: {eval_ib}")
    demo_recommendations(ib_model, title_map, 'item_based', out_ib)

    # --- Matrix Factorization (SVD) ---
    print("\n--- Matrix Factorization (SVD) ---")
    out_mf = os.path.join(MODEL_DIR, 'MatrixFactorization')
    os.makedirs(out_mf, exist_ok=True)

    mf_model = MatrixFactorization(n_factors=50)
    mf_model.fit(train)
    joblib.dump(mf_model, os.path.join(out_mf, 'mf_svd_model.joblib'))

    eval_mf = evaluate_recommendations(train, test,
                                        lambda uid, mid=None, top_k=10:
                                        mf_model.predict_rating(uid, mid) if mid else mf_model.recommend(uid, top_k))
    results['Matrix Factorization'] = eval_mf
    print(f"  Eval: {eval_mf}")
    demo_recommendations(mf_model, title_map, 'matrix_factorization', out_mf)

    # --- Model comparison ---
    res_df = pd.DataFrame(results).T
    res_df.to_csv(os.path.join(MODEL_DIR, 'recommendation_results.csv'))

    fig, axes = plt.subplots(1, 3, figsize=(18, 5))
    metrics = ['RMSE', 'Precision@10', 'Recall@10']
    for i, metric in enumerate(metrics):
        vals = res_df[metric].values if metric in res_df.columns else [0]*len(res_df)
        axes[i].barh(res_df.index, vals)
        axes[i].set_title(metric)
    plt.suptitle('Recommendation Model Comparison')
    plt.tight_layout()
    plt.savefig(os.path.join(MODEL_DIR, 'recommendation_model_comparison.png'), dpi=150)
    plt.close()

    print("\n" + "=" * 60)
    print("Model Comparison:")
    print(res_df.to_string())
    print(f"\nAll recommendation models saved to: {MODEL_DIR}")
    print("=" * 60)


if __name__ == '__main__':
    main()
