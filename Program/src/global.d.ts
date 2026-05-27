interface Window {
    api: {
        checkPreviousReport: () => Promise<{ found: boolean; reportDir?: string; figureCount?: number; movieCount?: number; avgRating?: string }>;
        selectDirectory: () => Promise<string | null>;
        checkDataset: (dirPath: string) => Promise<{ valid: boolean; files: string[] }>;
        startAnalysis: (datasetDir: string) => Promise<any>;
        loadReport: (reportDir: string) => Promise<any>;
        getFigurePath: (reportDir: string, filename: string) => Promise<string>;
        openExternal: (filePath: string) => Promise<void>;
        openUrl: (url: string) => Promise<void>;
        onProgress: (callback: (data: any) => void) => void;
        search: (reportDir: string, query: string) => Promise<any>;
        getMovieDetail: (reportDir: string, movieId: number) => Promise<any>;
        getKeywordDetail: (reportDir: string, keywordName: string) => Promise<any>;
        // ML APIs
        mlPredict: (command: string, params: Record<string, any>) => Promise<any>;
        mlGetModelInfo: () => Promise<any>;
        checkModelsLoaded: () => Promise<{ loaded: boolean; path: string | null }>;
        selectModelsDir: () => Promise<{ success: boolean; path?: string; error?: string }>;
        aiSummary: (reportDir: string, apiKey?: string) => Promise<any>;
        cancelAiSummary: () => Promise<{ cancelled: boolean }>;
        onAISummaryProgress: (callback: (data: any) => void) => () => void;
    };
}
