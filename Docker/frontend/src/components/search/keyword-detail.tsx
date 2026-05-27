"use client";

import { useEffect, useState } from "react";
import { searchAPI } from "@/lib/api";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";

export function KeywordDetail({ keywordName, onBack, onSelectMovie }: { keywordName: string; onBack: () => void; onSelectMovie: (id: number) => void }) {
  const [kw, setKw] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    searchAPI.getKeywordDetail(keywordName).then((res) => {
      setKw(res.success ? res.keyword : null);
    }).finally(() => setLoading(false));
  }, [keywordName]);

  if (loading) return <div className="text-center py-20 text-gray-500 font-black uppercase tracking-wider">Loading...</div>;
  if (!kw) return <div className="text-center py-20 text-black font-black uppercase">Keyword not found</div>;

  const avgRating = kw.top_movies?.length > 0 ? (kw.top_movies.reduce((s: number, m: any) => s + (m.vote_average || 0), 0) / kw.top_movies.length).toFixed(1) : "N/A";

  return (
    <div className="space-y-5 animate-in fade-in">
      <button onClick={onBack} className="text-black font-black text-sm uppercase tracking-wider hover:underline">&larr; Back to analysis</button>
      <div>
        <h2 className="text-2xl font-black text-black uppercase">{kw.name}</h2>
        <div className="text-sm text-gray-500 font-bold">Keyword | Found in {kw.count} movies</div>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <div className="bg-teal-50 border-2 border-black rounded-none p-3 text-center"><div className="text-xl font-black text-black">{kw.count}</div><div className="text-[10px] uppercase tracking-[1px] text-gray-500">Movie Count</div></div>
        <div className="bg-teal-50 border-2 border-black rounded-none p-3 text-center"><div className="text-xl font-black text-black">{avgRating}</div><div className="text-[10px] uppercase tracking-[1px] text-gray-500">Avg Rating (Top 10)</div></div>
      </div>
      {kw.top_movies?.length > 0 && (
        <>
          <h3 className="text-base font-black uppercase tracking-wider">Top Rated Movies with this Keyword</h3>
          <Table>
            <TableHeader><TableRow><TableHead>Rank</TableHead><TableHead>Title</TableHead><TableHead>Rating</TableHead><TableHead>Year</TableHead></TableRow></TableHeader>
            <TableBody>
              {kw.top_movies.map((m: any, i: number) => (
                <TableRow key={i} className="cursor-pointer" onClick={() => onSelectMovie(m.id)}>
                  <TableCell>{i + 1}</TableCell><TableCell>{m.title}</TableCell><TableCell>{m.vote_average || "N/A"}</TableCell><TableCell>{m.release_year || "N/A"}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </>
      )}
    </div>
  );
}
