"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { ChartBar, ChartPie } from "@/components/charts/recharts-wrappers";
import { reportAPI } from "@/lib/api";

export function CreditsSection({ data, figures }: { data: any; figures: string[] }) {
  if (!data) return <p className="text-destructive italic">Credits data not available</p>;
  const s = data;
  const figUrl = (p: string) => { const f = figures.find((x) => x.startsWith(p + "_")); return f ? reportAPI.getFigureUrl(f) : null; };

  const actorData = (s.top_15_actors || []).map((a: any) => ({ Actor: a.Actor, Movies: a.Movie_Count }));
  const directorData = (s.top_15_directors || []).map((d: any) => ({ Director: d.Director, Movies: d.Movie_Count }));
  const genderData = Object.entries(s.actor_gender_ratio || {}).map(([g, c]) => ({ name: g, value: c as number }));

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-bold border-b-2 border-primary pb-2 text-primary">Cast & Crew</h2>

      {figUrl("15") && <Card><CardHeader><CardTitle className="text-base">Top Actors & Directors</CardTitle></CardHeader><CardContent>{/* eslint-disable-next-line @next/next/no-img-element */}<img src={figUrl("15")!} alt="Actors" className="w-full rounded-none border-[3px] border-black" /></CardContent></Card>}

      {genderData.length > 0 && (
        <Card><CardHeader><CardTitle className="text-base">Actor Gender Distribution</CardTitle></CardHeader><CardContent><ChartPie data={genderData} height={350} /></CardContent></Card>
      )}

      {figUrl("31") && <Card><CardHeader><CardTitle className="text-base">Director Effect: Rating & Revenue by Director</CardTitle></CardHeader><CardContent>{/* eslint-disable-next-line @next/next/no-img-element */}<img src={figUrl("31")!} alt="Director Effect" className="w-full rounded-none border-[3px] border-black" /></CardContent></Card>}

      {actorData.length > 0 && (
        <>
          <h3 className="text-base font-semibold">Top 15 Most Frequent Actors</h3>
          <Card><CardContent className="pt-6"><ChartBar data={actorData.slice(0, 10)} xKey="Actor" yKeys={[{ key: "Movies", name: "Movies", color: "#0d9488" }]} height={350} /></CardContent></Card>
          <Table>
            <TableHeader><TableRow><TableHead>Rank</TableHead><TableHead>Actor</TableHead><TableHead>Movies</TableHead></TableRow></TableHeader>
            <TableBody>{actorData.map((a: any, i: number) => (<TableRow key={i}><TableCell>{i + 1}</TableCell><TableCell>{a.Actor}</TableCell><TableCell>{a.Movies}</TableCell></TableRow>))}</TableBody>
          </Table>
        </>
      )}

      {directorData.length > 0 && (
        <>
          <h3 className="text-base font-semibold mt-4">Top 15 Most Frequent Directors</h3>
          <Table>
            <TableHeader><TableRow><TableHead>Rank</TableHead><TableHead>Director</TableHead><TableHead>Movies</TableHead></TableRow></TableHeader>
            <TableBody>{directorData.map((d: any, i: number) => (<TableRow key={i}><TableCell>{i + 1}</TableCell><TableCell>{d.Director}</TableCell><TableCell>{d.Movies}</TableCell></TableRow>))}</TableBody>
          </Table>
        </>
      )}
    </div>
  );
}
