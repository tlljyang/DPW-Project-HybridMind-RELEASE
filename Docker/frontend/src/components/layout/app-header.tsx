"use client";

import { cn } from "@/lib/utils";
import { Film, Star, Calendar, DollarSign, Users, Globe, Tag, BarChart3, BookOpen, TrendingUp, Target, Dice5, Sparkles } from "lucide-react";

export type SectionKey =
  | "genre" | "rating" | "time" | "revenue" | "credits" | "language" | "keywords" | "correlation" | "collection"
  | "ml-regression" | "ml-classify" | "ml-clustering" | "ml-recommend";

interface AppSidebarProps {
  activeSection: SectionKey;
  onSectionChange: (section: SectionKey) => void;
}

const analysisSections: { key: SectionKey; label: string; icon: React.ReactNode }[] = [
  { key: "genre", label: "Genre Analysis", icon: <Film className="w-4 h-4" /> },
  { key: "rating", label: "Rating Analysis", icon: <Star className="w-4 h-4" /> },
  { key: "time", label: "Time Trends", icon: <Calendar className="w-4 h-4" /> },
  { key: "revenue", label: "Revenue & ROI", icon: <DollarSign className="w-4 h-4" /> },
  { key: "credits", label: "Cast & Crew", icon: <Users className="w-4 h-4" /> },
  { key: "language", label: "Language & Country", icon: <Globe className="w-4 h-4" /> },
  { key: "keywords", label: "Keywords", icon: <Tag className="w-4 h-4" /> },
  { key: "correlation", label: "Correlation", icon: <BarChart3 className="w-4 h-4" /> },
  { key: "collection", label: "Collections", icon: <BookOpen className="w-4 h-4" /> },
];

const mlSections: { key: SectionKey; label: string; icon: React.ReactNode }[] = [
  { key: "ml-regression", label: "Revenue Prediction", icon: <TrendingUp className="w-4 h-4" /> },
  { key: "ml-classify", label: "Success Prediction", icon: <Target className="w-4 h-4" /> },
  { key: "ml-clustering", label: "Movie Clustering", icon: <Dice5 className="w-4 h-4" /> },
  { key: "ml-recommend", label: "Recommendations", icon: <Sparkles className="w-4 h-4" /> },
];

export function AppSidebar({ activeSection, onSectionChange }: AppSidebarProps) {
  return (
    <nav className="w-60 shrink-0 bg-card rounded-none border-[3px] border-black shadow-[4px_4px_0_#000] p-5 sticky top-5 self-start">
      <h3 className="text-xs uppercase tracking-[2px] text-teal-700 font-black mb-3 pb-2 border-b-[3px] border-black">Analysis</h3>
      <ul className="space-y-1">
        {analysisSections.map((s) => (
          <li key={s.key}>
            <button
              onClick={() => onSectionChange(s.key)}
              className={cn(
                "flex items-center gap-2 w-full text-left px-3 py-2 rounded-none text-sm font-bold transition-all border-l-[3px]",
                activeSection === s.key
                  ? "bg-black text-white border-l-teal-500"
                  : "text-black hover:bg-teal-50 border-l-transparent hover:border-l-black"
              )}
            >
              {s.icon}
              {s.label}
            </button>
          </li>
        ))}
      </ul>
      <h3 className="text-xs uppercase tracking-[2px] text-teal-700 font-black mt-4 mb-3 pb-2 border-b-[3px] border-black">Machine Learning</h3>
      <ul className="space-y-1">
        {mlSections.map((s) => (
          <li key={s.key}>
            <button
              onClick={() => onSectionChange(s.key)}
              className={cn(
                "flex items-center gap-2 w-full text-left px-3 py-2 rounded-none text-sm font-bold transition-all border-l-[3px]",
                activeSection === s.key
                  ? "bg-black text-white border-l-teal-500"
                  : "text-black hover:bg-teal-50 border-l-transparent hover:border-l-black"
              )}
            >
              {s.icon}
              {s.label}
            </button>
          </li>
        ))}
      </ul>
    </nav>
  );
}
