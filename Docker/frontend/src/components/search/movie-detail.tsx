"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { searchAPI } from "@/lib/api";

export function MovieDetail({ movieId, onBack }: { movieId: number; onBack: () => void }) {
  const [movie, setMovie] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    searchAPI.getMovieDetail(movieId).then((res) => {
      setMovie(res.success ? res.movie : null);
    }).finally(() => setLoading(false));
  }, [movieId]);

  if (loading) return <div className="text-center py-20 text-muted-foreground">Loading...</div>;
  if (!movie) return <div className="text-center py-20 text-destructive">Movie not found</div>;

  const encodedTitle = encodeURIComponent(movie.title);

  return (
    <div className="space-y-5 animate-in fade-in">
      <button onClick={onBack} className="text-primary font-semibold text-sm hover:underline">&larr; Back to analysis</button>
      <div className="flex items-start gap-4 flex-wrap">
        <div>
          <div className="flex items-center gap-3 flex-wrap">
            <h2 className="text-2xl font-bold text-primary">{movie.title}</h2>
            <div className="flex gap-2">
              <a href={`https://www.imdb.com/find/?q=${encodedTitle}`} target="_blank" rel="noopener noreferrer" className="px-3 py-1 bg-teal-700 text-white rounded-none border-2 border-black text-xs font-black uppercase shadow-[3px_3px_0_#000] hover:shadow-[4px_4px_0_#000] hover:translate-x-[-1px] hover:translate-y-[-1px] transition-all">IMDB</a>
              <a href={`https://www.themoviedb.org/search?query=${encodedTitle}`} target="_blank" rel="noopener noreferrer" className="px-3 py-1 bg-black text-white rounded-none border-2 border-black text-xs font-black uppercase shadow-[3px_3px_0_#0d9488] hover:shadow-[4px_4px_0_#0d9488] hover:translate-x-[-1px] hover:translate-y-[-1px] transition-all">TMDB</a>
            </div>
          </div>
          <div className="text-sm text-muted-foreground mt-1">
            {movie.original_title && movie.original_title !== movie.title && `${movie.original_title} | `}
            {movie.release_date || "Unknown date"}
            {movie.runtime && ` | ${movie.runtime} min`}
            {movie.original_language && ` | ${movie.original_language.toUpperCase()}`}
            {movie.status && ` | ${movie.status}`}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
        <StatBox value={`${movie.vote_average || "N/A"}`} label="Rating" />
        <StatBox value={(movie.vote_count || 0).toLocaleString()} label="Votes" />
        <StatBox value={movie.popularity || "N/A"} label="Popularity" />
        {movie.budget && <StatBox value={`$${(movie.budget / 1e6).toFixed(1)}M`} label="Budget" />}
        {movie.revenue && <StatBox value={`$${(movie.revenue / 1e6).toFixed(1)}M`} label="Revenue" />}
        {movie.roi && <StatBox value={`${movie.roi}x`} label="ROI" />}
        {movie.profit && <StatBox value={`$${(movie.profit / 1e6).toFixed(1)}M`} label="Profit" />}
      </div>

      {movie.genres?.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {movie.genres.map((g: string) => (<span key={g} className="px-3 py-1 bg-black text-white rounded-none text-xs font-black uppercase border-2 border-black">{g}</span>))}
        </div>
      )}

      {movie.overview && <div className="bg-teal-50 p-4 rounded-none border-2 border-black text-sm text-gray-600 italic">&ldquo;{movie.overview}&rdquo;</div>}
    </div>
  );
}

function StatBox({ value, label }: { value: string; label: string }) {
  return <div className="bg-teal-50 border-2 border-black rounded-none p-3 text-center"><div className="text-xl font-black text-black">{value}</div><div className="text-[10px] uppercase tracking-[1px] text-gray-500 mt-0.5">{label}</div></div>;
}
