"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { ChartBar } from "@/components/charts/recharts-wrappers";
import { reportAPI } from "@/lib/api";

export function KeywordsSection({ data, figures }: { data: any; figures: string[] }) {
  if (!data) return <p className="text-destructive italic">Keywords data not available</p>;
  const s = data;
  const figUrl = (p: string) => { const f = figures.find((x) => x.startsWith(p + "_")); return f ? reportAPI.getFigureUrl(f) : null; };

  const kwData = (s.top_20_keywords || []).slice(0, 15).map((k: any) => ({ Keyword: k.Keyword, Count: k.Count }));

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-bold border-b-2 border-primary pb-2 text-primary">Keywords Analysis</h2>
      <div className="bg-teal-700 text-white rounded-none border-[3px] border-black shadow-[4px_4px_0_#000] p-4 text-center max-w-xs">
        <span className="text-3xl font-bold block">{(s.total_unique_keywords || 0).toLocaleString()}</span>
        <span className="text-xs opacity-80">Unique Keywords</span>
      </div>

      {kwData.length > 0 && (
        <Card><CardHeader><CardTitle className="text-base">Top Keywords</CardTitle></CardHeader><CardContent><ChartBar data={kwData} xKey="Keyword" yKeys={[{ key: "Count", name: "Frequency" }]} height={400} /></CardContent></Card>
      )}

      {figUrl("21") && <Card><CardHeader><CardTitle className="text-base">Keyword Visualization</CardTitle></CardHeader><CardContent>{/* eslint-disable-next-line @next/next/no-img-element */}<img src={figUrl("21")!} alt="Keywords" className="w-full rounded-none border-[3px] border-black" /></CardContent></Card>}

      {(s.top_20_keywords || []).length > 0 && (
        <Table>
          <TableHeader><TableRow><TableHead>Rank</TableHead><TableHead>Keyword</TableHead><TableHead>Frequency</TableHead></TableRow></TableHeader>
          <TableBody>
            {(s.top_20_keywords || []).map((k: any, i: number) => (<TableRow key={i}><TableCell>{i + 1}</TableCell><TableCell>{k.Keyword}</TableCell><TableCell>{k.Count.toLocaleString()}</TableCell></TableRow>))}
          </TableBody>
        </Table>
      )}
    </div>
  );
}
