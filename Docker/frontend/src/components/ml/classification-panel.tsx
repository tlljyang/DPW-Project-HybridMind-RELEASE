"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { MLForm, PredictionCard, defaultMLParams, MLFigures } from "./ml-common";
import { mlAPI } from "@/lib/api";

export function ClassificationPanel() {
  const [params, setParams] = useState<Record<string, any>>(defaultMLParams);
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const predict = async () => {
    setLoading(true);
    try {
      const [binRes, rateRes] = await Promise.all([
        mlAPI.predict("classify-binary", params),
        mlAPI.predict("classify-rating", params),
      ]);
      setResult({ binary: binRes, rating: rateRes });
    } catch (e: any) {
      setResult({ error: e.message });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-bold border-b-2 border-primary pb-2 text-primary">Success & Rating Prediction</h2>
      <p className="text-muted-foreground">Predict whether a movie will be profitable and its rating tier.</p>
      <MLForm params={params} onParamsChange={setParams} />
      <Button onClick={predict} disabled={loading}>{loading ? "Predicting..." : "Predict Success & Rating"}</Button>

      {result?.binary?.success && result.binary.data && (
        <div>
          <h3 className="text-base font-semibold mb-3">Binary: Will it profit? (Revenue &gt; Budget)</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {Object.entries(result.binary.data).map(([name, pred]: [string, any]) => (
              <PredictionCard key={name} title={name} value={pred.prediction} detail={`Success: ${pred.success_probability}% | Flop: ${pred.flop_probability}%`} variant={pred.prediction === "Success" ? "success" : "flop"} />
            ))}
          </div>
        </div>
      )}

      {result?.rating?.success && result.rating.data && (
        <div className="mt-6">
          <h3 className="text-base font-semibold mb-3">Rating Tier: High / Medium / Low</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {Object.entries(result.rating.data).map(([name, pred]: [string, any]) => (
              <PredictionCard key={name} title={name} value={pred.prediction} detail={Object.entries(pred.probabilities).map(([k, v]) => `${k}: ${v}%`).join(" | ")} variant={pred.prediction === "High" ? "success" : pred.prediction === "Low" ? "flop" : "default"} />
            ))}
          </div>
        </div>
      )}

      {result?.error && <p className="text-destructive">Error: {result.error}</p>}
      <MLFigures category="classification" />
    </div>
  );
}
