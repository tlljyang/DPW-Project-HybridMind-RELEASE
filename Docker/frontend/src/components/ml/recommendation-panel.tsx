"use client";

import { useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { mlAPI } from "@/lib/api";
import { MLFigures } from "./ml-common";

export function RecommendationPanel() {
  const [users, setUsers] = useState<any[]>([]);
  const [userId, setUserId] = useState("1");
  const [method, setMethod] = useState("matrix_factorization");
  const [topK, setTopK] = useState(10);
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    mlAPI.predict("recommend-users", {}).then((res) => {
      if (res.success && res.data?.users) setUsers(res.data.users.slice(0, 50));
    }).catch(() => {});
  }, []);

  const recommend = async () => {
    setLoading(true);
    try {
      const res = await mlAPI.predict("recommend", { user_id: parseInt(userId), method, top_k: topK });
      setResult(res);
    } catch (e: any) {
      setResult({ success: false, error: e.message });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-bold border-b-2 border-primary pb-2 text-primary">Movie Recommendations</h2>
      <p className="text-muted-foreground">Get personalized movie recommendations using collaborative filtering and matrix factorization.</p>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 p-5 bg-teal-50 rounded-none border-[3px] border-black">
        <div className="space-y-1">
          <Label className="text-xs uppercase tracking-wider">User</Label>
          <Select value={userId} onValueChange={setUserId}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              {users.map((u) => (<SelectItem key={u.user_id} value={String(u.user_id)}>User {u.user_id} ({u.rating_count} ratings, avg {parseFloat(u.avg_rating).toFixed(1)})</SelectItem>))}
            </SelectContent>
          </Select>
        </div>
        <div className="space-y-1">
          <Label className="text-xs uppercase tracking-wider">Method</Label>
          <Select value={method} onValueChange={setMethod}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="matrix_factorization">Matrix Factorization (SVD)</SelectItem>
              <SelectItem value="item_based">Item-based CF</SelectItem>
              <SelectItem value="user_based">User-based CF</SelectItem>
            </SelectContent>
          </Select>
        </div>
        <div className="space-y-1">
          <Label className="text-xs uppercase tracking-wider">Top K</Label>
          <Input type="number" value={topK} onChange={(e) => setTopK(parseInt(e.target.value) || 10)} min={1} max={50} />
        </div>
      </div>

      <Button onClick={recommend} disabled={loading}>{loading ? "Generating..." : "Get Recommendations"}</Button>

      {result?.success && result.data && (
        <div>
          <h3 className="text-base font-semibold mb-2">Top {result.data.recommendations?.length || 0} Recommendations for User {result.data.user_id}</h3>
          <p className="text-muted-foreground text-sm mb-3">Method: {result.data.method}{result.data.top_predicted_rating ? ` | Top predicted rating: ${result.data.top_predicted_rating}` : ""}</p>
          <Table>
            <TableHeader><TableRow><TableHead>Rank</TableHead><TableHead>Movie</TableHead><TableHead>Rating</TableHead></TableRow></TableHeader>
            <TableBody>
              {(result.data.recommendations || []).map((r: any, i: number) => (<TableRow key={i}><TableCell>{i + 1}</TableCell><TableCell>{r.title}</TableCell><TableCell>{r.vote_average ? `${r.vote_average}` : "N/A"}</TableCell></TableRow>))}
            </TableBody>
          </Table>
        </div>
      )}
      {result?.success === false && <p className="text-destructive">Error: {result.error}</p>}
      <MLFigures category="recommendation" />
    </div>
  );
}
