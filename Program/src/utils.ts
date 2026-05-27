import * as path from 'path';
import * as fs from 'fs';

export function pathToFileURL(filePath: string): string {
    const resolved = path.resolve(filePath);
    let normalized = resolved.replace(/\\/g, '/');
    normalized = normalized.split('/').map(segment => encodeURIComponent(segment)).join('/');
    if (process.platform === 'win32') {
        return 'file:///' + normalized;
    }
    return 'file://' + normalized;
}

export function getAnalyzeScriptPath(): string {
    const bundled = path.join(process.resourcesPath, 'analyze.py');
    if (fs.existsSync(bundled)) return bundled;
    const dev = path.join(__dirname, '..', '..', 'Analysis-Script', 'analyze.py');
    if (fs.existsSync(dev)) return path.resolve(dev);
    return path.join(__dirname, 'analyze.py');
}

export function getChartsDir(): string {
    const bundled = path.join(process.resourcesPath, 'charts');
    if (fs.existsSync(bundled)) return bundled;
    const dev = path.join(__dirname, '..', '..', 'Analysis-Script', 'charts');
    if (fs.existsSync(dev)) return path.resolve(dev);
    return path.join(__dirname, 'charts');
}
