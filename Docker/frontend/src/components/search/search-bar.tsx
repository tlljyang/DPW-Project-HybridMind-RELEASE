"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { searchAPI } from "@/lib/api";

interface SearchBarProps {
  onSelectMovie: (id: number) => void;
  onSelectKeyword: (name: string) => void;
}

export function SearchBar({ onSelectMovie, onSelectKeyword }: SearchBarProps) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<{ movies: any[]; keywords: any[] }>({ movies: [], keywords: [] });
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const doSearch = useCallback(async (q: string) => {
    if (q.length < 2) { setOpen(false); return; }
    try {
      const res = await searchAPI.search(q);
      setResults(res);
      setOpen(true);
    } catch { /* ignore */ }
  }, []);

  const onChange = (val: string) => {
    setQuery(val);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => doSearch(val.trim()), 250);
  };

  useEffect(() => {
    const handler = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false); };
    document.addEventListener("click", handler);
    return () => document.removeEventListener("click", handler);
  }, []);

  const highlight = (text: string, q: string) => {
    if (!text || !q) return text;
    const regex = new RegExp(`(${q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")})`, "gi");
    return text.replace(regex, "<mark>$1</mark>");
  };

  const hasResults = results.movies.length > 0 || results.keywords.length > 0;

  return (
    <div ref={ref} className="relative w-full max-w-lg">
      <input
        type="text"
        className="w-full px-4 py-2.5 rounded-none border-[3px] border-black bg-card text-sm outline-none font-bold focus:bg-teal-50 shadow-[4px_4px_0_#000] focus:shadow-[2px_2px_0_#000] transition-all"
        placeholder="Search movie title or keyword..."
        value={query}
        onChange={(e) => onChange(e.target.value)}
        onFocus={() => { if (query.length >= 2 && hasResults) setOpen(true); }}
      />
      {open && (
        <div className="absolute top-full mt-2 left-0 right-0 bg-card border-[3px] border-black rounded-none shadow-[6px_6px_0_#000] max-h-96 overflow-y-auto z-50">
          {results.movies.length > 0 && <div className="px-4 py-2 text-xs uppercase tracking-[2px] text-black font-black border-b-[3px] border-black">Movies</div>}
          {results.movies.map((m) => (
            <button key={m.id} className="flex items-center justify-between w-full px-4 py-2.5 hover:bg-teal-50 transition-colors text-left border-b border-black/20" onClick={() => { setOpen(false); setQuery(""); onSelectMovie(m.id); }}>
              <div><div className="font-bold text-sm" dangerouslySetInnerHTML={{ __html: highlight(m.title, query) }} /><div className="text-xs text-gray-500">{m.release_year || "N/A"} | {(m.genres || []).slice(0, 3).join(", ")}</div></div>
              <span className="text-xs font-black bg-teal-700 text-white px-2 py-0.5 rounded-none border-2 border-black">{m.vote_average || "N/A"}</span>
            </button>
          ))}
          {results.keywords.length > 0 && <div className="px-4 py-2 text-xs uppercase tracking-[2px] text-black font-black border-b-[3px] border-black">Keywords</div>}
          {results.keywords.map((kw) => (
            <button key={kw.name} className="flex items-center justify-between w-full px-4 py-2.5 hover:bg-teal-50 transition-colors text-left border-b border-black/20" onClick={() => { setOpen(false); setQuery(""); onSelectKeyword(kw.name); }}>
              <div><div className="font-bold text-sm" dangerouslySetInnerHTML={{ __html: highlight(kw.name, query) }} /><div className="text-xs text-gray-500">Keyword</div></div>
              <span className="text-xs font-black bg-black text-white px-2 py-0.5 rounded-none border-2 border-black">{kw.count} movies</span>
            </button>
          ))}
          {!hasResults && <div className="px-4 py-6 text-center text-gray-500 italic text-sm">No results found</div>}
        </div>
      )}
    </div>
  );
}
