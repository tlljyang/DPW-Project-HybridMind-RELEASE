"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { ChartBar, ChartLine, ChartScatter } from "@/components/charts/recharts-wrappers";
import { reportAPI } from "@/lib/api";

interface SectionProps {
  data: any;
  figures: string[];
}

export function RatingSection({ data, figures }: SectionProps) {
  if (!data) return <p className="text-destructive italic">Rating data not available</p>;
  const s = data;
  const stats = s.vote_average_stats || {};

  const ratingDist = (s.rating_distribution || []).map((r: any) => ({ Rating: r.rating || r.Rating, Count: r.count || r.Count }));
  const top10 = (s.top_10_rated_movies || []).slice(0, 10);
  const top10ChartData = top10.map((m: any) => ({ Title: (m.title || "").substring(0, 20), Rating: m.vote_average, Votes: m.vote_count }));

  const figUrl = (prefix: string) => {
    const f = figures.find((x) => x.startsWith(prefix + "_"));
    return f ? reportAPI.getFigureUrl(f) : null;
  };

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-bold border-b-2 border-primary pb-2 text-primary">Rating Analysis</h2>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div className="bg-teal-700 text-white rounded-none border-[3px] border-black shadow-[4px_4px_0_#000] p-4 text-center">
          <span className="text-2xl font-bold block">{(s.total_movies || 0).toLocaleString()}</span>
          <span className="text-xs opacity-80">Total Movies</span>
        </div>
        <div className="bg-teal-700 text-white rounded-none border-[3px] border-black shadow-[4px_4px_0_#000] p-4 text-center">
          <span className="text-2xl font-bold block">{(s.total_ratings || 0).toLocaleString()}</span>
          <span className="text-xs opacity-80">Total Ratings</span>
        </div>
        <div className="bg-teal-700 text-white rounded-none border-[3px] border-black shadow-[4px_4px_0_#000] p-4 text-center">
          <span className="text-2xl font-bold block">{stats.mean || "N/A"}</span>
          <span className="text-xs opacity-80">Avg Rating</span>
        </div>
        <div className="bg-teal-700 text-white rounded-none border-[3px] border-black shadow-[4px_4px_0_#000] p-4 text-center">
          <span className="text-2xl font-bold block">{stats.median || "N/A"}</span>
          <span className="text-xs opacity-80">Median</span>
        </div>
      </div>

      {ratingDist.length > 0 && (
        <Card>
          <CardHeader><CardTitle className="text-base">Rating Distribution</CardTitle></CardHeader>
          <CardContent>
            <ChartBar data={ratingDist} xKey="Rating" yKeys={[{ key: "Count", name: "Movies" }]} height={350} />
          </CardContent>
        </Card>
      )}

      {figUrl("05") && (
        <Card>
          <CardHeader><CardTitle className="text-base">Vote Count vs Average</CardTitle></CardHeader>
          <CardContent>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={figUrl("05")!} alt="Vote Count vs Average" className="w-full rounded-none border-[3px] border-black" />
          </CardContent>
        </Card>
      )}

      {top10ChartData.length > 0 && (
        <Card>
          <CardHeader><CardTitle className="text-base">Top 10 Rated Movies</CardTitle></CardHeader>
          <CardContent>
            <ChartBar data={top10ChartData} xKey="Title" yKeys={[{ key: "Rating", name: "Rating", color: "#0d9488" }]} height={350} />
          </CardContent>
        </Card>
      )}

      {figUrl("07") && (
        <Card>
          <CardHeader><CardTitle className="text-base">Rating Activity by Year</CardTitle></CardHeader>
          <CardContent>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={figUrl("07")!} alt="Rating Activity" className="w-full rounded-none border-[3px] border-black" />
          </CardContent>
        </Card>
      )}

      {figUrl("32") && (
        <Card>
          <CardHeader><CardTitle className="text-base">Rating Inflation/Deflation by Decade</CardTitle></CardHeader>
          <CardContent>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={figUrl("32")!} alt="Rating Inflation" className="w-full rounded-none border-[3px] border-black" />
          </CardContent>
        </Card>
      )}

      {figUrl("33") && (
        <Card>
          <CardHeader><CardTitle className="text-base">Runtime vs Rating Relationship</CardTitle></CardHeader>
          <CardContent>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={figUrl("33")!} alt="Runtime vs Rating" className="w-full rounded-none border-[3px] border-black" />
          </CardContent>
        </Card>
      )}

      {top10.length > 0 && (
        <>
          <h3 className="text-base font-semibold mt-4">Top 10 Highest Rated Movies (1000+ votes)</h3>
          <Table>
            <TableHeader>
              <TableRow><TableHead>Rank</TableHead><TableHead>Title</TableHead><TableHead>Rating</TableHead><TableHead>Votes</TableHead><TableHead>Year</TableHead></TableRow>
            </TableHeader>
            <TableBody>
              {top10.map((m: any, i: number) => (
                <TableRow key={i}><TableCell>{i + 1}</TableCell><TableCell>{m.title}</TableCell><TableCell>{m.vote_average}</TableCell><TableCell>{(m.vote_count || 0).toLocaleString()}</TableCell><TableCell>{m.release_year || ""}</TableCell></TableRow>
              ))}
            </TableBody>
          </Table>
        </>
      )}
    </div>
  );
}
