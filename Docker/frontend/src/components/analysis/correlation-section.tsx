"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { reportAPI } from "@/lib/api";

export function CorrelationSection({ data, figures }: { data: any; figures: string[] }) {
  if (!data) return <p className="text-destructive italic">Correlation data not available</p>;
  const s = data;
  const figUrl = (p: string) => { const f = figures.find((x) => x.startsWith(p + "_")); return f ? reportAPI.getFigureUrl(f) : null; };

  const cm = s.correlation_matrix || {};
  const features = Object.keys(cm);
  const pairs: { f1: string; f2: string; val: number }[] = [];
  for (let i = 0; i < features.length; i++) {
    for (let j = i + 1; j < features.length; j++) {
      const val = cm[features[i]][features[j]];
      if (val !== undefined && !isNaN(val)) pairs.push({ f1: features[i], f2: features[j], val });
    }
  }
  pairs.sort((a, b) => Math.abs(b.val) - Math.abs(a.val));

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-bold border-b-2 border-primary pb-2 text-primary">Feature Correlation</h2>

      {figUrl("22") && <Card><CardContent className="pt-6">{/* eslint-disable-next-line @next/next/no-img-element */}<img src={figUrl("22")!} alt="Correlation" className="w-full rounded-none border-[3px] border-black" /></CardContent></Card>}

      {figUrl("24") && <Card><CardHeader><CardTitle className="text-base">Pairplot of Movie Features</CardTitle></CardHeader><CardContent>{/* eslint-disable-next-line @next/next/no-img-element */}<img src={figUrl("24")!} alt="Pairplot" className="w-full rounded-none border-[3px] border-black" /></CardContent></Card>}

      {figUrl("34") && <Card><CardHeader><CardTitle className="text-base">Budget vs Revenue Bubble (size=Vote Count, color=Rating)</CardTitle></CardHeader><CardContent>{/* eslint-disable-next-line @next/next/no-img-element */}<img src={figUrl("34")!} alt="Bubble" className="w-full rounded-none border-[3px] border-black" /></CardContent></Card>}

      {pairs.length > 0 && (
        <>
          <p className="text-muted-foreground">Key correlations:</p>
          <Table>
            <TableHeader><TableRow><TableHead>Feature 1</TableHead><TableHead>Feature 2</TableHead><TableHead>Correlation</TableHead></TableRow></TableHeader>
            <TableBody>
              {pairs.slice(0, 10).map((p, i) => (
                <TableRow key={i}>
                  <TableCell>{p.f1}</TableCell>
                  <TableCell>{p.f2}</TableCell>
                  <TableCell className={p.val > 0 ? "text-teal-700 font-black" : "text-black font-black"}>{p.val.toFixed(3)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </>
      )}
    </div>
  );
}
