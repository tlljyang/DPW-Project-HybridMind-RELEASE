"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { ChartBar, ChartLine } from "@/components/charts/recharts-wrappers";
import { reportAPI } from "@/lib/api";

export function TimeSection({ data, figures }: { data: any; figures: string[] }) {
  if (!data) return <p className="text-destructive italic">Time data not available</p>;
  const s = data;

  const decadeRating = (s.decade_avg_rating || []).map((d: any) => ({ Decade: `${d.release_decade}s`, Rating: parseFloat((d.avg_rating || 0).toFixed(2)), Movies: d.movie_count }));
  const figUrl = (p: string) => { const f = figures.find((x) => x.startsWith(p + "_")); return f ? reportAPI.getFigureUrl(f) : null; };

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-bold border-b-2 border-primary pb-2 text-primary">Time Trends</h2>

      {figUrl("08") && <Card><CardHeader><CardTitle className="text-base">Movies Released per Year</CardTitle></CardHeader><CardContent>{/* eslint-disable-next-line @next/next/no-img-element */}<img src={figUrl("08")!} alt="Movies per Year" className="w-full rounded-none border-[3px] border-black" /></CardContent></Card>}

      {figUrl("09") && <Card><CardHeader><CardTitle className="text-base">Movie Release by Month</CardTitle></CardHeader><CardContent>{/* eslint-disable-next-line @next/next/no-img-element */}<img src={figUrl("09")!} alt="By Month" className="w-full rounded-none border-[3px] border-black" /></CardContent></Card>}

      {figUrl("10") && <Card><CardHeader><CardTitle className="text-base">Runtime by Decade</CardTitle></CardHeader><CardContent>{/* eslint-disable-next-line @next/next/no-img-element */}<img src={figUrl("10")!} alt="Runtime" className="w-full rounded-none border-[3px] border-black" /></CardContent></Card>}

      {figUrl("27") && <Card><CardHeader><CardTitle className="text-base">Runtime by Decade: Violin + Boxplot Overlay</CardTitle></CardHeader><CardContent>{/* eslint-disable-next-line @next/next/no-img-element */}<img src={figUrl("27")!} alt="Runtime Violin" className="w-full rounded-none border-[3px] border-black" /></CardContent></Card>}

      {figUrl("35") && <Card><CardHeader><CardTitle className="text-base">Time Series Decomposition</CardTitle></CardHeader><CardContent>{/* eslint-disable-next-line @next/next/no-img-element */}<img src={figUrl("35")!} alt="Decomposition" className="w-full rounded-none border-[3px] border-black" /></CardContent></Card>}

      {decadeRating.length > 0 && (
        <>
          <h3 className="text-base font-semibold">Average Rating by Decade</h3>
          <Card><CardContent className="pt-6"><ChartBar data={decadeRating} xKey="Decade" yKeys={[{ key: "Rating", name: "Avg Rating", color: "#0d9488" }]} height={300} /></CardContent></Card>
          <Table>
            <TableHeader><TableRow><TableHead>Decade</TableHead><TableHead>Avg Rating</TableHead><TableHead>Movie Count</TableHead></TableRow></TableHeader>
            <TableBody>
              {decadeRating.map((d: any) => (<TableRow key={d.Decade}><TableCell>{d.Decade}</TableCell><TableCell>{d.Rating}</TableCell><TableCell>{d.Movies.toLocaleString()}</TableCell></TableRow>))}
            </TableBody>
          </Table>
        </>
      )}
    </div>
  );
}
