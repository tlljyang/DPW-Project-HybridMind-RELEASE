"use client";

import { useState, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import { AppHeader } from "@/components/layout/app-header";
import { AppSidebar, type SectionKey } from "@/components/layout/app-sidebar";
import { SearchBar } from "@/components/search/search-bar";
import { MovieDetail } from "@/components/search/movie-detail";
import { KeywordDetail } from "@/components/search/keyword-detail";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { reportAPI, aiSummaryAPI } from "@/lib/api";
import { GenreSection } from "@/components/analysis/genre-section";
import { RatingSection } from "@/components/analysis/rating-section";
import { TimeSection } from "@/components/analysis/time-section";
import { RevenueSection } from "@/components/analysis/revenue-section";
import { CreditsSection } from "@/components/analysis/credits-section";
import { LanguageSection } from "@/components/analysis/language-section";
import { KeywordsSection } from "@/components/analysis/keywords-section";
import { CorrelationSection } from "@/components/analysis/correlation-section";
import { CollectionSection } from "@/components/analysis/collection-section";
import { RegressionPanel } from "@/components/ml/regression-panel";
import { ClassificationPanel } from "@/components/ml/classification-panel";
import { ClusteringPanel } from "@/components/ml/clustering-panel";
import { RecommendationPanel } from "@/components/ml/recommendation-panel";

type DetailView = { type: "movie"; id: number } | { type: "keyword"; name: string } | null;

export default function ResultsPage() {
  const router = useRouter();
  const [summary, setSummary] = useState<Record<string, any> | null>(null);
  const [figures, setFigures] = useState<string[]>([]);
  const [section, setSection] = useState<SectionKey>("genre");
  const [detail, setDetail] = useState<DetailView>(null);
  const [lastSection, setLastSection] = useState<SectionKey>("genre");
  const [aiLoading, setAiLoading] = useState(false);
  const [aiProgress, setAiProgress] = useState(0);
  const [aiLog, setAiLog] = useState<string[]>([]);

  useEffect(() => {
    reportAPI.getReport().then((r) => {
      if (r.success) {
        setSummary(r.summary);
        setFigures(r.figures || []);
      } else {
        router.push("/");
      }
    }).catch(() => router.push("/"));
  }, [router]);

  const changeSection = useCallback((s: SectionKey) => {
    setSection(s);
    setLastSection(s);
    setDetail(null);
  }, []);

  const handleMovieSelect = useCallback((id: number) => setDetail({ type: "movie", id }), []);
  const handleKeywordSelect = useCallback((name: string) => setDetail({ type: "keyword", name }), []);
  const handleBack = useCallback(() => { setDetail(null); }, []);

  const startAISummary = async () => {
    if (aiLoading) return;
    if (!confirm("This will send analysis charts to AI for multimodal analysis. Takes ~10 mins. Continue?")) return;
    setAiLoading(true);
    setAiProgress(0);
    setAiLog([]);
    try {
      const { task_id } = await aiSummaryAPI.start();
      const es = new EventSource(`/api/ai-summary/stream/${task_id}`);
      es.addEventListener("progress", (e) => {
        const data = JSON.parse(e.data);
        setAiProgress(data.progress || 0);
        if (data.image) setAiLog((prev) => [...prev, `[${data.status}] ${data.image}`]);
      });
      es.addEventListener("done", () => {
        es.close();
        setAiLoading(false);
        setAiProgress(100);
        alert("AI Summary PDF generated! Check the reports/pdf directory.");
      });
      es.onerror = () => { es.close(); setAiLoading(false); };
    } catch {
      setAiLoading(false);
    }
  };

  const renderContent = () => {
    if (detail?.type === "movie") return <MovieDetail movieId={detail.id} onBack={handleBack} />;
    if (detail?.type === "keyword") return <KeywordDetail keywordName={detail.name} onBack={handleBack} onSelectMovie={handleMovieSelect} />;

    const s = summary || {};
    const props = { data: s[section], figures };

    switch (section) {
      case "genre": return <GenreSection {...props} />;
      case "rating": return <RatingSection {...props} />;
      case "time": return <TimeSection {...props} />;
      case "revenue": return <RevenueSection {...props} />;
      case "credits": return <CreditsSection {...props} />;
      case "language": return <LanguageSection {...props} />;
      case "keywords": return <KeywordsSection {...props} />;
      case "correlation": return <CorrelationSection {...props} />;
      case "collection": return <CollectionSection {...props} />;
      case "ml-regression": return <RegressionPanel />;
      case "ml-classify": return <ClassificationPanel />;
      case "ml-clustering": return <ClusteringPanel />;
      case "ml-recommend": return <RecommendationPanel />;
      default: return <p className="text-muted-foreground">Section not available</p>;
    }
  };

  if (!summary) return <div className="min-h-screen flex items-center justify-center text-muted-foreground text-lg">Loading report...</div>;

  return (
    <div className="min-h-screen bg-background">
      <AppHeader />
      <div className="max-w-7xl mx-auto px-6 py-5">
        {/* Toolbar */}
        <div className="flex items-center justify-between gap-4 flex-wrap mb-5">
          <h2 className="text-xl font-bold">Analysis Results</h2>
          <SearchBar onSelectMovie={handleMovieSelect} onSelectKeyword={handleKeywordSelect} />
          <div className="flex gap-2">
            <Button variant="outline" onClick={() => router.push("/")}>New Analysis</Button>
            <Button onClick={startAISummary} disabled={aiLoading}>{aiLoading ? "Generating..." : "AI Summary"}</Button>
          </div>
        </div>

        {/* AI Summary Progress */}
        {aiLoading && (
          <Card className="mb-5">
            <CardContent className="pt-5 space-y-3">
              <Progress value={aiProgress} />
              <p className="text-center text-sm text-primary font-semibold">{aiProgress}%</p>
              <div className="bg-black text-teal-400 p-3 rounded-none border-2 border-black font-mono text-[11px] max-h-32 overflow-y-auto">
                {aiLog.map((l, i) => <div key={i}>{l}</div>)}
              </div>
            </CardContent>
          </Card>
        )}

        {/* Main Content */}
        <div className="flex gap-5 min-h-[600px]">
          <AppSidebar activeSection={section} onSectionChange={changeSection} />
          <main className="flex-1 bg-card rounded-none border-[3px] border-black shadow-[4px_4px_0_#000] p-7 min-w-0">
            {renderContent()}
          </main>
        </div>
      </div>
    </div>
  );
}
