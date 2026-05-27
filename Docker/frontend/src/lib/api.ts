const API_BASE = "/api";

export async function fetchAPI<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, options);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

// Analysis
export const analysisAPI = {
  getDatasetInfo: () => fetchAPI<{ valid: boolean; files: string[]; dataset_dir: string }>("/analysis/dataset-info"),
  startAnalysis: () => fetchAPI<{ task_id: string }>("/analysis/start", { method: "POST" }),
  getStatus: (taskId: string) => fetchAPI<{ task_id: string; status: string; result?: any }>(`/analysis/status/${taskId}`),
};

// Report
export const reportAPI = {
  getReport: () => fetchAPI<{ success: boolean; summary: any; figures: string[] }>("/report"),
  getFigureUrl: (filename: string) => `${API_BASE}/report/figures/${filename}`,
};

// Search
export const searchAPI = {
  search: (q: string) => fetchAPI<{ movies: any[]; keywords: any[] }>(`/search?q=${encodeURIComponent(q)}`),
  getMovieDetail: (id: number) => fetchAPI<{ success: boolean; movie?: any }>(`/search/movie/${id}`),
  getKeywordDetail: (name: string) => fetchAPI<{ success: boolean; keyword?: any }>(`/search/keyword/${encodeURIComponent(name)}`),
};

// ML
export const mlAPI = {
  predict: (command: string, params: Record<string, any>) =>
    fetchAPI<any>("/ml/predict", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ command, params }) }),
  getModelInfo: () => fetchAPI<any>("/ml/model-info"),
  getClusterInfo: () => fetchAPI<any>("/ml/cluster-info"),
  getRecommendUsers: () => fetchAPI<any>("/ml/recommend-users"),
  getFigures: (category: string) => fetchAPI<{ success: boolean; figures: { title: string; path: string }[] }>(`/ml/figures/${category}`),
  getFigureUrl: (path: string) => `${API_BASE}/ml/figure/${path}`,
};

// AI Summary
export const aiSummaryAPI = {
  start: (apiKey?: string) =>
    fetchAPI<{ task_id: string }>("/ai-summary/start", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ api_key: apiKey || "" }) }),
};
