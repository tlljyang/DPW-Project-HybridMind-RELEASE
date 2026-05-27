"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { ChartBar, ChartPie } from "@/components/charts/recharts-wrappers";
import { reportAPI } from "@/lib/api";

export function LanguageSection({ data, figures }: { data: any; figures: string[] }) {
  if (!data) return <p className="text-destructive italic">Language data not available</p>;
  const s = data;
  const enStats = s.english_vs_non_english_rating || {};
  const figUrl = (p: string) => { const f = figures.find((x) => x.startsWith(p + "_")); return f ? reportAPI.getFigureUrl(f) : null; };

  const langData = (s.top_15_languages || []).map((l: any) => ({ name: l.Language_Name || l.Language, value: l.Count }));
  const countryData = (s.top_15_countries || []).map((c: any) => ({ name: c.Country || c.country, value: c.Count }));

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-bold border-b-2 border-primary pb-2 text-primary">Language & Country</h2>
      <div className="grid grid-cols-2 gap-4">
        <div className="bg-teal-700 text-white rounded-none border-[3px] border-black shadow-[4px_4px_0_#000] p-4 text-center">
          <span className="text-2xl font-bold block">{enStats.english_avg || "N/A"}</span>
          <span className="text-xs opacity-80">English Avg Rating</span>
        </div>
        <div className="bg-teal-700 text-white rounded-none border-[3px] border-black shadow-[4px_4px_0_#000] p-4 text-center">
          <span className="text-2xl font-bold block">{enStats.non_english_avg || "N/A"}</span>
          <span className="text-xs opacity-80">Non-English Avg Rating</span>
        </div>
      </div>

      {langData.length > 0 && (
        <Card><CardHeader><CardTitle className="text-base">Language Distribution</CardTitle></CardHeader><CardContent><ChartPie data={langData.slice(0, 8)} height={400} /></CardContent></Card>
      )}

      {figUrl("18") && <Card><CardHeader><CardTitle className="text-base">Country Distribution</CardTitle></CardHeader><CardContent>{/* eslint-disable-next-line @next/next/no-img-element */}<img src={figUrl("18")!} alt="Countries" className="w-full rounded-none border-[3px] border-black" /></CardContent></Card>}
      {figUrl("19") && <Card><CardHeader><CardTitle className="text-base">English vs Non-English Rating</CardTitle></CardHeader><CardContent>{/* eslint-disable-next-line @next/next/no-img-element */}<img src={figUrl("19")!} alt="En vs Non-En" className="w-full rounded-none border-[3px] border-black" /></CardContent></Card>}

      {(s.top_15_languages || []).length > 0 && (
        <Table>
          <TableHeader><TableRow><TableHead>Rank</TableHead><TableHead>Language</TableHead><TableHead>Count</TableHead></TableRow></TableHeader>
          <TableBody>
            {(s.top_15_languages || []).map((l: any, i: number) => (<TableRow key={i}><TableCell>{i + 1}</TableCell><TableCell>{l.Language_Name || l.Language}</TableCell><TableCell>{l.Count.toLocaleString()}</TableCell></TableRow>))}
          </TableBody>
        </Table>
      )}
    </div>
  );
}
