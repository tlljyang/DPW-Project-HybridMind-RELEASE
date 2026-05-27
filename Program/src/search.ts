import * as path from 'path';
import * as fs from 'fs';

export interface MovieEntry {
    id: number;
    title: string;
    original_title: string;
    vote_average: number | null;
    vote_count: number | null;
    release_year: number | null;
    release_date: string | null;
    runtime: number | null;
    budget: number | null;
    revenue: number | null;
    genres: string[];
    original_language: string;
    status: string;
    popularity: number | null;
    overview: string;
    roi: number | null;
    profit: number | null;
}

export interface KeywordEntry {
    name: string;
    count: number;
    top_movies: { id: number; title: string; vote_average: number | null; release_year: number | null }[];
}

interface SearchIndex {
    movies: MovieEntry[];
    keywords: KeywordEntry[];
}

let searchIndexCache: SearchIndex | null = null;
let searchIndexDir: string | null = null;

export function loadSearchIndex(reportDir: string): SearchIndex | null {
    if (searchIndexCache && searchIndexDir === reportDir) return searchIndexCache;
    const indexPath = path.join(reportDir, 'search_index.json');
    if (fs.existsSync(indexPath)) {
        const jsonStr = fs.readFileSync(indexPath, 'utf-8');
        const sanitized = jsonStr.replace(/:\s*NaN\s*([,}\]])/g, ': null$1').replace(/:\s*Infinity\s*([,}\]])/g, ': null$1').replace(/:\s*-Infinity\s*([,}\]])/g, ': null$1');
        searchIndexCache = JSON.parse(sanitized);
        searchIndexDir = reportDir;
        return searchIndexCache;
    }
    return null;
}

export function fuzzyMatch(text: string | null | undefined, query: string): boolean {
    if (!text) return false;
    const t = text.toLowerCase();
    const q = query.toLowerCase();
    if (t.includes(q)) return true;
    const qChars = q.split('');
    let idx = 0;
    for (const ch of t) {
        if (ch === qChars[idx]) idx++;
        if (idx === qChars.length) return true;
    }
    return false;
}
