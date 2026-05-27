import { ipcMain, dialog, shell, BrowserWindow } from 'electron';
import * as path from 'path';
import * as fs from 'fs';
import { spawn } from 'child_process';
import { pathToFileURL, getAnalyzeScriptPath, getChartsDir } from './utils';
import { findPython } from './python-finder';
import { loadSearchIndex, fuzzyMatch } from './search';
import type { MovieEntry, KeywordEntry } from './search';

function loadAigcConfig(): { api_key: string; api_url: string; model_endpoint: string; model_display_name: string } {
    const defaults = {
        api_key: '',
        api_url: '',
        model_endpoint: '',
        model_display_name: '',
    };
    const exeDir = path.dirname(process.execPath);
    const searchPaths = [
        path.join(exeDir, 'AIGC.yaml'),
        path.join(process.resourcesPath || '', 'AIGC.yaml'),
        path.join(__dirname, 'AIGC.yaml'),
    ];
    for (const yamlPath of searchPaths) {
        if (!fs.existsSync(yamlPath)) continue;
        try {
            const text = fs.readFileSync(yamlPath, 'utf-8');
            for (const line of text.split('\n')) {
                const trimmed = line.trim();
                if (trimmed.startsWith('api_key:')) {
                    defaults.api_key = trimmed.split(':', 2)[1].trim().replace(/^["']|["']$/g, '');
                } else if (trimmed.startsWith('api_url:')) {
                    defaults.api_url = trimmed.split(':', 2)[1].trim().replace(/^["']|["']$/g, '');
                } else if (trimmed.startsWith('model_endpoint:')) {
                    defaults.model_endpoint = trimmed.split(':', 2)[1].trim().replace(/^["']|["']$/g, '');
                } else if (trimmed.startsWith('model_display_name:')) {
                    defaults.model_display_name = trimmed.split(':', 2)[1].trim().replace(/^["']|["']$/g, '');
                }
            }
            break;
        } catch { continue; }
    }
    return defaults;
}

function getPredictScriptPath(): string {
    const bundled = path.join(process.resourcesPath, 'predict.py');
    if (fs.existsSync(bundled)) return bundled;
    const dev = path.join(__dirname, '..', '..', 'Model-Script', 'predict.py');
    if (fs.existsSync(dev)) return path.resolve(dev);
    return path.join(__dirname, 'predict.py');
}

function getProjectRoot(): string {
    if (process.env.PORTABLE_EXECUTABLE_DIR) {
        return process.env.PORTABLE_EXECUTABLE_DIR;
    }
    return path.join(__dirname, '..', '..');
}

function getReportDir(): string {
    return path.join(getProjectRoot(), 'Analysis-Report');
}

function getPythonEnv(): Record<string, string | undefined> {
    const projectRoot = getProjectRoot();
    const chartsDir = getChartsDir();
    const analyzeDir = path.dirname(getAnalyzeScriptPath());
    const existingPythonPath = process.env.PYTHONPATH || '';
    const pythonPathParts = [analyzeDir, chartsDir, existingPythonPath].filter(Boolean);
    return {
        ...process.env,
        MPLBACKEND: 'Agg',
        PYTHONPATH: pythonPathParts.join(path.delimiter),
        MODEL_DIR: storedModelsDir || path.join(projectRoot, 'Models'),
        DATA_DIR: storedDatasetDir || undefined,
    };
}

let storedDatasetDir: string | null = null;
let storedModelsDir: string | null = null;

function findPreviousReport(): string | null {
    const reportDir = getReportDir();
    if (fs.existsSync(path.join(reportDir, 'analysis_summary.json'))) {
        return reportDir;
    }
    const candidates = [
        path.join(__dirname, '..', '..', 'Analysis-Report'),
        path.join(process.cwd(), 'Analysis-Report'),
    ];
    for (const dir of candidates) {
        const resolved = path.resolve(dir);
        if (fs.existsSync(path.join(resolved, 'analysis_summary.json'))) {
            return resolved;
        }
    }
    return null;
}

export function registerIpcHandlers(getMainWindow: () => BrowserWindow | null): void {
    ipcMain.handle('check-previous-report', async () => {
        const reportDir = findPreviousReport();
        if (!reportDir) return { found: false };
        try {
            const jsonStr = fs.readFileSync(path.join(reportDir, 'analysis_summary.json'), 'utf-8');
            const sanitized = jsonStr.replace(/:\s*NaN\s*([,}\]])/g, ': null$1').replace(/:\s*Infinity\s*([,}\]])/g, ': null$1').replace(/:\s*-Infinity\s*([,}\]])/g, ': null$1');
            const summary = JSON.parse(sanitized);
            const figures = fs.readdirSync(reportDir).filter(f => f.endsWith('.png')).sort();
            const movieCount = summary?.rating?.total_movies || 0;
            const avgRating = summary?.rating?.vote_average_stats?.mean || 'N/A';
            return { found: true, reportDir, figureCount: figures.length, movieCount, avgRating };
        } catch {
            return { found: false };
        }
    });

    ipcMain.handle('select-directory', async () => {
        const result = await dialog.showOpenDialog(getMainWindow()!, {
            properties: ['openDirectory'],
            title: 'Select Dataset Directory',
        });
        if (result.canceled) return null;
        return result.filePaths[0];
    });

    ipcMain.handle('check-dataset', async (_event, dirPath: string) => {
        const requiredFile = 'movies_metadata.csv';
        const filePath = path.join(dirPath, requiredFile);
        const exists = fs.existsSync(filePath);
        const files = exists ? fs.readdirSync(dirPath).filter(f => f.endsWith('.csv')) : [];
        return { valid: exists, files };
    });

    ipcMain.handle('start-analysis', async (_event, datasetDir: string) => {
        storedDatasetDir = datasetDir;
        const outputDir = getReportDir();
        fs.mkdirSync(outputDir, { recursive: true });

        const pythonBin = findPython();
        const scriptPath = getAnalyzeScriptPath();

        return new Promise((resolve) => {
            const useShell = !path.isAbsolute(pythonBin) && process.platform === 'win32';
            const proc = spawn(pythonBin, [scriptPath, datasetDir, outputDir], {
                env: getPythonEnv(),
                shell: useShell,
            });

            let stdout = '';
            let stderr = '';

            proc.stdout.on('data', (data: Buffer) => {
                const text = data.toString();
                stdout += text;
                const lines = text.split('\n').filter(l => l.trim());
                for (const line of lines) {
                    const match = line.match(/\[(\d+\.?\d*)\/(\d+)\]/);
                    if (match) {
                        getMainWindow()?.webContents.send('analysis-progress', {
                            current: parseFloat(match[1]),
                            total: parseInt(match[2]),
                            message: line,
                        });
                    } else if (line.includes('Done')) {
                        getMainWindow()?.webContents.send('analysis-progress', {
                            current: 9,
                            total: 9,
                            message: 'Analysis complete!',
                        });
                    }
                }
            });

            proc.stderr.on('data', (data: Buffer) => {
                stderr += data.toString();
            });

            proc.on('close', (code: number | null) => {
                if (code === 0) {
                    try {
                        const lastLine = stdout.trim().split('\n').pop();
                        const result = JSON.parse(lastLine!);
                        resolve({ success: true, ...result });
                    } catch {
                        resolve({ success: true, outputDir, stdout });
                    }
                } else {
                    resolve({ success: false, error: stderr || stdout, exitCode: code });
                }
            });
        });
    });

    ipcMain.handle('load-report', async (_event, reportDir: string) => {
        try {
            const jsonPath = path.join(reportDir, 'analysis_summary.json');

            let summary: Record<string, any> | null = null;

            if (fs.existsSync(jsonPath)) {
                const jsonStr = fs.readFileSync(jsonPath, 'utf-8');
                const sanitized = jsonStr.replace(/:\s*NaN\s*([,}\]])/g, ': null$1').replace(/:\s*Infinity\s*([,}\]])/g, ': null$1').replace(/:\s*-Infinity\s*([,}\]])/g, ': null$1');
                summary = JSON.parse(sanitized);
            }

            const figures = fs.existsSync(reportDir) ? fs.readdirSync(reportDir).filter(f => f.endsWith('.png')).sort() : [];

            return { summary, figures, reportDir };
        } catch (err: any) {
            return { summary: null, figures: [], reportDir, error: err.message };
        }
    });

    ipcMain.handle('get-figure-path', async (_event, reportDir: string, filename: string) => {
        const fullPath = path.join(reportDir, filename);
        return pathToFileURL(fullPath);
    });

    ipcMain.handle('open-external', async (_event, filePath: string) => {
        await shell.openPath(path.resolve(filePath));
    });

    ipcMain.handle('open-url', async (_event, url: string) => {
        await shell.openExternal(url);
    });

    ipcMain.handle('search', async (_event, reportDir: string, query: string) => {
        if (!query || query.trim().length === 0) return { movies: [], keywords: [] };
        const index = loadSearchIndex(reportDir);
        if (!index) return { movies: [], keywords: [] };

        const q = query.trim();
        const matchedMovies: MovieEntry[] = [];
        for (const m of index.movies) {
            if (fuzzyMatch(m.title, q) || fuzzyMatch(m.original_title, q)) {
                matchedMovies.push(m);
            }
            if (matchedMovies.length >= 20) break;
        }
        matchedMovies.sort((a, b) => (b.vote_count || 0) - (a.vote_count || 0));

        const matchedKeywords: KeywordEntry[] = [];
        for (const kw of index.keywords) {
            if (fuzzyMatch(kw.name, q)) {
                matchedKeywords.push(kw);
            }
            if (matchedKeywords.length >= 10) break;
        }

        return { movies: matchedMovies, keywords: matchedKeywords };
    });

    ipcMain.handle('get-movie-detail', async (_event, reportDir: string, movieId: number) => {
        const index = loadSearchIndex(reportDir);
        if (!index) return null;
        return index.movies.find(m => m.id === movieId) || null;
    });

    ipcMain.handle('get-keyword-detail', async (_event, reportDir: string, keywordName: string) => {
        const index = loadSearchIndex(reportDir);
        if (!index) return null;
        return index.keywords.find(kw => kw.name === keywordName) || null;
    });

    // ===================== ML Models Import =====================

    ipcMain.handle('check-models-loaded', async () => {
        return { loaded: storedModelsDir !== null, path: storedModelsDir };
    });

    ipcMain.handle('select-models-dir', async () => {
        const result = await dialog.showOpenDialog(getMainWindow()!, {
            properties: ['openDirectory'],
            title: 'Select Models Directory',
        });
        if (result.canceled) return { success: false, error: 'Cancelled' };
        const dir = result.filePaths[0];
        const hasRegression = fs.existsSync(path.join(dir, 'Regression'));
        const hasFeatureMeta = fs.existsSync(path.join(dir, 'feature_metadata.json'));
        if (!hasRegression && !hasFeatureMeta) {
            return { success: false, error: 'Invalid Models directory. Expected Regression/ or feature_metadata.json.' };
        }
        storedModelsDir = dir;
        return { success: true, path: dir };
    });

    // ===================== ML APIs =====================

    ipcMain.handle('ml-predict', async (_event, command: string, params: Record<string, any>) => {
        const pythonBin = findPython();
        const scriptPath = getPredictScriptPath();
        const jsonInput = JSON.stringify(params);

        return new Promise((resolve) => {
            const useShell = !path.isAbsolute(pythonBin) && process.platform === 'win32';
            const args = useShell
                ? [`"${pythonBin}"`, `"${scriptPath}"`, command, jsonInput]
                : [scriptPath, command, jsonInput];
            const proc = spawn(pythonBin, args, {
                env: getPythonEnv(),
                shell: useShell,
            });

            let stdout = '';
            let stderr = '';

            proc.stdout.on('data', (data: Buffer) => {
                stdout += data.toString();
            });

            proc.stderr.on('data', (data: Buffer) => {
                stderr += data.toString();
            });

            proc.on('close', (code: number | null) => {
                try {
                    const result = JSON.parse(stdout.trim());
                    resolve(result);
                } catch {
                    resolve({ success: false, error: stderr || stdout || `Process exited with code ${code}` });
                }
            });
        });
    });

    // ===================== AI Summary =====================

    let aiSummaryProc: ReturnType<typeof spawn> | null = null;

    ipcMain.handle('cancel-ai-summary', async () => {
        if (aiSummaryProc) {
            aiSummaryProc.kill();
            aiSummaryProc = null;
            return { cancelled: true };
        }
        return { cancelled: false };
    });

    ipcMain.handle('ai-summary', async (_event, reportDir: string, apiKey?: string) => {
        const aigcCfg = loadAigcConfig();
        const effectiveKey = apiKey || aigcCfg.api_key;
        const pythonBin = findPython();
        const scriptPath = path.join(path.dirname(getPredictScriptPath()), 'ai_summary.py');
        const absReportDir = path.resolve(reportDir);

        return new Promise((resolve) => {
            const useShell = !path.isAbsolute(pythonBin) && process.platform === 'win32';
            const proc = spawn(pythonBin, [scriptPath, absReportDir, effectiveKey], {
                env: getPythonEnv(),
                shell: useShell,
            });
            aiSummaryProc = proc;

            let stdout = '';
            let stderr = '';

            proc.stdout.on('data', (data: Buffer) => {
                const text = data.toString();
                stdout += text;
                const lines = text.trim().split('\n');
                for (const line of lines) {
                    try {
                        const msg = JSON.parse(line);
                        if (msg.progress !== undefined) {
                            getMainWindow()?.webContents.send('ai-summary-progress', msg);
                        }
                    } catch {}
                }
            });

            proc.stderr.on('data', (data: Buffer) => {
                stderr += data.toString();
            });

            proc.on('close', (code: number | null) => {
                aiSummaryProc = null;
                // Find the last JSON line with status=done
                const lines = stdout.trim().split('\n').filter(l => l.trim());
                let lastResult: any = null;
                for (const line of lines.reverse()) {
                    try {
                        const parsed = JSON.parse(line);
                        if (parsed.status === 'done') {
                            lastResult = parsed;
                            break;
                        }
                    } catch {}
                }
                if (lastResult) {
                    resolve({ success: true, ...lastResult });
                } else {
                    resolve({ success: false, error: stderr || stdout || `Exit code ${code}` });
                }
            });
        });
    });

    ipcMain.handle('ml-model-info', async () => {
        const pythonBin = findPython();
        const scriptPath = getPredictScriptPath();

        return new Promise((resolve) => {
            const useShell = !path.isAbsolute(pythonBin) && process.platform === 'win32';
            const args = useShell
                ? [`"${pythonBin}"`, `"${scriptPath}"`, 'model-info', '{}']
                : [scriptPath, 'model-info', '{}'];
            const proc = spawn(pythonBin, args, {
                env: getPythonEnv(),
                shell: useShell,
            });

            let stdout = '';
            let stderr = '';

            proc.stdout.on('data', (data: Buffer) => {
                stdout += data.toString();
            });

            proc.stderr.on('data', (data: Buffer) => {
                stderr += data.toString();
            });

            proc.on('close', (code: number | null) => {
                try {
                    const result = JSON.parse(stdout.trim());
                    resolve(result);
                } catch {
                    resolve({ success: false, error: stderr || stdout || `Process exited with code ${code}` });
                }
            });
        });
    });
}
