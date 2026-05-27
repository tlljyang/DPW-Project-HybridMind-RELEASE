"use client";

import { useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Checkbox } from "@/components/ui/checkbox";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { mlAPI } from "@/lib/api";

const ML_GENRES = ["Action","Adventure","Animation","Comedy","Crime","Documentary","Drama","Family","Fantasy","Foreign","History","Horror","Music","Mystery","Romance","Science Fiction","TV Movie","Thriller","War","Western"];
const ML_LANGUAGES = [{ code: "en", name: "English" },{ code: "fr", name: "French" },{ code: "it", name: "Italian" },{ code: "ja", name: "Japanese" },{ code: "de", name: "German" },{ code: "es", name: "Spanish" },{ code: "ru", name: "Russian" },{ code: "hi", name: "Hindi" },{ code: "ko", name: "Korean" },{ code: "zh", name: "Chinese" }];

interface MLFormProps {
  showVote?: boolean;
  showPopularity?: boolean;
  params: Record<string, any>;
  onParamsChange: (params: Record<string, any>) => void;
}

export function MLForm({ showVote = true, showPopularity = true, params, onParamsChange }: MLFormProps) {
  const update = (key: string, value: any) => onParamsChange({ ...params, [key]: value });
  const toggleGenre = (genre: string) => {
    const current: string[] = params.genres || [];
    const next = current.includes(genre) ? current.filter((g) => g !== genre) : [...current, genre];
    update("genres", next);
  };

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 p-5 bg-teal-50 rounded-none border-[3px] border-black">
      <div className="space-y-1"><Label className="text-xs uppercase tracking-wider font-black">Budget ($)</Label><Input type="number" value={params.budget || 50000000} onChange={(e) => update("budget", parseFloat(e.target.value) || 0)} step={1000000} min={0} /></div>
      <div className="space-y-1"><Label className="text-xs uppercase tracking-wider font-black">Runtime (min)</Label><Input type="number" value={params.runtime || 120} onChange={(e) => update("runtime", parseFloat(e.target.value) || 100)} min={1} max={400} /></div>
      {showVote && (
        <>
          <div className="space-y-1"><Label className="text-xs uppercase tracking-wider font-black">Vote Average</Label><Input type="number" value={params.vote_average || 6.5} onChange={(e) => update("vote_average", parseFloat(e.target.value) || 6.5)} step={0.1} min={0} max={10} /></div>
          <div className="space-y-1"><Label className="text-xs uppercase tracking-wider font-black">Vote Count</Label><Input type="number" value={params.vote_count || 500} onChange={(e) => update("vote_count", parseFloat(e.target.value) || 500)} step={100} min={0} /></div>
        </>
      )}
      {showPopularity && (
        <div className="space-y-1"><Label className="text-xs uppercase tracking-wider font-black">Popularity</Label><Input type="number" value={params.popularity || 10} onChange={(e) => update("popularity", parseFloat(e.target.value) || 10)} step={1} min={0} /></div>
      )}
      <div className="space-y-1"><Label className="text-xs uppercase tracking-wider font-black">Release Year</Label><Input type="number" value={params.release_year || 2020} onChange={(e) => update("release_year", parseFloat(e.target.value) || 2020)} min={1900} max={2030} /></div>
      <div className="space-y-1"><Label className="text-xs uppercase tracking-wider font-black">Release Month</Label>
        <Select value={String(params.release_month || 6)} onValueChange={(v) => update("release_month", parseInt(v))}>
          <SelectTrigger><SelectValue /></SelectTrigger>
          <SelectContent>{Array.from({ length: 12 }, (_, i) => i + 1).map((m) => (<SelectItem key={m} value={String(m)}>{m}</SelectItem>))}</SelectContent>
        </Select>
      </div>
      <div className="space-y-1"><Label className="text-xs uppercase tracking-wider font-black">Language</Label>
        <Select value={params.original_language || "en"} onValueChange={(v) => update("original_language", v)}>
          <SelectTrigger><SelectValue /></SelectTrigger>
          <SelectContent>{ML_LANGUAGES.map((l) => (<SelectItem key={l.code} value={l.code}>{l.name}</SelectItem>))}</SelectContent>
        </Select>
      </div>
      <div className="col-span-full space-y-1">
        <Label className="text-xs uppercase tracking-wider font-black">Genres</Label>
        <div className="flex flex-wrap gap-2">
          {ML_GENRES.map((g) => (
            <label key={g} className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-none text-xs cursor-pointer border-2 transition-colors font-bold ${(params.genres || []).includes(g) ? "bg-black border-black text-white" : "bg-white border-black"}`}>
              <Checkbox checked={(params.genres || []).includes(g)} onCheckedChange={() => toggleGenre(g)} className="hidden" />
              {g}
            </label>
          ))}
        </div>
      </div>
    </div>
  );
}

export const defaultMLParams = {
  budget: 50000000, runtime: 120, vote_average: 6.5, vote_count: 500,
  popularity: 10, release_year: 2020, release_month: 6, original_language: "en",
  genres: ["Drama", "Comedy"],
};

export function PredictionCard({ title, value, detail, variant }: { title: string; value: string; detail?: string; variant?: "success" | "flop" | "default" }) {
  const borderColor = variant === "success" ? "border-teal-700 bg-teal-50" : variant === "flop" ? "border-black bg-gray-100" : "border-black bg-teal-50";
  return (
    <div className={`rounded-none border-[3px] p-4 text-center transition-all hover:shadow-[4px_4px_0_#000] ${borderColor}`}>
      <div className="text-xs font-black text-black uppercase tracking-wider mb-2">{title}</div>
      <div className="text-2xl font-black text-black mb-1">{value}</div>
      {detail && <div className="text-[11px] text-gray-500 leading-tight">{detail}</div>}
    </div>
  );
}

export function MLFigures({ category }: { category: string }) {
  const [figures, setFigures] = useState<{ title: string; path: string }[]>([]);

  useEffect(() => {
    mlAPI.getFigures(category).then((res) => {
      if (res.success && res.figures) setFigures(res.figures);
    }).catch(() => {});
  }, [category]);

  if (figures.length === 0) return null;

  return (
    <div className="mt-8 space-y-4">
      <h3 className="text-lg font-bold border-b-2 border-primary pb-2">Model Training Visualizations</h3>
      <div className="grid grid-cols-1 gap-4">
        {figures.map((fig) => (
          <Card key={fig.path}>
            <CardHeader><CardTitle className="text-base">{fig.title}</CardTitle></CardHeader>
            <CardContent>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={mlAPI.getFigureUrl(fig.path)} alt={fig.title} className="w-full rounded-none border-[3px] border-black" />
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
