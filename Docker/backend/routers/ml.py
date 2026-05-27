import os
import sys
import json
import subprocess
from fastapi import APIRouter
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Any

router = APIRouter()

DATA_DIR = os.environ.get("DATA_DIR", "/data")
ML_SCRIPTS_DIR = os.path.join(DATA_DIR, "Model-Script")
MODEL_DIR = os.path.join(DATA_DIR, "Models")

ML_FIGURE_MAP = {
    "regression": [
        ("Regression Model Comparison", "Regression/regression_model_comparison.png"),
        ("RandomForest Results", "Regression/RandomForest/randomforest_results.png"),
        ("RandomForest Feature Importance", "Regression/RandomForest/randomforest_feature_importance.png"),
        ("XGBoost Results", "Regression/GradientBoosting/xgboost_results.png"),
        ("XGBoost Feature Importance", "Regression/GradientBoosting/xgboost_feature_importance.png"),
        ("LightGBM Results", "Regression/GradientBoosting/lightgbm_results.png"),
        ("LightGBM Feature Importance", "Regression/GradientBoosting/lightgbm_feature_importance.png"),
        ("Linear Regression Results", "Regression/LinearRegression/linearregression_results.png"),
        ("Linear Regression Feature Importance", "Regression/LinearRegression/linearregression_feature_importance.png"),
    ],
    "classification": [
        ("Binary Model Comparison", "Classification/BinarySuccess/binary_model_comparison.png"),
        ("ROC Curves", "Classification/BinarySuccess/roc_curves.png"),
        ("XGBoost Confusion (Binary)", "Classification/BinarySuccess/xgboost_confusion.png"),
        ("LightGBM Confusion (Binary)", "Classification/BinarySuccess/lightgbm_confusion.png"),
        ("RandomForest Confusion (Binary)", "Classification/BinarySuccess/randomforest_confusion.png"),
        ("LogisticRegression Confusion (Binary)", "Classification/BinarySuccess/logisticregression_confusion.png"),
        ("Multiclass Model Comparison", "Classification/MultiClassRating/multiclass_model_comparison.png"),
        ("XGBoost Confusion (Rating)", "Classification/MultiClassRating/xgboost_confusion.png"),
        ("LightGBM Confusion (Rating)", "Classification/MultiClassRating/lightgbm_confusion.png"),
        ("RandomForest Confusion (Rating)", "Classification/MultiClassRating/randomforest_confusion.png"),
        ("LogisticRegression Confusion (Rating)", "Classification/MultiClassRating/logisticregression_confusion.png"),
    ],
    "clustering": [
        ("Optimal K Analysis", "Clustering/MovieClustering/optimal_k_analysis.png"),
        ("PCA Clustering", "Clustering/MovieClustering/movie_clustering_pca.png"),
        ("t-SNE Clustering", "Clustering/MovieClustering/movie_clustering_tsne.png"),
        ("Cluster Profiles", "Clustering/MovieClustering/cluster_profiles.png"),
        ("User Clustering PCA", "Clustering/UserClustering/user_clustering_pca.png"),
    ],
    "recommendation": [
        ("Rating Matrix Sparsity", "Bonus/rating_matrix_sparsity.png"),
        ("Recommendation Model Comparison", "Bonus/recommendation_model_comparison.png"),
    ],
    "deep_learning": [
        ("Autoencoder Latent Space", "DeepLearning/Autoencoder/latent_2d.png"),
        ("Time Series Forecast", "DeepLearning/TimeSeries/forecast_comparison.png"),
    ],
}


def run_predict(command: str, params: dict) -> dict:
    script_path = os.path.join(ML_SCRIPTS_DIR, "predict.py")
    if not os.path.exists(script_path):
        return {"success": False, "error": f"predict.py not found at {script_path}"}

    json_input = json.dumps(params)
    env = os.environ.copy()
    env["MPLBACKEND"] = "Agg"

    proc = subprocess.run(
        [sys.executable, script_path, command, json_input],
        capture_output=True,
        text=True,
        env=env,
        timeout=300,
    )

    try:
        return json.loads(proc.stdout.strip())
    except (json.JSONDecodeError, AttributeError):
        return {"success": False, "error": proc.stderr or proc.stdout or f"Exit code {proc.returncode}"}


class PredictRequest(BaseModel):
    command: str
    params: dict[str, Any] = {}


class RecommendRequest(BaseModel):
    user_id: int
    method: str = "matrix_factorization"
    top_k: int = 10


@router.post("/predict")
async def ml_predict(req: PredictRequest):
    return run_predict(req.command, req.params)


@router.post("/regression")
async def ml_regression(params: dict[str, Any]):
    return run_predict("regression", params)


@router.post("/classify-binary")
async def ml_classify_binary(params: dict[str, Any]):
    return run_predict("classify-binary", params)


@router.post("/classify-rating")
async def ml_classify_rating(params: dict[str, Any]):
    return run_predict("classify-rating", params)


@router.post("/cluster-movie")
async def ml_cluster_movie(params: dict[str, Any]):
    return run_predict("cluster-movie", params)


@router.get("/cluster-info")
async def ml_cluster_info():
    return run_predict("cluster-info", {})


@router.post("/recommend")
async def ml_recommend(req: RecommendRequest):
    return run_predict("recommend", {"user_id": req.user_id, "method": req.method, "top_k": req.top_k})


@router.get("/recommend-users")
async def ml_recommend_users():
    return run_predict("recommend-users", {})


@router.get("/model-info")
async def ml_model_info():
    return run_predict("model-info", {})


@router.get("/figures/{category}")
async def ml_figures(category: str):
    if category not in ML_FIGURE_MAP:
        return {"success": False, "error": f"Unknown category: {category}"}
    available = []
    for title, rel_path in ML_FIGURE_MAP[category]:
        full_path = os.path.join(MODEL_DIR, rel_path)
        if os.path.exists(full_path):
            available.append({"title": title, "path": rel_path.replace(os.sep, "/")})
    return {"success": True, "figures": available}


@router.get("/figure/{path:path}")
async def ml_figure(path: str):
    filepath = os.path.join(MODEL_DIR, path)
    if not os.path.exists(filepath) or not filepath.endswith(".png"):
        return {"error": "File not found"}
    return FileResponse(filepath, media_type="image/png")
