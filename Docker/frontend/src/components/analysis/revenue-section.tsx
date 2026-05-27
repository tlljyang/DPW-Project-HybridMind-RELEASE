"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { ChartBar } from "@/components/charts/recharts-wrappers";
import { reportAPI } from "@/lib/api";

export function RevenueSection({ data, figures }: { data: any; figures: string[] }) {
  if (!data) return <p className="text-destructive italic">Revenue data not available</p>;
  const s = data;
  const figUrl = (p: string) => { const f = figures.find((x) => x.startsWith(p + "_")); return f ? reportAPI.getFigureUrl(f) : null; };

  const roiData = (s.top_10_roi || []).map((m: any) => ({ Title: (m.title || "").substring(0, 20), ROI: m.roi || 0 }));

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-bold border-b-2 border-primary pb-2 text-primary">Revenue & ROI</h2>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <StatCard value={(s.movies_with_budget_revenue || 0).toLocaleString()} label="Movies w/ Budget & Revenue" />
        <StatCard value={`$${((s.avg_budget || 0) / 1e6).toFixed(1)}M`} label="Avg Budget" />
        <StatCard value={`$${((s.avg_revenue || 0) / 1e6).toFixed(1)}M`} label="Avg Revenue" />
        <StatCard value={`${(s.avg_roi || 0).toFixed(1)}x`} label="Avg ROI" />
      </div>

      {figUrl("11") && <Card><CardHeader><CardTitle className="text-base">Budget vs Revenue</CardTitle></CardHeader><CardContent>{/* eslint-disable-next-line @next/next/no-img-element */}<img src={figUrl("11")!} alt="Budget vs Revenue" className="w-full rounded-none border-[3px] border-black" /></CardContent></Card>}

      {roiData.length > 0 && (
        <Card>
          <CardHeader><CardTitle className="text-base">Top 10 ROI Movies</CardTitle></CardHeader>
          <CardContent><ChartBar data={roiData} xKey="Title" yKeys={[{ key: "ROI", name: "ROI (x)", color: "#0f766e" }]} height={350} /></CardContent>
        </Card>
      )}

      {figUrl("13") && <Card><CardHeader><CardTitle className="text-base">Top 10 Revenue Movies</CardTitle></CardHeader><CardContent>{/* eslint-disable-next-line @next/next/no-img-element */}<img src={figUrl("13")!} alt="Revenue" className="w-full rounded-none border-[3px] border-black" /></CardContent></Card>}
      {figUrl("14") && <Card><CardHeader><CardTitle className="text-base">Average Revenue by Genre</CardTitle></CardHeader><CardContent>{/* eslint-disable-next-line @next/next/no-img-element */}<img src={figUrl("14")!} alt="Revenue Genre" className="w-full rounded-none border-[3px] border-black" /></CardContent></Card>}

      {figUrl("25") && <Card><CardHeader><CardTitle className="text-base">Budget vs Revenue (colored by Decade)</CardTitle></CardHeader><CardContent>{/* eslint-disable-next-line @next/next/no-img-element */}<img src={figUrl("25")!} alt="Budget vs Revenue by Decade" className="w-full rounded-none border-[3px] border-black" /></CardContent></Card>}

      {figUrl("28") && <Card><CardHeader><CardTitle className="text-base">Rating vs Revenue: Does High Rating = High Revenue?</CardTitle></CardHeader><CardContent>{/* eslint-disable-next-line @next/next/no-img-element */}<img src={figUrl("28")!} alt="Rating vs Revenue" className="w-full rounded-none border-[3px] border-black" /></CardContent></Card>}

      {figUrl("29") && <Card><CardHeader><CardTitle className="text-base">Genre x Budget x Revenue Interaction</CardTitle></CardHeader><CardContent>{/* eslint-disable-next-line @next/next/no-img-element */}<img src={figUrl("29")!} alt="Genre Budget Revenue" className="w-full rounded-none border-[3px] border-black" /></CardContent></Card>}

      {figUrl("30") && <Card><CardHeader><CardTitle className="text-base">Inflation-Adjusted Budget & Revenue Trends</CardTitle></CardHeader><CardContent>{/* eslint-disable-next-line @next/next/no-img-element */}<img src={figUrl("30")!} alt="Inflation Adjusted" className="w-full rounded-none border-[3px] border-black" /></CardContent></Card>}

      {s.top_10_roi && (
        <Table>
          <TableHeader><TableRow><TableHead>Title</TableHead><TableHead>Budget</TableHead><TableHead>Revenue</TableHead><TableHead>ROI</TableHead></TableRow></TableHeader>
          <TableBody>
            {s.top_10_roi.map((m: any, i: number) => (<TableRow key={i}><TableCell>{m.title}</TableCell><TableCell>${(m.budget || 0).toLocaleString()}</TableCell><TableCell>${(m.revenue || 0).toLocaleString()}</TableCell><TableCell>{m.roi}x</TableCell></TableRow>))}
          </TableBody>
        </Table>
      )}
    </div>
  );
}

function StatCard({ value, label }: { value: string; label: string }) {
  return <div className="bg-teal-700 text-white rounded-none border-[3px] border-black shadow-[4px_4px_0_#000] p-4 text-center"><span className="text-2xl font-bold block">{value}</span><span className="text-xs opacity-80">{label}</span></div>;
}
