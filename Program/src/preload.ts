import { contextBridge, ipcRenderer } from 'electron';

contextBridge.exposeInMainWorld('api', {
    checkPreviousReport: (): Promise<any> => ipcRenderer.invoke('check-previous-report'),
    selectDirectory: (): Promise<string | null> => ipcRenderer.invoke('select-directory'),
    checkDataset: (dirPath: string): Promise<{ valid: boolean; files: string[] }> => ipcRenderer.invoke('check-dataset', dirPath),
    startAnalysis: (datasetDir: string): Promise<any> => ipcRenderer.invoke('start-analysis', datasetDir),
    loadReport: (reportDir: string): Promise<any> => ipcRenderer.invoke('load-report', reportDir),
    getFigurePath: (reportDir: string, filename: string): Promise<string> => ipcRenderer.invoke('get-figure-path', reportDir, filename),
    openExternal: (filePath: string): Promise<void> => ipcRenderer.invoke('open-external', filePath),
    openUrl: (url: string): Promise<void> => ipcRenderer.invoke('open-url', url),
    onProgress: (callback: (data: any) => void) => { ipcRenderer.on('analysis-progress', (_event, data) => callback(data)); },
    search: (reportDir: string, query: string): Promise<any> => ipcRenderer.invoke('search', reportDir, query),
    getMovieDetail: (reportDir: string, movieId: number): Promise<any> => ipcRenderer.invoke('get-movie-detail', reportDir, movieId),
    getKeywordDetail: (reportDir: string, keywordName: string): Promise<any> => ipcRenderer.invoke('get-keyword-detail', reportDir, keywordName),
    // ML APIs
    mlPredict: (command: string, params: Record<string, any>): Promise<any> => ipcRenderer.invoke('ml-predict', command, params),
    mlGetModelInfo: (): Promise<any> => ipcRenderer.invoke('ml-model-info'),
    checkModelsLoaded: (): Promise<{ loaded: boolean; path: string | null }> => ipcRenderer.invoke('check-models-loaded'),
    selectModelsDir: (): Promise<{ success: boolean; path?: string; error?: string }> => ipcRenderer.invoke('select-models-dir'),
    aiSummary: (reportDir: string, apiKey: string): Promise<any> => ipcRenderer.invoke('ai-summary', reportDir, apiKey),
    cancelAiSummary: (): Promise<{ cancelled: boolean }> => ipcRenderer.invoke('cancel-ai-summary'),
    onAISummaryProgress: (callback: (data: any) => void) => {
        const handler = (_event: any, data: any) => callback(data);
        ipcRenderer.on('ai-summary-progress', handler);
        return () => { ipcRenderer.removeListener('ai-summary-progress', handler); };
    },
});
