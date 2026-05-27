"use client";

import { useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { MLForm, PredictionCard, defaultMLParams, MLFigures } from "./ml-common";
import { mlAPI } from "@/lib/api";

export function ClusteringPanel() {
  const [params, setParams] = useState<Record<string, any>>(defaultMLParams);
  const [profiles, setProfiles] = useState<any[]>([]);
  const [clusterResult, setClusterResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    mlAPI.getClusterInfo().then((res) => {
      if (res.success && res.data) setProfiles(res.data.movie_clusters || []);
    });
  }, []);

  const predict = async () => {
    setLoading(true);
    try {
      const res = await mlAPI.predict("cluster-movie", params);
      setClusterResult(res);
    } catch (e: any) {
      setClusterResult({ success: false, error: e.message });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-bold border-b-2 border-primary pb-2 text-primary">Movie Clustering</h2>
      <p className="text-muted-foreground">Movies grouped into clusters. Enter details to classify a new movie.</p>

      {profiles.length > 0 && (
        <>
          <h3 className="text-base font-semibold">Cluster Profiles ({profiles.length} clusters)</h3>
          <Table>
            <TableHeader><TableRow><TableHead>Cluster</TableHead><TableHead>Movies</TableHead><TableHead>Avg Budget</TableHead><TableHead>Avg Revenue</TableHead><TableHead>Avg Rating</TableHead><TableHead>Avg Runtime</TableHead></TableRow></TableHeader>
            <TableBody>
              {profiles.map((p, i) => (<TableRow key={i}><TableCell>{p.cluster}</TableCell><TableCell>{p.movie_count}</TableCell><TableCell>${((p.budget || 0) / 1e6).toFixed(1)}M</TableCell><TableCell>${((p.revenue || 0) / 1e6).toFixed(1)}M</TableCell><TableCell>{(p.vote_average || 0).toFixed(1)}</TableCell><TableCell>{(p.runtime || 0).toFixed(0)} min</TableCell></TableRow>))}
            </TableBody>
          </Table>
        </>
      )}

      <h3 className="text-base font-semibold mt-4">Classify a New Movie</h3>
      <MLForm params={params} onParamsChange={setParams} />
      <Button onClick={predict} disabled={loading}>{loading ? "Classifying..." : "Find Cluster"}</Button>

      {clusterResult?.success && clusterResult.data && (
        <PredictionCard title={`Cluster ${clusterResult.data.cluster}`} value={`Cluster ${clusterResult.data.cluster}`} detail={`Avg Budget: $${((clusterResult.data.profile?.budget || 0) / 1e6).toFixed(1)}M | Avg Revenue: $${((clusterResult.data.profile?.revenue || 0) / 1e6).toFixed(1)}M | Avg Rating: ${(clusterResult.data.profile?.vote_average || 0).toFixed(1)}`} variant="success" />
      )}
      {clusterResult?.success === false && <p className="text-destructive">Error: {clusterResult.error}</p>}
      <MLFigures category="clustering" />
    </div>
  );
}
