"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { AppHeader } from "@/components/layout/app-header";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { analysisAPI, reportAPI } from "@/lib/api";

export default function HomePage() {
  const router = useRouter();
  const [datasetInfo, setDatasetInfo] = useState<{ valid: boolean; files: string[] } | null>(null);
  const [hasReport, setHasReport] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [progress, setProgress] = useState(0);
  const [progressMsg, setProgressMsg] = useState("");
  const [logs, setLogs] = useState<string[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    analysisAPI.getDatasetInfo().then(setDatasetInfo).catch(() => {});
    reportAPI.getReport().then((r) => setHasReport(r.success)).catch(() => {});
  }, []);

  const startAnalysis = async () => {
    setAnalyzing(true);
    setProgress(0);
    setLogs([]);
    setError("");
    try {
      const { task_id } = await analysisAPI.startAnalysis();

      const eventSource = new EventSource(`/api/analysis/stream/${task_id}`);
      eventSource.addEventListener("progress", (e) => {
        const data = JSON.parse(e.data);
        const pct = data.total > 0 ? Math.round((data.current / data.total) * 100) : 0;
        setProgress(pct);
        setProgressMsg(data.message || "");
        setLogs((prev) => [...prev, data.message || ""]);
      });
      eventSource.addEventListener("done", (e) => {
        eventSource.close();
        const data = JSON.parse(e.data);
        if (data.result?.success) {
          setProgress(100);
          setProgressMsg("Analysis complete!");
          setTimeout(() => router.push("/results"), 1000);
        } else {
          setError(data.result?.error || "Analysis failed");
          setAnalyzing(false);
        }
      });
      eventSource.onerror = () => {
        eventSource.close();
        // Fallback: poll
        const poll = setInterval(async () => {
          try {
            const status = await analysisAPI.getStatus(task_id);
            if (status.status === "SUCCESS") {
              clearInterval(poll);
              if (status.result?.success) {
                setProgress(100);
                setTimeout(() => router.push("/results"), 1000);
              } else {
                setError(status.result?.error || "Analysis failed");
                setAnalyzing(false);
              }
            }
          } catch { clearInterval(poll); }
        }, 2000);
      };
    } catch (e: any) {
      setError(e.message);
      setAnalyzing(false);
    }
  };

  return (
    <div className="min-h-screen bg-background">
      <AppHeader />
      <div className="max-w-3xl mx-auto px-6 py-10 space-y-6">
        {/* Dataset Info Card */}
        <Card>
          <CardHeader>
            <div className="flex items-center gap-3">
              <span className="inline-flex items-center justify-center w-9 h-9 rounded-none bg-teal-700 text-white font-black border-2 border-black">1</span>
              <CardTitle className="text-xl">Dataset Status</CardTitle>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            {datasetInfo === null ? (
              <p className="text-muted-foreground">Loading...</p>
            ) : datasetInfo.valid ? (
              <>
                <div className="bg-teal-50 border-[3px] border-black rounded-none p-4">
                  <h3 className="text-black font-black text-sm uppercase tracking-wider">Valid Dataset Found</h3>
                  <div className="flex flex-wrap gap-2 mt-2">
                    {datasetInfo.files.map((f) => (<span key={f} className="px-2.5 py-1 bg-white rounded-none text-xs border-2 border-black font-bold">{f}</span>))}
                  </div>
                </div>
                <div className="flex gap-3">
                  <Button onClick={startAnalysis} disabled={analyzing}>
                    {analyzing ? "Analyzing..." : "Run Analysis"}
                  </Button>
                  {hasReport && (
                    <Button variant="outline" onClick={() => router.push("/results")}>
                      View Results
                    </Button>
                  )}
                </div>
              </>
            ) : (
              <div className="bg-red-50 border-[3px] border-black rounded-none p-4">
                <h3 className="text-black font-black text-sm uppercase tracking-wider">No Dataset Found</h3>
                <p className="text-xs text-gray-600 mt-1">Make sure movies_metadata.csv exists in the mounted data directory.</p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Progress Card */}
        {analyzing && (
          <Card>
            <CardHeader>
              <div className="flex items-center gap-3">
                <span className="inline-flex items-center justify-center w-9 h-9 rounded-none bg-teal-700 text-white font-black border-2 border-black">2</span>
                <CardTitle className="text-xl">Analysis in Progress</CardTitle>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              <Progress value={progress} />
              <p className="text-center font-semibold text-primary">{progress}% - {progressMsg}</p>
              <div className="bg-black text-teal-400 p-4 rounded-none font-mono text-xs max-h-48 overflow-y-auto leading-relaxed">
                {logs.map((l, i) => (<div key={i} className="animate-in fade-in">{l}</div>))}
              </div>
            </CardContent>
          </Card>
        )}

        {/* Error Card */}
        {error && (
          <Card className="border-l-[6px] border-l-black">
            <CardHeader><CardTitle className="text-xl text-black uppercase">Analysis Failed</CardTitle></CardHeader>
            <CardContent>
              <pre className="bg-black text-teal-400 p-4 rounded-none overflow-auto text-xs border-2 border-black">{error}</pre>
              <Button className="mt-4" onClick={() => { setError(""); setAnalyzing(false); }}>Try Again</Button>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}
