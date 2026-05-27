"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { ChartBar } from "@/components/charts/recharts-wrappers";
import { reportAPI } from "@/lib/api";
import Image from "next/image";

interface SectionProps {
  data: any;
  figures: string[];
}

export function GenreSection({ data, figures }: SectionProps) {
  if (!data) return <p className="text-destructive italic">Genre data not available</p>;
  const s = data;

  const top10 = (s.top_10_genres || []).map((g: any) => ({ Genre: g.Genre, Count: g.Count }));
  const dist = (s.genre_distribution || []).slice(0, 15).map((g: any) => ({ name: g.Genre, value: g.Count }));
  const ratingByGenre = (s.genre_avg_rating || []).slice(0, 15).map((g: any) => ({ Genre: g.Genre || g.genre, Rating: parseFloat((g.avg_rating || g.Rating || 0).toFixed(2)) }));

  const figUrl = (prefix: string) => {
    const f = figures.find((x) => x.startsWith(prefix + "_"));
    return f ? reportAPI.getFigureUrl(f) : null;
  };

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-bold border-b-2 border-primary pb-2 text-primary">Genre Analysis</h2>
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="bg-teal-700 text-white rounded-none border-[3px] border-black shadow-[4px_4px_0_#000] p-4 text-center">
          <span className="text-3xl font-bold block">{s.total_unique_genres || "N/A"}</span>
          <span className="text-xs opacity-80">Unique Genres</span>
        </div>
        {s.top_10_genres?.[0] && (
          <>
            <div className="bg-teal-700 text-white rounded-none border-[3px] border-black shadow-[4px_4px_0_#000] p-4 text-center">
              <span className="text-3xl font-bold block">{s.top_10_genres[0].Genre}</span>
              <span className="text-xs opacity-80">Most Common</span>
            </div>
            <div className="bg-teal-700 text-white rounded-none border-[3px] border-black shadow-[4px_4px_0_#000] p-4 text-center">
              <span className="text-3xl font-bold block">{s.top_10_genres[0].Count.toLocaleString()}</span>
              <span className="text-xs opacity-80">Count</span>
            </div>
          </>
        )}
      </div>

      <Card>
        <CardHeader><CardTitle className="text-base">Genre Distribution</CardTitle></CardHeader>
        <CardContent>
          <ChartBar data={top10} xKey="Genre" yKeys={[{ key: "Count", name: "Movies" }]} height={350} />
        </CardContent>
      </Card>

      {ratingByGenre.length > 0 && (
        <Card>
          <CardHeader><CardTitle className="text-base">Average Rating by Genre</CardTitle></CardHeader>
          <CardContent>
            <ChartBar data={ratingByGenre} xKey="Genre" yKeys={[{ key: "Rating", name: "Avg Rating", color: "#0f766e" }]} height={350} />
          </CardContent>
        </Card>
      )}

      {figUrl("03") && (
        <Card>
          <CardHeader><CardTitle className="text-base">Genre Trends by Decade</CardTitle></CardHeader>
          <CardContent>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={figUrl("03")!} alt="Genre Trends" className="w-full rounded-none border-[3px] border-black" />
          </CardContent>
        </Card>
      )}

      {figUrl("26") && (
        <Card>
          <CardHeader><CardTitle className="text-base">Genre Proportion by Decade (Stacked Area)</CardTitle></CardHeader>
          <CardContent>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={figUrl("26")!} alt="Genre Stacked Area" className="w-full rounded-none border-[3px] border-black" />
          </CardContent>
        </Card>
      )}

      {figUrl("36") && (
        <Card>
          <CardHeader><CardTitle className="text-base">Category Imbalance Diagnosis</CardTitle></CardHeader>
          <CardContent>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={figUrl("36")!} alt="Genre Imbalance" className="w-full rounded-none border-[3px] border-black" />
          </CardContent>
        </Card>
      )}

      {top10.length > 0 && (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Rank</TableHead>
              <TableHead>Genre</TableHead>
              <TableHead>Count</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {top10.map((g: any, i: number) => (
              <TableRow key={i}><TableCell>{i + 1}</TableCell><TableCell>{g.Genre}</TableCell><TableCell>{g.Count.toLocaleString()}</TableCell></TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </div>
  );
}
