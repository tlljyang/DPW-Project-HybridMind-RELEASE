import * as path from 'path';
import * as fs from 'fs';
import { spawnSync } from 'child_process';
import * as os from 'os';

export function findPython(): string {
    const platform = os.platform();
    const candidates: string[] = [];

    if (platform === 'win32') {
        collectWindowsCandidates(candidates);
    } else if (platform === 'darwin') {
        collectUnixCandidates(candidates, ['/opt/homebrew/bin', '/usr/local/bin', '/usr/bin']);
    } else {
        collectUnixCandidates(candidates, ['/usr/local/bin', '/usr/bin']);
    }

    for (const p of candidates) {
        if (path.isAbsolute(p)) {
            if (fs.existsSync(p) && checkPythonHasMatplotlib(p)) return p;
        } else {
            return p;
        }
    }
    return 'python3';
}

function collectWindowsCandidates(candidates: string[]): void {
    const homeDir = process.env.USERPROFILE || process.env.HOME || os.homedir();
    const localAppData = process.env.LOCALAPPDATA || path.join(homeDir, 'AppData', 'Local');
    const programsDir = path.join(localAppData, 'Programs', 'Python');
    if (fs.existsSync(programsDir)) {
        try {
            const entries = fs.readdirSync(programsDir).sort().reverse();
            for (const entry of entries) {
                if (/^Python\d+$/i.test(entry)) {
                    candidates.push(path.join(programsDir, entry, 'python.exe'));
                }
            }
        } catch { /* ignore */ }
    }
    candidates.push(
        path.join(homeDir, 'anaconda3', 'python.exe'),
        path.join(homeDir, 'Anaconda3', 'python.exe'),
        path.join(homeDir, 'miniconda3', 'python.exe'),
        path.join(homeDir, 'Miniconda3', 'python.exe'),
    );
    const systemDrive = process.env.SystemDrive || 'C:';
    const pyDir = path.join(systemDrive, '\\');
    try {
        const rootEntries = fs.readdirSync(pyDir).filter(e => /^Python\d+$/i.test(e)).sort().reverse();
        for (const entry of rootEntries) {
            candidates.push(path.join(pyDir, entry, 'python.exe'));
        }
    } catch { /* ignore */ }
    candidates.push('python', 'python.exe', 'py');
}

function collectUnixCandidates(candidates: string[], binDirs: string[]): void {
    const homeDir = os.homedir();
    for (const binDir of binDirs) {
        try {
            const entries = fs.readdirSync(binDir).filter(e => /^python3(\.\d+)?$/.test(e)).sort().reverse();
            for (const entry of entries) {
                candidates.push(path.join(binDir, entry));
            }
        } catch { /* ignore */ }
    }
    candidates.push(
        path.join(homeDir, 'anaconda3', 'bin', 'python'),
        path.join(homeDir, 'miniconda3', 'bin', 'python'),
        '/anaconda3/bin/python',
        '/miniconda3/bin/python',
    );
    candidates.push('python3', 'python');
}

function checkPythonHasMatplotlib(pythonBin: string): boolean {
    try {
        const result = spawnSync(pythonBin, ['-c', 'import matplotlib, seaborn, xgboost, lightgbm, sklearn, joblib, scipy'], { timeout: 10000 });
        return result.status === 0;
    } catch {
        return false;
    }
}
