"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { MLForm, PredictionCard, defaultMLParams, MLFigures } from "./ml-common";
import { mlAPI } from "@/lib/api";

export function RegressionPanel() {
  const [params, setParams] = useState<Record<string, any>>(defaultMLParams);
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const predict = async () => {
    setLoading(true);
    try {
      const res = await mlAPI.predict("regression", params);
      setResult(res);
    } catch (e: any) {
      setResult({ success: false, error: e.message });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-bold border-b-2 border-primary pb-2 text-primary">Revenue Prediction (Regression)</h2>
      <p className="text-muted-foreground">Enter movie features to predict box office revenue using trained ML models.</p>
      <MLForm params={params} onParamsChange={setParams} />
      <Button onClick={predict} disabled={loading}>{loading ? "Predicting..." : "Predict Revenue"}</Button>
      {result?.success && result.data && (
        <div>
          <h3 className="text-base font-semibold mb-3">Prediction Results</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {Object.entries(result.data).map(([name, pred]: [string, any]) => (
              <PredictionCard key={name} title={name} value={pred.predicted_revenue_display} detail={`Log: ${pred.log_prediction}`} />
            ))}
          </div>
        </div>
      )}
      {result?.success === false && <p className="text-destructive">Error: {result.error}</p>}
      <MLFigures category="regression" />
    </div>
  );
}
