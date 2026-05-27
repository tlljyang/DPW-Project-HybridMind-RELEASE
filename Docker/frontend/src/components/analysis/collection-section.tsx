"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { ChartBar } from "@/components/charts/recharts-wrappers";
import { reportAPI } from "@/lib/api";

export function CollectionSection({ data, figures }: { data: any; figures: string[] }) {
  if (!data) return <p className="text-destructive italic">Collection data not available</p>;
  const s = data;
  const figUrl = (p: string) => { const f = figures.find((x) => x.startsWith(p + "_")); return f ? reportAPI.getFigureUrl(f) : null; };

  const collData = (s.top_10_collections || []).map((c: any) => ({ Collection: (c.Collection || "").substring(0, 25), Movies: c.Movie_Count }));

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-bold border-b-2 border-primary pb-2 text-primary">Collections</h2>
      <div className="grid grid-cols-3 gap-4">
        <div className="bg-teal-700 text-white rounded-none border-[3px] border-black shadow-[4px_4px_0_#000] p-4 text-center">
          <span className="text-2xl font-bold block">{(s.movies_in_collection || 0).toLocaleString()}</span>
          <span className="text-xs opacity-80">In Collection</span>
        </div>
        <div className="bg-teal-700 text-white rounded-none border-[3px] border-black shadow-[4px_4px_0_#000] p-4 text-center">
          <span className="text-2xl font-bold block">{(s.movies_standalone || 0).toLocaleString()}</span>
          <span className="text-xs opacity-80">Standalone</span>
        </div>
        <div className="bg-teal-700 text-white rounded-none border-[3px] border-black shadow-[4px_4px_0_#000] p-4 text-center">
          <span className="text-2xl font-bold block">{s.collection_ratio || 0}%</span>
          <span className="text-xs opacity-80">Collection Ratio</span>
        </div>
      </div>

      {figUrl("23") && <Card><CardContent className="pt-6">{/* eslint-disable-next-line @next/next/no-img-element */}<img src={figUrl("23")!} alt="Collections" className="w-full rounded-none border-[3px] border-black" /></CardContent></Card>}

      {collData.length > 0 && (
        <Card><CardHeader><CardTitle className="text-base">Top Collections</CardTitle></CardHeader><CardContent><ChartBar data={collData} xKey="Collection" yKeys={[{ key: "Movies", name: "Movie Count", color: "#0d9488" }]} height={350} /></CardContent></Card>
      )}

      {(s.top_10_collections || []).length > 0 && (
        <Table>
          <TableHeader><TableRow><TableHead>Rank</TableHead><TableHead>Collection</TableHead><TableHead>Movie Count</TableHead></TableRow></TableHeader>
          <TableBody>
            {(s.top_10_collections || []).map((c: any, i: number) => (<TableRow key={i}><TableCell>{i + 1}</TableCell><TableCell>{c.Collection}</TableCell><TableCell>{c.Movie_Count}</TableCell></TableRow>))}
          </TableBody>
        </Table>
      )}
    </div>
  );
}
