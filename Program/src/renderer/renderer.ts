const pathSep = navigator.platform.startsWith('Win') ? '\\' : '/';
let selectedDir: string | null = null;
let reportDir: string | null = null;
let summaryData: Record<string, any> | null = null;
let allFigures: string[] = [];
let searchDebounceTimer: ReturnType<typeof setTimeout> | null = null;
let lastViewedSection = 'genre';
let mlModelInfo: Record<string, any> | null = null;
let modelsDir: string | null = null;
let sectionMeta: Record<string, { title: string; charts: { id: string; section: string; title: string; description: string; figures: string[] }[] }> = {};

// Check for previous analysis on startup
(async () => {
    try {
        const prev = await window.api.checkPreviousReport();
        if (prev.found) {
            const card = document.getElementById('previous-report-card')!;
            card.classList.remove('hidden');
            document.getElementById('prev-movie-count')!.textContent = (prev.movieCount || 0).toLocaleString();
            document.getElementById('prev-avg-rating')!.textContent = prev.avgRating ?? 'N/A';
            document.getElementById('prev-figure-count')!.textContent = String(prev.figureCount || 0);
        }
    } catch {}
})();

document.getElementById('btn-view-previous')!.addEventListener('click', async () => {
    try {
        const prev = await window.api.checkPreviousReport();
        if (prev.found && prev.reportDir) {
            reportDir = prev.reportDir;
            loadResults();
        }
    } catch {}
});

const searchInput = document.getElementById('search-input') as HTMLInputElement;
const searchDropdown = document.getElementById('search-dropdown') as HTMLDivElement;
const searchMoviesList = document.getElementById('search-movies-list') as HTMLDivElement;
const searchKeywordsList = document.getElementById('search-keywords-list') as HTMLDivElement;
const searchMoviesLabel = document.getElementById('search-movies-label') as HTMLDivElement;
const searchKeywordsLabel = document.getElementById('search-keywords-label') as HTMLDivElement;
const searchNoResults = document.getElementById('search-no-results') as HTMLDivElement;

searchInput.addEventListener('input', () => {
    if (searchDebounceTimer) clearTimeout(searchDebounceTimer);
    const q = searchInput.value.trim();
    if (q.length < 2) {
        searchDropdown.classList.add('hidden');
        return;
    }
    searchDebounceTimer = setTimeout(async () => {
        if (!reportDir) return;
        const results = await window.api.search(reportDir, q);
        renderSearchDropdown(results, q);
    }, 250);
});

searchInput.addEventListener('focus', () => {
    const q = searchInput.value.trim();
    if (q.length >= 2 && (searchMoviesList.children.length > 0 || searchKeywordsList.children.length > 0)) {
        searchDropdown.classList.remove('hidden');
    }
});

document.addEventListener('click', (e: MouseEvent) => {
    const container = document.getElementById('search-container') as HTMLDivElement;
    if (!container.contains(e.target as Node)) {
        searchDropdown.classList.add('hidden');
    }
});

searchInput.addEventListener('keydown', (e: KeyboardEvent) => {
    if (e.key === 'Escape') {
        searchDropdown.classList.add('hidden');
        searchInput.blur();
    }
});

function highlightMatch(text: string, query: string): string {
    if (!text || !query) return text;
    const regex = new RegExp(`(${query.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'gi');
    return text.replace(regex, '<mark>$1</mark>');
}

function renderSearchDropdown(results: { movies: any[]; keywords: any[] }, query: string): void {
    searchMoviesList.innerHTML = '';
    searchKeywordsList.innerHTML = '';

    const hasMovies = results.movies && results.movies.length > 0;
    const hasKeywords = results.keywords && results.keywords.length > 0;

    searchMoviesLabel.classList.toggle('hidden', !hasMovies);
    searchKeywordsLabel.classList.toggle('hidden', !hasKeywords);

    if (hasMovies) {
        results.movies.forEach((m: any) => {
            const item = document.createElement('div');
            item.className = 'search-item';
            item.innerHTML = `
                <div class="search-item-left">
                    <div class="search-item-title">${highlightMatch(m.title, query)}</div>
                    <div class="search-item-sub">${m.release_year || 'N/A'} &middot; ${(m.genres || []).slice(0, 3).join(', ')}</div>
                </div>
                <span class="search-item-badge badge-rating">&#9733; ${m.vote_average || 'N/A'}</span>
            `;
            item.addEventListener('click', () => showMovieDetail(m.id));
            searchMoviesList.appendChild(item);
        });
    }

    if (hasKeywords) {
        results.keywords.forEach((kw: any) => {
            const item = document.createElement('div');
            item.className = 'search-item';
            item.innerHTML = `
                <div class="search-item-left">
                    <div class="search-item-title">${highlightMatch(kw.name, query)}</div>
                    <div class="search-item-sub">Keyword</div>
                </div>
                <span class="search-item-badge badge-count">${kw.count} movies</span>
            `;
            item.addEventListener('click', () => showKeywordDetail(kw.name));
            searchKeywordsList.appendChild(item);
        });
    }

    searchNoResults.classList.toggle('hidden', hasMovies || hasKeywords);
    searchDropdown.classList.remove('hidden');
}

async function showMovieDetail(movieId: number): Promise<void> {
    searchDropdown.classList.add('hidden');
    searchInput.value = '';
    const content = document.getElementById('report-content') as HTMLElement;
    content.innerHTML = '<div class="loading">Loading...</div>';

    const movie = await window.api.getMovieDetail(reportDir!, movieId);
    if (!movie) {
        content.innerHTML = '<p class="error-text">Movie not found</p>';
        return;
    }

    let html = '<div class="search-detail">';
    html += '<button class="back-to-results" id="btn-back-search">&#8592; Back to analysis</button>';
    html += '<div class="search-detail-header">';
    html += '<div>';
    html += `<div class="search-detail-title-row">`;
    html += `<span class="search-detail-title">${movie.title}</span>`;
    html += `<div class="search-external-btns">`;
    html += `<button class="btn-external btn-imdb" id="btn-search-imdb">Search on IMDB</button>`;
    html += `<button class="btn-external btn-tmdb" id="btn-search-tmdb">Search on TMDB</button>`;
    html += `</div>`;
    html += `</div>`;
    html += `<div class="search-detail-meta">`;
    if (movie.original_title && movie.original_title !== movie.title) html += `${movie.original_title} &middot; `;
    html += `${movie.release_date || 'Unknown date'}`;
    if (movie.runtime) html += ` &middot; ${movie.runtime} min`;
    if (movie.original_language) html += ` &middot; ${movie.original_language.toUpperCase()}`;
    if (movie.status) html += ` &middot; ${movie.status}`;
    html += '</div></div></div>';

    html += '<div class="search-detail-stats">';
    html += `<div class="search-detail-stat"><span class="val">&#9733; ${movie.vote_average || 'N/A'}</span><span class="lbl">Rating</span></div>`;
    html += `<div class="search-detail-stat"><span class="val">${(movie.vote_count || 0).toLocaleString()}</span><span class="lbl">Votes</span></div>`;
    html += `<div class="search-detail-stat"><span class="val">${movie.popularity || 'N/A'}</span><span class="lbl">Popularity</span></div>`;
    if (movie.budget) html += `<div class="search-detail-stat"><span class="val">$${(movie.budget / 1e6).toFixed(1)}M</span><span class="lbl">Budget</span></div>`;
    if (movie.revenue) html += `<div class="search-detail-stat"><span class="val">$${(movie.revenue / 1e6).toFixed(1)}M</span><span class="lbl">Revenue</span></div>`;
    if (movie.roi) html += `<div class="search-detail-stat"><span class="val">${movie.roi}x</span><span class="lbl">ROI</span></div>`;
    if (movie.profit) html += `<div class="search-detail-stat"><span class="val">$${(movie.profit / 1e6).toFixed(1)}M</span><span class="lbl">Profit</span></div>`;
    html += '</div>';

    if (movie.genres && movie.genres.length > 0) {
        html += '<div class="search-detail-genres">';
        movie.genres.forEach((g: string) => { html += `<span class="genre-tag">${g}</span>`; });
        html += '</div>';
    }

    if (movie.overview) {
        html += `<div class="search-detail-overview">"${movie.overview}"</div>`;
    }

    html += '</div>';
    content.innerHTML = html;
    document.getElementById('btn-back-search')!.addEventListener('click', () => renderSection(lastViewedSection));

    const encodedTitle = encodeURIComponent(movie.title);
    document.getElementById('btn-search-imdb')!.addEventListener('click', () => {
        window.api.openUrl(`https://www.imdb.com/find/?q=${encodedTitle}`);
    });
    document.getElementById('btn-search-tmdb')!.addEventListener('click', () => {
        window.api.openUrl(`https://www.themoviedb.org/search?query=${encodedTitle}`);
    });
}

async function showKeywordDetail(keywordName: string): Promise<void> {
    searchDropdown.classList.add('hidden');
    searchInput.value = '';
    const content = document.getElementById('report-content') as HTMLElement;
    content.innerHTML = '<div class="loading">Loading...</div>';

    const kw = await window.api.getKeywordDetail(reportDir!, keywordName);
    if (!kw) {
        content.innerHTML = '<p class="error-text">Keyword not found</p>';
        return;
    }

    let html = '<div class="search-detail">';
    html += '<button class="back-to-results" id="btn-back-search">&#8592; Back to analysis</button>';
    html += '<div class="search-detail-header">';
    html += '<div>';
    html += `<div class="search-detail-title">${kw.name}</div>`;
    html += `<div class="search-detail-meta">Keyword &middot; Found in ${kw.count} movies</div>`;
    html += '</div></div>';

    html += '<div class="search-detail-stats">';
    html += `<div class="search-detail-stat"><span class="val">${kw.count}</span><span class="lbl">Movie Count</span></div>`;
    if (kw.top_movies && kw.top_movies.length > 0) {
        const avgRating = (kw.top_movies.reduce((s: number, m: any) => s + (m.vote_average || 0), 0) / kw.top_movies.length).toFixed(1);
        html += `<div class="search-detail-stat"><span class="val">${avgRating}</span><span class="lbl">Avg Rating (Top 10)</span></div>`;
    }
    html += '</div>';

    if (kw.top_movies && kw.top_movies.length > 0) {
        html += '<h3 style="margin:20px 0 10px;font-size:16px;font-weight:700;">Top Rated Movies with this Keyword</h3>';
        html += '<div class="kw-movie-table"><table><tr><th>Rank</th><th>Title</th><th>Rating</th><th>Year</th></tr>';
        kw.top_movies.forEach((m: any, i: number) => {
            html += `<tr data-movie-id="${m.id}"><td>${i + 1}</td><td>${m.title}</td><td>&#9733; ${m.vote_average || 'N/A'}</td><td>${m.release_year || 'N/A'}</td></tr>`;
        });
        html += '</table></div>';
    }

    html += '</div>';
    content.innerHTML = html;

    document.getElementById('btn-back-search')!.addEventListener('click', () => renderSection(lastViewedSection));

    content.querySelectorAll<HTMLTableRowElement>('.kw-movie-table tr[data-movie-id]').forEach(tr => {
        tr.addEventListener('click', () => {
            const mid = parseInt(tr.dataset.movieId!);
            if (mid) showMovieDetail(mid);
        });
    });
}

function showStep(name: string): void {
    const steps = ['step-select', 'step-progress', 'step-results', 'step-error'];
    steps.forEach(id => {
        const el = document.getElementById(id);
        if (el) el.classList.remove('active');
    });
    const target = document.getElementById('step-' + name);
    if (target) target.classList.add('active');
}

document.getElementById('btn-browse')!.addEventListener('click', async () => {
    const dir = await window.api.selectDirectory();
    if (!dir) return;

    selectedDir = dir;
    const pathDisplay = document.getElementById('selected-path') as HTMLDivElement;
    pathDisplay.textContent = dir;
    pathDisplay.classList.add('has-path');

    const info = await window.api.checkDataset(dir);
    const infoDiv = document.getElementById('dataset-info') as HTMLDivElement;
    const fileList = document.getElementById('file-list') as HTMLUListElement;
    const btnAnalyze = document.getElementById('btn-analyze') as HTMLButtonElement;

    if (info.valid) {
        infoDiv.classList.remove('hidden');
        fileList.innerHTML = '';
        info.files.forEach(f => {
            const li = document.createElement('li');
            li.textContent = f;
            fileList.appendChild(li);
        });
        btnAnalyze.disabled = false;
    } else {
        infoDiv.classList.remove('hidden');
        infoDiv.querySelector('h3')!.textContent = '\u274c Invalid Dataset';
        (infoDiv.querySelector('h3') as HTMLElement).style.color = '#ef4444';
        fileList.innerHTML = '<li>movies_metadata.csv not found in selected directory</li>';
        btnAnalyze.disabled = true;
    }
});

document.getElementById('btn-analyze')!.addEventListener('click', async () => {
    if (!selectedDir) return;
    showStep('progress');

    const logEl = document.getElementById('progress-log') as HTMLDivElement;
    logEl.innerHTML = '';

    window.api.onProgress((data: any) => {
        const pct = Math.round((data.current / data.total) * 100);
        (document.getElementById('progress-fill') as HTMLDivElement).style.width = pct + '%';
        document.getElementById('progress-text')!.textContent = `${pct}% - ${data.message}`;

        const line = document.createElement('div');
        line.className = 'log-line';
        line.textContent = data.message;
        logEl.appendChild(line);
        logEl.scrollTop = logEl.scrollHeight;
    });

    const result = await window.api.startAnalysis(selectedDir);

    if (result.success) {
        reportDir = result.output_dir || result.outputDir || selectedDir.replace(/[\/\\]$/, '') + pathSep + '..' + pathSep + 'Analysis-Report';
        loadResults();
    } else {
        showStep('error');
        (document.getElementById('error-message') as HTMLElement).textContent = result.error || 'Unknown error occurred';
    }
});

async function loadResults(): Promise<void> {
    showStep('results');

    try {
        const data = await window.api.loadReport(reportDir!);
        if (data.error) {
            const content = document.getElementById('report-content') as HTMLElement;
            content.innerHTML = `<div class="error-text">Failed to load report: ${data.error}<br><br>reportDir: ${reportDir}</div>`;
            return;
        }
        summaryData = data.summary;
        allFigures = data.figures || [];

        if (!summaryData) {
            const content = document.getElementById('report-content') as HTMLElement;
            content.innerHTML = `<div class="error-text">No data available<br><br>reportDir: ${reportDir}<br>analysis_summary.json not found at expected path.</div>`;
            return;
        }

        if (summaryData._meta && summaryData._meta.sections) {
            sectionMeta = summaryData._meta.sections;
        }

        renderSection('genre');
    } catch (err: any) {
        const content = document.getElementById('report-content') as HTMLElement;
        content.innerHTML = `<div class="error-text">Error loading report: ${err.message || err}<br><br>reportDir: ${reportDir}</div>`;
    }
}

const sidebar = document.getElementById('sidebar') as HTMLElement;
sidebar.addEventListener('click', (e: MouseEvent) => {
    const link = (e.target as HTMLElement).closest('.nav-link') as HTMLAnchorElement | null;
    if (!link) return;
    e.preventDefault();

    sidebar.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
    link.classList.add('active');

    const section = link.dataset.section!;
    if ((section.startsWith('ml-') || section.startsWith('dl-')) && !modelsDir) return;
    renderSection(section);
});

async function renderSection(section: string): Promise<void> {
    lastViewedSection = section;
    const content = document.getElementById('report-content') as HTMLElement;
    content.innerHTML = '<div class="loading">Loading...</div>';

    if (section.startsWith('ml-')) {
        renderMLSection(section, content);
        if (!modelsDir) {
            content.innerHTML = '<div class="loading">Import ML Models from the sidebar to continue.</div>';
        }
        return;
    }

    if (section.startsWith('dl-')) {
        renderDLSection(section, content);
        if (!modelsDir) {
            content.innerHTML = '<div class="loading">Import ML Models from the sidebar to continue.</div>';
        }
        return;
    }

    if (!summaryData) {
        content.innerHTML = '<div class="loading">No data available</div>';
        return;
    }

    const s = (summaryData as Record<string, any>)[section];
    const html = renderDataSection(section, s);

    content.innerHTML = html;
    await loadImages(content, reportDir!);
}

function getSectionCharts(section: string): { id: string; section: string; title: string; description: string; figures: string[] }[] {
    if (sectionMeta[section]) {
        return sectionMeta[section].charts;
    }
    return [];
}

function figImgByFile(figFile: string, caption: string): string {
    if (!allFigures.includes(figFile)) return '';
    return `<figure><div class="img-placeholder" data-src="${figFile}"></div><figcaption>${caption}</figcaption></figure>`;
}

async function loadImages(container: HTMLElement, rDir: string): Promise<void> {
    const placeholders = Array.from(container.querySelectorAll('.img-placeholder'));
    for (const ph of placeholders) {
        const fname = (ph as HTMLElement).dataset.src!;
        const fileURL = await window.api.getFigurePath(rDir, fname);
        const img = document.createElement('img');
        img.src = fileURL;
        img.alt = fname;
        img.style.maxWidth = '100%';
        img.style.borderRadius = '8px';
        img.style.boxShadow = '0 2px 12px rgba(0,0,0,0.1)';
        ph.replaceWith(img);
    }
}

function renderDataSection(section: string, s: any): string {
    const meta = sectionMeta[section];
    const title = meta?.title || section.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
    if (!s) return `<p class="error-text">${title} data not available</p>`;

    let html = `<h2 class="section-title">${title}</h2>`;
    html += renderSectionStats(section, s);

    const charts = getSectionCharts(section);
    for (const chart of charts) {
        for (const figFile of chart.figures) {
            html += figImgByFile(figFile, `${chart.title}: ${chart.description}`);
        }
    }

    html += renderSectionTables(section, s);
    return html;
}

function renderSectionStats(section: string, s: any): string {
    let html = '';
    const stats = extractSectionStats(section, s);
    if (stats.length > 0) {
        html += '<div class="stats-grid">';
        for (const st of stats) {
            html += `<div class="stat-item"><span class="stat-value">${st.value}</span><span class="stat-label">${st.label}</span></div>`;
        }
        html += '</div>';
    }
    return html;
}

function extractSectionStats(section: string, s: any): { value: string; label: string }[] {
    const stats: { value: string; label: string }[] = [];
    switch (section) {
        case 'genre':
            stats.push({ value: String(s.total_unique_genres || 'N/A'), label: 'Unique Genres' });
            if (s.top_10_genres && s.top_10_genres.length > 0) {
                stats.push({ value: s.top_10_genres[0].Genre, label: 'Most Common' });
                stats.push({ value: s.top_10_genres[0].Count.toLocaleString(), label: 'Count' });
            }
            break;
        case 'rating': {
            const rs = s.vote_average_stats || {};
            stats.push({ value: (s.total_movies || 0).toLocaleString(), label: 'Total Movies' });
            stats.push({ value: (s.total_ratings || 0).toLocaleString(), label: 'Total Ratings' });
            stats.push({ value: rs.mean || 'N/A', label: 'Avg Rating' });
            stats.push({ value: rs.median || 'N/A', label: 'Median Rating' });
            break;
        }
        case 'revenue':
            stats.push({ value: (s.movies_with_budget_revenue || 0).toLocaleString(), label: 'Movies w/ Budget & Revenue' });
            stats.push({ value: `$${((s.avg_budget || 0) / 1e6).toFixed(1)}M`, label: 'Avg Budget' });
            stats.push({ value: `$${((s.avg_revenue || 0) / 1e6).toFixed(1)}M`, label: 'Avg Revenue' });
            stats.push({ value: `${(s.avg_roi || 0).toFixed(1)}x`, label: 'Avg ROI' });
            break;
        case 'language': {
            const en = s.english_vs_non_english_rating || {};
            stats.push({ value: en.english_avg || 'N/A', label: 'English Avg Rating' });
            stats.push({ value: en.non_english_avg || 'N/A', label: 'Non-English Avg Rating' });
            break;
        }
        case 'keywords':
            stats.push({ value: (s.total_unique_keywords || 0).toLocaleString(), label: 'Unique Keywords' });
            break;
        case 'collection':
            stats.push({ value: (s.movies_in_collection || 0).toLocaleString(), label: 'In Collection' });
            stats.push({ value: (s.movies_standalone || 0).toLocaleString(), label: 'Standalone' });
            stats.push({ value: `${s.collection_ratio || 0}%`, label: 'Collection Ratio' });
            break;
    }
    return stats;
}

function renderSectionTables(section: string, s: any): string {
    let html = '';
    switch (section) {
        case 'genre':
            if (s.top_10_genres) {
                html += '<table><tr><th>Rank</th><th>Genre</th><th>Count</th></tr>';
                s.top_10_genres.forEach((g: any, i: number) => {
                    html += `<tr><td>${i + 1}</td><td>${g.Genre}</td><td>${g.Count.toLocaleString()}</td></tr>`;
                });
                html += '</table>';
            }
            break;
        case 'rating':
            if (s.top_10_rated_movies) {
                html += '<h3 style="margin:20px 0 10px;font-size:16px;">Top 10 Highest Rated Movies (1000+ votes)</h3>';
                html += '<table><tr><th>Rank</th><th>Title</th><th>Rating</th><th>Votes</th><th>Year</th></tr>';
                s.top_10_rated_movies.forEach((m: any, i: number) => {
                    html += `<tr><td>${i + 1}</td><td>${m.title || ''}</td><td>${m.vote_average || ''}</td><td>${(m.vote_count || 0).toLocaleString()}</td><td>${m.release_year || ''}</td></tr>`;
                });
                html += '</table>';
            }
            if (s.most_polarizing_movies) {
                html += '<h3 style="margin:20px 0 10px;font-size:16px;">Most Polarizing Movies (Highest Rating Std Dev)</h3>';
                html += '<table><tr><th>Title</th><th>Avg Rating</th><th>Std Dev</th><th>Genre</th></tr>';
                s.most_polarizing_movies.forEach((m: any) => {
                    html += `<tr><td>${m.title || ''}</td><td>${m.rating_mean || ''}</td><td>${m.rating_std || ''}</td><td>${m.primary_genre || ''}</td></tr>`;
                });
                html += '</table>';
            }
            if (s.least_polarizing_movies) {
                html += '<h3 style="margin:20px 0 10px;font-size:16px;">Most Consensus Movies (Lowest Rating Std Dev)</h3>';
                html += '<table><tr><th>Title</th><th>Avg Rating</th><th>Std Dev</th><th>Genre</th></tr>';
                s.least_polarizing_movies.forEach((m: any) => {
                    html += `<tr><td>${m.title || ''}</td><td>${m.rating_mean || ''}</td><td>${m.rating_std || ''}</td><td>${m.primary_genre || ''}</td></tr>`;
                });
                html += '</table>';
            }
            break;
        case 'time':
            if (s.decade_avg_rating) {
                html += '<h3 style="margin:20px 0 10px;font-size:16px;">Average Rating by Decade</h3>';
                html += '<table><tr><th>Decade</th><th>Avg Rating</th><th>Movie Count</th></tr>';
                s.decade_avg_rating.forEach((d: any) => {
                    html += `<tr><td>${d.release_decade}s</td><td>${(d.avg_rating || 0).toFixed(2)}</td><td>${(d.movie_count || 0).toLocaleString()}</td></tr>`;
                });
                html += '</table>';
            }
            break;
        case 'revenue':
            if (s.top_10_roi) {
                html += '<h3 style="margin:20px 0 10px;font-size:16px;">Top 10 ROI Movies</h3>';
                html += '<table><tr><th>Title</th><th>Budget</th><th>Revenue</th><th>ROI</th></tr>';
                s.top_10_roi.forEach((m: any) => {
                    html += `<tr><td>${m.title || ''}</td><td>$${(m.budget || 0).toLocaleString()}</td><td>$${(m.revenue || 0).toLocaleString()}</td><td>${m.roi || 0}x</td></tr>`;
                });
                html += '</table>';
            }
            break;
        case 'credits':
            if (s.top_15_actors) {
                html += '<h3 style="margin:20px 0 10px;font-size:16px;">Top 15 Most Frequent Actors</h3>';
                html += '<table><tr><th>Rank</th><th>Actor</th><th>Movies</th></tr>';
                s.top_15_actors.forEach((a: any, i: number) => {
                    html += `<tr><td>${i + 1}</td><td>${a.Actor}</td><td>${a.Movie_Count}</td></tr>`;
                });
                html += '</table>';
            }
            if (s.top_15_directors) {
                html += '<h3 style="margin:20px 0 10px;font-size:16px;">Top 15 Most Frequent Directors</h3>';
                html += '<table><tr><th>Rank</th><th>Director</th><th>Movies</th></tr>';
                s.top_15_directors.forEach((d: any, i: number) => {
                    html += `<tr><td>${i + 1}</td><td>${d.Director}</td><td>${d.Movie_Count}</td></tr>`;
                });
                html += '</table>';
            }
            if (s.actor_gender_ratio) {
                html += '<h3 style="margin:20px 0 10px;font-size:16px;">Gender Distribution</h3>';
                html += '<table><tr><th>Gender</th><th>Count</th></tr>';
                for (const [g, c] of Object.entries(s.actor_gender_ratio)) {
                    html += `<tr><td>${g}</td><td>${(c as number).toLocaleString()}</td></tr>`;
                }
                html += '</table>';
            }
            if (s.top_collaborations) {
                html += '<h3 style="margin:20px 0 10px;font-size:16px;">Top Director-Actor Collaborations</h3>';
                html += '<table><tr><th>Director</th><th>Actor</th><th>Movies</th><th>Avg Rating</th><th>Avg Revenue</th></tr>';
                s.top_collaborations.forEach((c: any) => {
                    html += `<tr><td>${c.director}</td><td>${c.actor}</td><td>${c.collab_count}</td><td>${c.avg_rating}</td><td>${c.avg_revenue ? '$' + (c.avg_revenue / 1e6).toFixed(1) + 'M' : 'N/A'}</td></tr>`;
                });
                html += '</table>';
            }
            break;
        case 'language':
            if (s.top_15_languages) {
                html += '<table><tr><th>Rank</th><th>Language</th><th>Count</th></tr>';
                s.top_15_languages.forEach((l: any, i: number) => {
                    html += `<tr><td>${i + 1}</td><td>${l.Language_Name || l.Language}</td><td>${l.Count.toLocaleString()}</td></tr>`;
                });
                html += '</table>';
            }
            break;
        case 'keywords':
            if (s.top_20_keywords) {
                html += '<table><tr><th>Rank</th><th>Keyword</th><th>Frequency</th></tr>';
                s.top_20_keywords.forEach((k: any, i: number) => {
                    html += `<tr><td>${i + 1}</td><td>${k.Keyword}</td><td>${k.Count.toLocaleString()}</td></tr>`;
                });
                html += '</table>';
            }
            break;
        case 'correlation':
            if (s.correlation_matrix) {
                html += '<p style="margin:10px 0;color:#64748b;">Key correlations:</p>';
                html += '<table><tr><th>Feature 1</th><th>Feature 2</th><th>Correlation</th></tr>';
                const cm = s.correlation_matrix;
                const features = Object.keys(cm);
                const pairs: { f1: string; f2: string; val: number }[] = [];
                for (let i = 0; i < features.length; i++) {
                    for (let j = i + 1; j < features.length; j++) {
                        const val = cm[features[i]][features[j]];
                        if (val !== undefined && !isNaN(val)) {
                            pairs.push({ f1: features[i], f2: features[j], val: val });
                        }
                    }
                }
                pairs.sort((a, b) => Math.abs(b.val) - Math.abs(a.val));
                pairs.slice(0, 10).forEach(p => {
                    const color = p.val > 0 ? '#10b981' : '#ef4444';
                    html += `<tr><td>${p.f1}</td><td>${p.f2}</td><td style="color:${color};font-weight:600">${p.val.toFixed(3)}</td></tr>`;
                });
                html += '</table>';
            }
            break;
        case 'collection':
            if (s.top_10_collections) {
                html += '<table><tr><th>Rank</th><th>Collection</th><th>Movie Count</th></tr>';
                s.top_10_collections.forEach((c: any, i: number) => {
                    html += `<tr><td>${i + 1}</td><td>${c.Collection}</td><td>${c.Movie_Count}</td></tr>`;
                });
                html += '</table>';
            }
            if (s.sequel_summary) {
                html += '<h3 style="margin:20px 0 10px;font-size:16px;">Sequel Performance Summary</h3>';
                html += `<p style="color:var(--text-secondary);margin-bottom:8px;">Analyzed ${s.total_collections_analyzed || 0} collections with 3+ films</p>`;
                html += '<table><tr><th>Sequel #</th><th>Avg Revenue %</th><th>Avg Budget %</th><th>Avg Rating</th><th>Avg ROI</th><th>Count</th></tr>';
                s.sequel_summary.forEach((r: any) => {
                    html += `<tr><td>${r.seq_num}</td><td>${r.avg_revenue_pct}%</td><td>${r.avg_budget_pct}%</td><td>${r.avg_rating}</td><td>${r.avg_roi}x</td><td>${r.count}</td></tr>`;
                });
                html += '</table>';
            }
            break;
    }
    return html;
}

document.getElementById('btn-open-folder')!.addEventListener('click', async () => {
    if (reportDir) await window.api.openExternal(reportDir);
});

// AI Summary
let aiSummaryRunning = false;
let aiSummaryAborted = false;
let aiSummaryPdfDir: string | null = null;
let aiSummaryRemoveListener: (() => void) | null = null;

function getAISummaryBtn(): HTMLButtonElement {
    return document.getElementById('btn-ai-summary') as HTMLButtonElement;
}

function resetAiSummaryBtn(btn: HTMLButtonElement, text = 'AI Summary'): void {
    btn.textContent = text;
    btn.style.background = '';
    btn.style.color = '';
    btn.style.cursor = '';
    btn.style.borderColor = '';
    btn.style.opacity = '';
}

function brutalConfirm(title: string, message: string, confirmLabel = 'CONFIRM'): Promise<boolean> {
    return new Promise((resolve) => {
        const modal = document.createElement('div');
        modal.id = 'brutal-confirm-modal';
        modal.innerHTML = `
            <div style="position:fixed;top:0;left:0;right:0;bottom:0;background:rgba(0,0,0,0.5);z-index:3000;display:flex;align-items:center;justify-content:center;">
                <div style="background:#fff;border:3px solid #000;box-shadow:6px 6px 0 #000;max-width:480px;width:90%;font-family:'Courier New',Courier,monospace;">
                    <div style="background:#000;color:#fff;padding:12px 20px;font-weight:900;text-transform:uppercase;letter-spacing:1px;font-size:14px;">${title}</div>
                    <div style="padding:24px;">
                        <p style="margin-bottom:24px;font-size:14px;line-height:1.7;white-space:pre-line;">${message}</p>
                        <div style="display:flex;gap:12px;justify-content:flex-end;">
                            <button id="brutal-cancel" class="btn btn-outline" style="padding:8px 20px;">CANCEL</button>
                            <button id="brutal-ok" class="btn btn-primary" style="padding:8px 20px;">${confirmLabel}</button>
                        </div>
                    </div>
                </div>
            </div>`;
        document.body.appendChild(modal);
        document.getElementById('brutal-ok')!.addEventListener('click', () => { modal.remove(); resolve(true); });
        document.getElementById('brutal-cancel')!.addEventListener('click', () => { modal.remove(); resolve(false); });
    });
}

document.getElementById('btn-ai-summary')!.addEventListener('click', async () => {
    const btn = getAISummaryBtn();

    // If PDF already generated, open the folder
    if (aiSummaryPdfDir) {
        await window.api.openExternal(aiSummaryPdfDir);
        return;
    }

    // If already running → show abort dialog
    if (aiSummaryRunning) {
        const shouldAbort = await brutalConfirm('ABORT ANALYSIS',
            'Are you sure you want to abort?\n\nProgress will be lost and ongoing token consumption will stop immediately.',
            'ABORT');
        if (shouldAbort) {
            await window.api.cancelAiSummary();
            aiSummaryAborted = true;
            aiSummaryRunning = false;
            if (aiSummaryRemoveListener) { aiSummaryRemoveListener(); aiSummaryRemoveListener = null; }
            resetAiSummaryBtn(btn, 'AI Summary');
            const ov = document.getElementById('ai-summary-overlay');
            if (ov) ov.remove();
        }
        return;
    }

    if (!reportDir) return;

    // Start confirmation
    const shouldStart = await brutalConfirm('AI SUMMARY',
        'This will send all analysis charts to the AI model for multimodal analysis.\n\n' +
        'This process consumes a large number of tokens and takes approximately 10 minutes.\n\n' +
        'You can click this button again at any time to abort.');
    if (!shouldStart) return;

    aiSummaryRunning = true;
    aiSummaryAborted = false;
    btn.textContent = 'Analyzing... 0%';
    btn.style.background = 'linear-gradient(to right, #312e81 0%, #818cf8 0%)';
    btn.style.color = '#fff';
    btn.style.cursor = 'pointer';
    btn.style.borderColor = '#000';
    btn.style.opacity = '1';

    // Progress overlay — neo-brutalist style
    const overlay = document.createElement('div');
    overlay.id = 'ai-summary-overlay';
    overlay.innerHTML = `
        <div style="position:fixed;top:0;left:0;right:0;bottom:0;background:rgba(0,0,0,0.5);z-index:2000;display:flex;align-items:center;justify-content:center;">
            <div style="background:#fff;border:3px solid #000;box-shadow:6px 6px 0 #000;max-width:500px;width:90%;font-family:'Courier New',Courier,monospace;">
                <div style="background:#000;color:#fff;padding:10px 20px;display:flex;justify-content:space-between;align-items:center;">
                    <span style="font-weight:900;text-transform:uppercase;letter-spacing:1px;font-size:14px;">AI Summary Generation</span>
                    <button id="ai-summary-close" style="background:none;border:2px solid #fff;color:#fff;font-size:16px;cursor:pointer;font-family:inherit;line-height:1;padding:2px 6px;">X</button>
                </div>
                <div style="padding:24px;">
                    <div style="background:#e2e8f0;border:2px solid #000;height:14px;position:relative;">
                        <div id="ai-progress-fill" style="height:100%;background:#0d9488;transition:width 0.3s;width:0%;"></div>
                    </div>
                    <div id="ai-progress-text" style="font-size:12px;color:#374151;margin:8px 0 12px;">Starting...</div>
                    <div id="ai-progress-log" style="background:#1e293b;color:#a5f3fc;padding:10px;border:2px solid #000;box-shadow:3px 3px 0 #000 inset;font-size:11px;max-height:120px;overflow-y:auto;text-align:left;font-family:monospace;line-height:1.6;"></div>
                </div>
            </div>
        </div>`;
    document.body.appendChild(overlay);

    document.getElementById('ai-summary-close')!.addEventListener('click', () => {
        overlay.remove();
    });

    const removeProgressListener = window.api.onAISummaryProgress((data: any) => {
        if (aiSummaryAborted) return;
        const fill = document.getElementById('ai-progress-fill');
        const text = document.getElementById('ai-progress-text');
        const log = document.getElementById('ai-progress-log');
        const pct = data.progress || 0;
        if (fill) fill.style.width = pct + '%';
        btn.style.background = `linear-gradient(to right, #312e81 ${pct}%, #818cf8 ${pct}%)`;
        if (data.status === 'generating_pdf') btn.textContent = 'Generating PDF...';
        else if (data.status === 'done') btn.textContent = 'Complete!';
        else btn.textContent = `Analyzing... ${pct}%`;
        if (text) {
            const statusMap: Record<string, string> = {
                'processing': `Analyzing ${data.image || ''}... (${data.current}/${data.total})`,
                'cached': `Cached: ${data.image || ''} (${data.current}/${data.total})`,
                'error': `Error on ${data.image || ''}: ${data.error || ''}`,
                'generating_pdf': 'Generating PDF...',
                'done': 'Done!',
            };
            text.textContent = statusMap[data.status] || `${data.status} ${data.image || ''}`;
        }
        if (log && data.image) {
            const line = document.createElement('div');
            const icon = data.status === 'cached' ? '[CACHE]' : data.status === 'error' ? '[ERROR]' : '[OK]';
            line.textContent = `${icon} ${data.image}`;
            log.appendChild(line);
            log.scrollTop = log.scrollHeight;
        }
    });
    aiSummaryRemoveListener = removeProgressListener;

    try {
        const result = await window.api.aiSummary(reportDir!);
        if (aiSummaryAborted) { aiSummaryAborted = false; if (aiSummaryRemoveListener) { aiSummaryRemoveListener(); aiSummaryRemoveListener = null; } return; }
        if (result.success && result.pdf_path) {
            const log = document.getElementById('ai-progress-log');
            if (log) {
                const line = document.createElement('div');
                line.style.color = '#10b981';
                line.textContent = `\nPDF saved: ${result.pdf_path}`;
                log.appendChild(line);
            }
            const pdfDir = result.pdf_path.substring(0, Math.max(result.pdf_path.lastIndexOf('/'), result.pdf_path.lastIndexOf('\\')));
            aiSummaryPdfDir = pdfDir;
            setTimeout(() => {
                const ov = document.getElementById('ai-summary-overlay');
                if (ov) ov.remove();
                resetAiSummaryBtn(btn, 'View AIGC PDF Report');
                aiSummaryRunning = false;
            }, 1500);
        } else {
            const ov = document.getElementById('ai-summary-overlay');
            if (ov) ov.remove();
            alert('AI Summary failed: ' + (result.error || 'Unknown error'));
            resetAiSummaryBtn(btn);
            aiSummaryRunning = false;
        }
    } catch (err) {
        if (aiSummaryAborted) { aiSummaryAborted = false; return; }
        alert('Error: ' + err);
        const ov = document.getElementById('ai-summary-overlay');
        if (ov) ov.remove();
        resetAiSummaryBtn(btn);
        aiSummaryRunning = false;
    }
});

document.getElementById('btn-new-analysis')!.addEventListener('click', () => {
    selectedDir = null;
    reportDir = null;
    summaryData = null;
    allFigures = [];
    (document.getElementById('selected-path') as HTMLElement).textContent = 'No directory selected';
    document.getElementById('selected-path')!.classList.remove('has-path');
    document.getElementById('dataset-info')!.classList.add('hidden');
    (document.getElementById('btn-analyze') as HTMLButtonElement).disabled = true;
    (document.getElementById('progress-fill') as HTMLElement).style.width = '0%';
    (document.getElementById('progress-text') as HTMLElement).textContent = 'Analyzing...';
    (document.getElementById('progress-log') as HTMLElement).innerHTML = '';
    showStep('select');
});

document.getElementById('btn-retry')!.addEventListener('click', () => {
    showStep('select');
});

// ===================== Machine Learning Sections =====================

const ML_GENRES = ['Action','Adventure','Animation','Comedy','Crime','Documentary','Drama','Family','Fantasy','Foreign','History','Horror','Music','Mystery','Romance','Science Fiction','TV Movie','Thriller','War','Western'];
const ML_LANGUAGES = [{code:'en',name:'English'},{code:'fr',name:'French'},{code:'it',name:'Italian'},{code:'ja',name:'Japanese'},{code:'de',name:'German'},{code:'es',name:'Spanish'},{code:'ru',name:'Russian'},{code:'hi',name:'Hindi'},{code:'ko',name:'Korean'},{code:'zh',name:'Chinese'}];

async function loadMLModelInfo(): Promise<Record<string, any> | null> {
    if (mlModelInfo) return mlModelInfo;
    try {
        const res = await window.api.mlGetModelInfo();
        if (res.success) {
            mlModelInfo = res.data;
            return mlModelInfo;
        }
    } catch {}
    return null;
}

function mlFormRow(label: string, inputHtml: string): string {
    return `<div class="ml-form-row"><label class="ml-label">${label}</label><div class="ml-input">${inputHtml}</div></div>`;
}

function renderMLSection(section: string, content: HTMLElement): void {
    if (!modelsDir) return;
    switch (section) {
        case 'ml-regression': renderMLRegression(content); break;
        case 'ml-classify': renderMLClassify(content); break;
        case 'ml-clustering': renderMLClustering(content); break;
        case 'ml-recommend': renderMLRecommend(content); break;
        case 'ml-fusion-rf': renderFusionRF(content); break;
        case 'ml-fusion-xgb': renderFusionXGB(content); break;
        case 'ml-stacking': renderMLStacking(content); break;
        default: content.innerHTML = '<p class="error-text">Section not available</p>';
    }
}

// ML sidebar import button
document.getElementById('btn-import-models-sidebar')!.addEventListener('click', async () => {
    const btn = document.getElementById('btn-import-models-sidebar') as HTMLButtonElement;
    btn.disabled = true;
    btn.textContent = 'Importing...';
    try {
        const res = await window.api.selectModelsDir();
        if (res.success) {
            modelsDir = res.path!;
            mlModelInfo = null;
            const overlay = document.getElementById('ml-nav-overlay')!;
            overlay.classList.add('loaded');
        } else {
            alert(res.error || 'Failed to load models');
        }
    } catch (err) {
        alert(`Error: ${err}`);
    } finally {
        btn.disabled = false;
        btn.textContent = 'Import ML Models';
    }
});

function getMLFormHtml(showVote: boolean = true, showPopularity: boolean = true): string {
    let html = '';
    html += mlFormRow('Budget ($)', '<input type="number" class="ml-input-field" id="ml-budget" value="50000000" step="1000000" min="0">');
    html += mlFormRow('Runtime (min)', '<input type="number" class="ml-input-field" id="ml-runtime" value="120" min="1" max="400">');
    if (showVote) {
        html += mlFormRow('Vote Average', '<input type="number" class="ml-input-field" id="ml-vote-avg" value="6.5" step="0.1" min="0" max="10">');
        html += mlFormRow('Vote Count', '<input type="number" class="ml-input-field" id="ml-vote-count" value="500" step="100" min="0">');
    }
    if (showPopularity) {
        html += mlFormRow('Popularity', '<input type="number" class="ml-input-field" id="ml-popularity" value="10" step="1" min="0">');
    }
    html += mlFormRow('Release Year', '<input type="number" class="ml-input-field" id="ml-year" value="2020" min="1900" max="2030">');
    html += mlFormRow('Release Month', '<select class="ml-input-field" id="ml-month">' + Array.from({length:12},(_,i)=>`<option value="${i+1}"${i===5?' selected':''}>${i+1}</option>`).join('') + '</select>');
    html += mlFormRow('Language', '<select class="ml-input-field" id="ml-lang">' + ML_LANGUAGES.map(l=>`<option value="${l.code}"${l.code==='en'?' selected':''}>${l.name}</option>`).join('') + '</select>');
    html += mlFormRow('Genres', '<div class="ml-genre-grid" id="ml-genres">' + ML_GENRES.map(g=>`<label class="ml-genre-chip"><input type="checkbox" value="${g}"${['Drama','Comedy'].includes(g)?' checked':''}> ${g}</label>`).join('') + '</div>');
    return html;
}

function collectMLParams(): Record<string, any> {
    const genres: string[] = [];
    document.querySelectorAll('#ml-genres input:checked').forEach((el: Element) => {
        genres.push((el as HTMLInputElement).value);
    });
    return {
        budget: parseFloat((document.getElementById('ml-budget') as HTMLInputElement).value) || 0,
        runtime: parseFloat((document.getElementById('ml-runtime') as HTMLInputElement).value) || 100,
        vote_average: parseFloat((document.getElementById('ml-vote-avg') as HTMLInputElement)?.value || '6.5'),
        vote_count: parseFloat((document.getElementById('ml-vote-count') as HTMLInputElement)?.value || '500'),
        popularity: parseFloat((document.getElementById('ml-popularity') as HTMLInputElement)?.value || '10'),
        release_year: parseFloat((document.getElementById('ml-year') as HTMLInputElement).value) || 2020,
        release_month: parseFloat((document.getElementById('ml-month') as HTMLSelectElement).value) || 1,
        original_language: (document.getElementById('ml-lang') as HTMLSelectElement).value,
        genres,
    };
}

function renderMLRegression(content: HTMLElement): void {
    content.innerHTML = `
        <h2 class="section-title">Revenue Prediction (Regression)</h2>
        <p style="color:var(--text-secondary);margin-bottom:16px;">Enter movie features to predict box office revenue using trained ML models.</p>
        <div class="ml-form">${getMLFormHtml()}</div>
        <button class="btn btn-primary" id="ml-predict-regression" style="margin-top:16px;">Predict Revenue</button>
        <div id="ml-regression-result" class="ml-result"></div>
    `;
    document.getElementById('ml-predict-regression')!.addEventListener('click', async () => {
        const btn = document.getElementById('ml-predict-regression') as HTMLButtonElement;
        const resultDiv = document.getElementById('ml-regression-result')!;
        btn.disabled = true;
        btn.textContent = 'Predicting...';
        resultDiv.innerHTML = '<div class="loading">Running models...</div>';
        try {
            const params = collectMLParams();
            const res = await window.api.mlPredict('regression', params);
            if (res.success && res.data) {
                const data = res.data as Record<string, any>;
                let html = '<h3 style="margin:20px 0 12px;font-size:16px;">Prediction Results</h3>';
                html += '<div class="ml-prediction-grid">';
                for (const [name, pred] of Object.entries(data)) {
                    const p = pred as Record<string, any>;
                    html += `<div class="ml-prediction-card">
                        <div class="ml-prediction-model">${name}</div>
                        <div class="ml-prediction-value">${p.predicted_revenue_display}</div>
                        <div class="ml-prediction-detail">Log: ${p.log_prediction}</div>
                    </div>`;
                }
                html += '</div>';
                resultDiv.innerHTML = html;
            } else {
                resultDiv.innerHTML = `<div class="error-text">Error: ${res.error || 'Unknown error'}</div>`;
            }
        } catch (err) {
            resultDiv.innerHTML = `<div class="error-text">Error: ${err}</div>`;
        } finally {
            btn.disabled = false;
            btn.textContent = 'Predict Revenue';
        }
    });
}

function renderMLClassify(content: HTMLElement): void {
    content.innerHTML = `
        <h2 class="section-title">Success & Rating Prediction (Classification)</h2>
        <p style="color:var(--text-secondary);margin-bottom:16px;">Predict whether a movie will be profitable (binary) and its rating tier (multi-class).</p>
        <div class="ml-form">${getMLFormHtml()}</div>
        <button class="btn btn-primary" id="ml-predict-classify" style="margin-top:16px;">Predict Success & Rating</button>
        <div id="ml-classify-result" class="ml-result"></div>
    `;
    document.getElementById('ml-predict-classify')!.addEventListener('click', async () => {
        const btn = document.getElementById('ml-predict-classify') as HTMLButtonElement;
        const resultDiv = document.getElementById('ml-classify-result')!;
        btn.disabled = true;
        btn.textContent = 'Predicting...';
        resultDiv.innerHTML = '<div class="loading">Running models...</div>';
        try {
            const params = collectMLParams();
            const [binRes, rateRes] = await Promise.all([
                window.api.mlPredict('classify-binary', params),
                window.api.mlPredict('classify-rating', params),
            ]);
            let html = '';
            if (binRes.success && binRes.data && Object.keys(binRes.data).length > 0) {
                html += '<h3 style="margin:20px 0 12px;font-size:16px;">Binary: Will it profit? (Revenue > Budget)</h3>';
                html += '<div class="ml-prediction-grid">';
                for (const [name, pred] of Object.entries(binRes.data as Record<string, any>)) {
                    const p = pred as Record<string, any>;
                    const isSuccess = p.prediction === 'Success';
                    html += `<div class="ml-prediction-card ${isSuccess ? 'ml-success' : 'ml-flop'}">
                        <div class="ml-prediction-model">${name}</div>
                        <div class="ml-prediction-value">${p.prediction}</div>
                        <div class="ml-prediction-detail">Success: ${p.success_probability}% | Flop: ${p.flop_probability}%</div>
                    </div>`;
                }
                html += '</div>';
            } else if (!binRes.success) {
                html += `<div class="error-text">Binary prediction error: ${binRes.error || 'Unknown'}</div>`;
            }
            if (rateRes.success && rateRes.data && Object.keys(rateRes.data).length > 0) {
                html += '<h3 style="margin:24px 0 12px;font-size:16px;">Rating Tier: High / Medium / Low</h3>';
                html += '<div class="ml-prediction-grid">';
                for (const [name, pred] of Object.entries(rateRes.data as Record<string, any>)) {
                    const p = pred as Record<string, any>;
                    const tierClass = p.prediction === 'High' ? 'ml-success' : p.prediction === 'Low' ? 'ml-flop' : '';
                    html += `<div class="ml-prediction-card ${tierClass}">
                        <div class="ml-prediction-model">${name}</div>
                        <div class="ml-prediction-value">${p.prediction}</div>
                        <div class="ml-prediction-detail">${Object.entries(p.probabilities as Record<string,number>).map(([k,v])=>`${k}: ${v}%`).join(' | ')}</div>
                    </div>`;
                }
                html += '</div>';
            } else if (!rateRes.success) {
                html += `<div class="error-text">Rating prediction error: ${rateRes.error || 'Unknown'}</div>`;
            }
            resultDiv.innerHTML = html || '<div class="error-text">No results — model files may be missing or incompatible</div>';
        } catch (err) {
            resultDiv.innerHTML = `<div class="error-text">Error: ${err}</div>`;
        } finally {
            btn.disabled = false;
            btn.textContent = 'Predict Success & Rating';
        }
    });
}

async function renderMLClustering(content: HTMLElement): Promise<void> {
    content.innerHTML = '<div class="loading">Loading cluster data...</div>';

    const clusterInfoRes = await window.api.mlPredict('cluster-info', {});

    if (!clusterInfoRes.success || (clusterInfoRes.data && (clusterInfoRes.data as Record<string, any>).error)) {
        const errMsg = clusterInfoRes.error || (clusterInfoRes.data as Record<string, any>)?.error || 'Unknown error';
        content.innerHTML = `<div class="error-text">Error loading clusters: ${errMsg}<br><br>Please train the clustering model first.</div>`;
        return;
    }

    const data = clusterInfoRes.data as Record<string, any>;
    const profiles = data.movie_clusters as Record<string, any>[];

    let html = `<h2 class="section-title">Movie Clustering</h2>`;
    html += '<p style="color:var(--text-secondary);margin-bottom:16px;">Movies are grouped into clusters based on their features. Enter movie details to see which cluster it belongs to.</p>';

    // Cluster profiles table
    html += `<h3 style="font-size:16px;margin-bottom:12px;">Cluster Profiles (${profiles.length} clusters)</h3>`;
    html += '<div style="overflow-x:auto;margin-bottom:24px;"><table><tr><th>Cluster</th><th>Movies</th><th>Avg Budget</th><th>Avg Revenue</th><th>Avg Rating</th><th>Avg Runtime</th></tr>';
    for (const p of profiles) {
        html += `<tr><td>${p.cluster}</td><td>${p.movie_count}</td><td>$${((p.budget||0)/1e6).toFixed(1)}M</td><td>$${((p.revenue||0)/1e6).toFixed(1)}M</td><td>${(p.vote_average||0).toFixed(1)}</td><td>${(p.runtime||0).toFixed(0)} min</td></tr>`;
    }
    html += '</table></div>';

    // Prediction form
    html += '<h3 style="font-size:16px;margin-bottom:12px;">Classify a New Movie</h3>';
    html += `<div class="ml-form">${getMLFormHtml()}</div>`;
    html += '<button class="btn btn-primary" id="ml-predict-cluster" style="margin-top:16px;">Find Cluster</button>';
    html += '<div id="ml-cluster-result" class="ml-result"></div>';

    content.innerHTML = html;

    document.getElementById('ml-predict-cluster')!.addEventListener('click', async () => {
        const btn = document.getElementById('ml-predict-cluster') as HTMLButtonElement;
        const resultDiv = document.getElementById('ml-cluster-result')!;
        btn.disabled = true;
        resultDiv.innerHTML = '<div class="loading">Classifying...</div>';
        try {
            const params = collectMLParams();
            const res = await window.api.mlPredict('cluster-movie', params);
            if (res.success && res.data) {
                const d = res.data as Record<string, any>;
                const prof = d.profile as Record<string, any>;
                resultDiv.innerHTML = `
                    <div class="ml-prediction-card ml-success" style="margin-top:16px;">
                        <div class="ml-prediction-model">Cluster ${d.cluster}</div>
                        <div class="ml-prediction-value">Cluster ${d.cluster}</div>
                        <div class="ml-prediction-detail">
                            Avg Budget: $${((prof.budget||0)/1e6).toFixed(1)}M |
                            Avg Revenue: $${((prof.revenue||0)/1e6).toFixed(1)}M |
                            Avg Rating: ${(prof.vote_average||0).toFixed(1)} |
                            Movies in cluster: ${prof.movie_count || 'N/A'}
                        </div>
                    </div>`;
            } else {
                resultDiv.innerHTML = `<div class="error-text">Error: ${res.error}</div>`;
            }
        } catch (err) {
            resultDiv.innerHTML = `<div class="error-text">Error: ${err}</div>`;
        } finally {
            btn.disabled = false;
        }
    });
}

async function renderMLRecommend(content: HTMLElement): Promise<void> {
    content.innerHTML = '<div class="loading">Loading recommendation data...</div>';

    const usersRes = await window.api.mlPredict('recommend-users', {});
    if (!usersRes.success) {
        content.innerHTML = `<div class="error-text">Error: ${usersRes.error}</div>`;
        return;
    }

    const users = (usersRes.data as Record<string, any>).users as Record<string, any>[];

    let html = `<h2 class="section-title">Movie Recommendations</h2>`;
    html += '<p style="color:var(--text-secondary);margin-bottom:16px;">Get personalized movie recommendations using collaborative filtering and matrix factorization.</p>';

    // User selector
    html += '<div class="ml-form">';
    html += mlFormRow('User', '<select class="ml-input-field" id="ml-rec-user">' +
        users.slice(0, 50).map(u => `<option value="${u.user_id}">User ${u.user_id} (${u.rating_count} ratings, avg ${parseFloat(u.avg_rating).toFixed(1)})</option>`).join('') +
        '</select>');
    html += mlFormRow('Method', '<select class="ml-input-field" id="ml-rec-method">' +
        '<option value="matrix_factorization" selected>Matrix Factorization (SVD)</option>' +
        '<option value="item_based">Item-based CF</option>' +
        '<option value="user_based">User-based CF</option>' +
        '<option value="dl-ncf">Neural CF (*Deep Learned)</option>' +
        '</select>');
    html += mlFormRow('Top K', '<input type="number" class="ml-input-field" id="ml-rec-topk" value="10" min="1" max="50">');
    html += '</div>';
    html += '<button class="btn btn-primary" id="ml-predict-recommend" style="margin-top:16px;">Get Recommendations</button>';
    html += '<div id="ml-recommend-result" class="ml-result"></div>';

    content.innerHTML = html;

    document.getElementById('ml-predict-recommend')!.addEventListener('click', async () => {
        const btn = document.getElementById('ml-predict-recommend') as HTMLButtonElement;
        const resultDiv = document.getElementById('ml-recommend-result')!;
        btn.disabled = true;
        resultDiv.innerHTML = '<div class="loading">Generating recommendations...</div>';
        try {
            const method = (document.getElementById('ml-rec-method') as HTMLSelectElement).value;
            const params = {
                user_id: parseInt((document.getElementById('ml-rec-user') as HTMLSelectElement).value),
                method,
                top_k: parseInt((document.getElementById('ml-rec-topk') as HTMLInputElement).value) || 10,
            };
            const cmd = method === 'dl-ncf' ? 'dl-ncf-recommend' : 'recommend';
            const res = await window.api.mlPredict(cmd, params);
            if (res.success && res.data) {
                const d = res.data as Record<string, any>;
                const recs = d.recommendations as Record<string, any>[];
                const methodLabel = method === 'dl-ncf' ? 'Neural CF (Deep Learned)' : d.method;
                let rhtml = `<h3 style="margin:20px 0 12px;font-size:16px;">Top ${recs.length} Recommendations for User ${d.user_id}</h3>`;
                rhtml += `<p style="color:var(--text-secondary);margin-bottom:12px;">Method: ${methodLabel}${d.top_predicted_rating ? ' | Top predicted rating: ' + d.top_predicted_rating : ''}</p>`;
                rhtml += '<div style="overflow-x:auto;"><table><tr><th>Rank</th><th>Movie</th><th>Rating</th></tr>';
                recs.forEach((r, i) => {
                    rhtml += `<tr><td>${i + 1}</td><td>${r.title}</td><td>${r.vote_average ? '&#9733; ' + r.vote_average : 'N/A'}</td></tr>`;
                });
                rhtml += '</table></div>';
                resultDiv.innerHTML = rhtml;
            } else {
                resultDiv.innerHTML = `<div class="error-text">Error: ${res.error}</div>`;
            }
        } catch (err) {
            resultDiv.innerHTML = `<div class="error-text">Error: ${err}</div>`;
        } finally {
            btn.disabled = false;
        }
    });
}

// ===================== Fusion Model Sections =====================

function renderFusionRF(content: HTMLElement): void {
    content.innerHTML = `
        <h2 class="section-title">Fusion RF Revenue Prediction (No Lag)</h2>
        <p style="color:var(--text-secondary);margin-bottom:16px;">Combines TF-IDF text features with numerical movie features for revenue prediction using Random Forest.</p>
        <div class="ml-form">
            <div class="ml-form-row" style="grid-column:1/-1;">
                <label class="ml-label">Movie Overview / Plot</label>
                <textarea id="fusion-rf-overview" class="dl-textarea" placeholder="Enter movie plot description for text feature extraction..."></textarea>
            </div>
            ${getMLFormHtml()}
        </div>
        <button class="btn btn-primary" id="fusion-rf-predict" style="margin-top:16px;">Predict Revenue</button>
        <div id="fusion-rf-result" class="ml-result"></div>
    `;
    document.getElementById('fusion-rf-predict')!.addEventListener('click', async () => {
        const btn = document.getElementById('fusion-rf-predict') as HTMLButtonElement;
        const resultDiv = document.getElementById('fusion-rf-result')!;
        const overview = (document.getElementById('fusion-rf-overview') as HTMLTextAreaElement).value.trim();
        if (!overview) { resultDiv.innerHTML = '<div class="error-text">Please enter a movie overview.</div>'; return; }
        btn.disabled = true;
        resultDiv.innerHTML = '<div class="loading">Predicting...</div>';
        try {
            const params = { ...collectMLParams(), overview };
            const res = await window.api.mlPredict('fusion-rf', params);
            if (res.success && res.data) {
                const d = res.data as Record<string, any>;
                if (d.error) { resultDiv.innerHTML = `<div class="error-text">${d.error}</div>`; return; }
                resultDiv.innerHTML = `
                    <div class="ml-prediction-grid">
                        <div class="ml-prediction-card" style="grid-column:1/-1;border-color:var(--primary);">
                            <div class="ml-prediction-model">Fusion RF (No Lag)</div>
                            <div class="ml-prediction-value" style="font-size:28px;color:var(--primary);">${d.predicted_revenue_display}</div>
                            <div class="ml-prediction-detail">Log prediction: ${d.log_prediction}</div>
                        </div>
                    </div>
                    <p style="color:var(--text-secondary);margin-top:12px;font-size:13px;">TF-IDF text features (50 dims via SVD) + ${Object.keys(collectMLParams()).length} numerical features → RandomForestRegressor</p>`;
            } else {
                resultDiv.innerHTML = `<div class="error-text">Error: ${(res as any).error || 'Unknown error'}</div>`;
            }
        } catch (err) {
            resultDiv.innerHTML = `<div class="error-text">Error: ${err}</div>`;
        } finally {
            btn.disabled = false;
        }
    });
}

function renderFusionXGB(content: HTMLElement): void {
    content.innerHTML = `
        <h2 class="section-title">Fusion XGB Rolling15</h2>
        <p style="color:var(--text-secondary);margin-bottom:16px;">Combines text + numerical + temporal rolling features (15-year genre trends) for revenue prediction using XGBoost.</p>
        <div class="ml-form">
            <div class="ml-form-row" style="grid-column:1/-1;">
                <label class="ml-label">Movie Overview / Plot</label>
                <textarea id="fusion-xgb-overview" class="dl-textarea" placeholder="Enter movie plot description for text feature extraction..."></textarea>
            </div>
            ${getMLFormHtml()}
        </div>
        <button class="btn btn-primary" id="fusion-xgb-predict" style="margin-top:16px;">Predict Revenue</button>
        <div id="fusion-xgb-result" class="ml-result"></div>
    `;
    document.getElementById('fusion-xgb-predict')!.addEventListener('click', async () => {
        const btn = document.getElementById('fusion-xgb-predict') as HTMLButtonElement;
        const resultDiv = document.getElementById('fusion-xgb-result')!;
        const overview = (document.getElementById('fusion-xgb-overview') as HTMLTextAreaElement).value.trim();
        if (!overview) { resultDiv.innerHTML = '<div class="error-text">Please enter a movie overview.</div>'; return; }
        btn.disabled = true;
        resultDiv.innerHTML = '<div class="loading">Predicting...</div>';
        try {
            const params = { ...collectMLParams(), overview };
            const res = await window.api.mlPredict('fusion-xgb', params);
            if (res.success && res.data) {
                const d = res.data as Record<string, any>;
                if (d.error) { resultDiv.innerHTML = `<div class="error-text">${d.error}</div>`; return; }
                const rolling = d.rolling_features_used as Record<string, number> || {};
                let rollingHtml = '';
                try {
                    rollingHtml = Object.entries(rolling).map(([k, v]) => {
                        const label = k.replace(/_/g, ' ').replace('rolling ', '');
                        const display = k.includes('revenue') || k.includes('budget') ? `$${Number(v).toLocaleString('en-US', {maximumFractionDigits:0})}` : String(v);
                        return `<span style="display:inline-block;margin:2px 8px 2px 0;padding:2px 8px;border:2px solid #000;background:#f0fdfa;font-size:12px;font-family:'Courier New',monospace;">${label}: ${display}</span>`;
                    }).join('');
                } catch {}
                resultDiv.innerHTML = `
                    <div class="ml-prediction-grid">
                        <div class="ml-prediction-card" style="grid-column:1/-1;border-color:#f59e0b;">
                            <div class="ml-prediction-model">Fusion XGB Rolling15</div>
                            <div class="ml-prediction-value" style="font-size:28px;color:#f59e0b;">${d.predicted_revenue_display}</div>
                            <div class="ml-prediction-detail">Log prediction: ${d.log_prediction}</div>
                        </div>
                    </div>
                    <h4 style="margin:16px 0 8px;font-size:14px;font-family:'Courier New',monospace;">Rolling Features Used (15-year window)</h4>
                    <div style="margin-bottom:12px;">${rollingHtml}</div>
                    <p style="color:var(--text-secondary);font-size:13px;">TF-IDF (50d SVD) + numerical + rolling temporal → XGBRegressor</p>`;
            } else {
                resultDiv.innerHTML = `<div class="error-text">Error: ${(res as any).error || 'Unknown error'}</div>`;
            }
        } catch (err) {
            resultDiv.innerHTML = `<div class="error-text">Error: ${err}</div>`;
        } finally {
            btn.disabled = false;
        }
    });
}

function renderMLStacking(content: HTMLElement): void {
    content.innerHTML = `
        <h2 class="section-title">Stacking Ensemble Revenue Prediction</h2>
        <p style="color:var(--text-secondary);margin-bottom:16px;">Meta-learner (Ridge) combining ML models + Fusion models for the most accurate revenue prediction.</p>
        <div class="ml-form">
            <div class="ml-form-row" style="grid-column:1/-1;">
                <label class="ml-label">Movie Overview / Plot</label>
                <textarea id="stacking-overview" class="dl-textarea" placeholder="Enter movie plot description..."></textarea>
            </div>
            ${getMLFormHtml()}
        </div>
        <button class="btn btn-primary" id="stacking-predict" style="margin-top:16px;">Predict Revenue (Stacking)</button>
        <div id="stacking-result" class="ml-result"></div>
    `;
    document.getElementById('stacking-predict')!.addEventListener('click', async () => {
        const btn = document.getElementById('stacking-predict') as HTMLButtonElement;
        const resultDiv = document.getElementById('stacking-result')!;
        const overview = (document.getElementById('stacking-overview') as HTMLTextAreaElement).value.trim();
        if (!overview) { resultDiv.innerHTML = '<div class="error-text">Please enter a movie overview.</div>'; return; }
        btn.disabled = true;
        resultDiv.innerHTML = '<div class="loading">Running 4 base models + meta-learner...</div>';
        try {
            const params = { ...collectMLParams(), overview };
            const res = await window.api.mlPredict('fusion-stacking', params);
            if (res.success && res.data) {
                const d = res.data as Record<string, any>;
                if (d.error) { resultDiv.innerHTML = `<div class="error-text">${d.error}</div>`; return; }
                const base = d.base_predictions as Record<string, any> || {};
                let baseHtml = Object.entries(base).map(([name, pred]: [string, any]) =>
                    `<div class="ml-prediction-card"><div class="ml-prediction-model">${name}</div><div class="ml-prediction-detail">${pred.predicted_revenue_display}</div></div>`
                ).join('');
                resultDiv.innerHTML = `
                    <div class="ml-prediction-grid">
                        <div class="ml-prediction-card" style="grid-column:1/-1;border-color:#8b5cf6;">
                            <div class="ml-prediction-model" style="color:#8b5cf6;">Stacking Ensemble</div>
                            <div class="ml-prediction-value" style="font-size:28px;color:#8b5cf6;">${d.predicted_revenue_display}</div>
                            <div class="ml-prediction-detail">Log: ${d.log_prediction} | Meta: Ridge on 4 models</div>
                        </div>
                    </div>
                    <h4 style="margin:16px 0 8px;font-size:14px;">Base Model Breakdown</h4>
                    <div class="ml-prediction-grid">${baseHtml}</div>`;
            } else {
                resultDiv.innerHTML = `<div class="error-text">Error: ${(res as any).error || 'Unknown'}</div>`;
            }
        } catch (err) {
            resultDiv.innerHTML = `<div class="error-text">Error: ${err}</div>`;
        } finally {
            btn.disabled = false;
        }
    });
}

// ===================== Deep Learning Sections =====================

function renderDLSection(section: string, content: HTMLElement): void {
    if (!modelsDir) return;
    switch (section) {
        case 'dl-nlp': renderDLNLP(content); break;
        case 'dl-anomaly': renderDLAnomaly(content); break;
        case 'dl-ncf': renderDLNCF(content); break;
        case 'dl-content-rec': renderDLContentRec(content); break;
        case 'dl-timeseries': renderDLTimeSeries(content); break;
        default: content.innerHTML = '<p class="error-text">Section not available</p>';
    }
}

function renderDLNLP(content: HTMLElement): void {
    content.innerHTML = `
        <h2 class="section-title">NLP Text Analysis (BiLSTM)</h2>
        <p style="color:var(--text-secondary);margin-bottom:16px;">Enter a movie plot description and the model will predict its genres and sentiment.</p>
        <textarea id="dl-nlp-text" class="dl-textarea" placeholder="Enter a movie plot description... e.g. A group of astronauts embark on a dangerous mission to save humanity"></textarea>
        <button class="btn btn-primary" id="dl-predict-nlp" style="margin-top:12px;">Predict Genre & Sentiment</button>
        <div id="dl-nlp-result" class="ml-result"></div>
    `;
    document.getElementById('dl-predict-nlp')!.addEventListener('click', async () => {
        const btn = document.getElementById('dl-predict-nlp') as HTMLButtonElement;
        const resultDiv = document.getElementById('dl-nlp-result')!;
        const text = (document.getElementById('dl-nlp-text') as HTMLTextAreaElement).value.trim();
        if (!text) { resultDiv.innerHTML = '<div class="error-text">Please enter some text</div>'; return; }
        btn.disabled = true;
        btn.textContent = 'Analyzing...';
        resultDiv.innerHTML = '<div class="loading">Running NLP model...</div>';
        try {
            const res = await window.api.mlPredict('dl-nlp', { text });
            if (res.success && res.data) {
                const d = res.data as Record<string, any>;
                let html = '<h3 style="margin:20px 0 12px;font-size:16px;">Genre Predictions</h3>';
                html += '<div class="ml-prediction-grid">';
                for (const g of (d.genres || [])) {
                    const pct = Math.round(g.probability * 100);
                    html += `<div class="ml-prediction-card">
                        <div class="ml-prediction-model">${g.genre}</div>
                        <div class="ml-prediction-value">${pct}%</div>
                        <div style="background:#e2e8f0;height:8px;border:2px solid #000;margin-top:8px;"><div style="height:100%;background:#0d9488;width:${pct}%;"></div></div>
                    </div>`;
                }
                html += '</div>';
                const sent = d.sentiment as Record<string, any>;
                const colors: Record<string, string> = { Positive: '#10b981', Neutral: '#f59e0b', Negative: '#ef4444' };
                const scores = sent.scores as Record<string, number>;
                html += '<h3 style="margin:20px 0 12px;font-size:16px;">Sentiment</h3>';
                html += `<div class="ml-prediction-card">
                    <div class="ml-prediction-model">Sentiment</div>
                    <div class="ml-prediction-value" style="color:${colors[sent.label] || '#000'}">${sent.label} (${Math.round(sent.confidence * 100)}%)</div>
                    <div class="dl-sentiment-bar" style="margin-top:10px;">
                        <div class="dl-sentiment-negative" style="width:${Math.round((scores['Negative'] || 0) * 100)}%"></div>
                        <div class="dl-sentiment-neutral" style="width:${Math.round((scores['Neutral'] || 0) * 100)}%"></div>
                        <div class="dl-sentiment-positive" style="width:${Math.round((scores['Positive'] || 0) * 100)}%"></div>
                    </div>
                    <div style="display:flex;gap:16px;font-size:11px;margin-top:6px;">
                        <span style="color:#ef4444;">Neg ${Math.round((scores['Negative'] || 0) * 100)}%</span>
                        <span style="color:#f59e0b;">Neu ${Math.round((scores['Neutral'] || 0) * 100)}%</span>
                        <span style="color:#10b981;">Pos ${Math.round((scores['Positive'] || 0) * 100)}%</span>
                    </div>
                </div>`;
                resultDiv.innerHTML = html;
            } else {
                resultDiv.innerHTML = `<div class="error-text">Error: ${res.error || 'Unknown'}</div>`;
            }
        } catch (err) {
            resultDiv.innerHTML = `<div class="error-text">Error: ${err}</div>`;
        } finally {
            btn.disabled = false;
            btn.textContent = 'Predict Genre & Sentiment';
        }
    });
}

function renderDLAnomaly(content: HTMLElement): void {
    content.innerHTML = `
        <h2 class="section-title">Anomaly Detection (Autoencoder)</h2>
        <p style="color:var(--text-secondary);margin-bottom:16px;">Detect anomalous movies based on feature reconstruction error.</p>
        <div class="dl-tab-group">
            <button class="dl-tab active" id="dl-anomaly-tab-form">Analyze Movie</button>
            <button class="dl-tab" id="dl-anomaly-tab-viz">Latent Space</button>
        </div>
        <div id="dl-anomaly-panel-form">
            <div class="ml-form">${getMLFormHtml(false, false)}</div>
            <button class="btn btn-primary" id="dl-predict-anomaly" style="margin-top:16px;">Detect Anomaly</button>
        </div>
        <div id="dl-anomaly-panel-viz" class="hidden">
            <p style="color:var(--text-secondary);margin-bottom:12px;">2D projection of movie latent space. Red = anomalous.</p>
            <img id="dl-latent-img" style="max-width:100%;border:3px solid #000;box-shadow:4px 4px 0 #000;" alt="Latent space">
        </div>
        <div id="dl-anomaly-result" class="ml-result"></div>
    `;
    const tabForm = document.getElementById('dl-anomaly-tab-form')!;
    const tabViz = document.getElementById('dl-anomaly-tab-viz')!;
    const panelForm = document.getElementById('dl-anomaly-panel-form')!;
    const panelViz = document.getElementById('dl-anomaly-panel-viz')!;
    tabForm.addEventListener('click', () => {
        tabForm.classList.add('active'); tabViz.classList.remove('active');
        panelForm.classList.remove('hidden'); panelViz.classList.add('hidden');
    });
    tabViz.addEventListener('click', async () => {
        tabViz.classList.add('active'); tabForm.classList.remove('active');
        panelViz.classList.remove('hidden'); panelForm.classList.add('hidden');
        const img = document.getElementById('dl-latent-img') as HTMLImageElement;
        if (!img.src) {
            try {
                const figPath = await window.api.getFigurePath(modelsDir!, 'DeepLearning/Autoencoder/latent_2d.png');
                img.src = figPath;
            } catch {}
        }
    });
    document.getElementById('dl-predict-anomaly')!.addEventListener('click', async () => {
        const btn = document.getElementById('dl-predict-anomaly') as HTMLButtonElement;
        const resultDiv = document.getElementById('dl-anomaly-result')!;
        btn.disabled = true;
        btn.textContent = 'Analyzing...';
        resultDiv.innerHTML = '<div class="loading">Running autoencoder...</div>';
        try {
            const params = collectMLParams();
            const res = await window.api.mlPredict('dl-anomaly', params);
            if (res.success && res.data) {
                const d = res.data as Record<string, any>;
                const isA = d.is_anomaly;
                const color = isA ? '#ef4444' : '#10b981';
                resultDiv.innerHTML = `<div class="ml-prediction-card" style="border-color:${color};">
                    <div class="ml-prediction-model">Anomaly Status</div>
                    <div class="ml-prediction-value" style="color:${color}">${isA ? 'ANOMALOUS' : 'NORMAL'}</div>
                    <div class="dl-anomaly-meter"><div class="dl-anomaly-marker" style="left:${Math.min(95, d.percentile_rank)}%;"></div></div>
                    <div class="ml-prediction-detail">Error: ${d.reconstruction_error} | Threshold: ${d.threshold} | Percentile: ${d.percentile_rank}%</div>
                </div>`;
            } else {
                resultDiv.innerHTML = `<div class="error-text">Error: ${res.error || 'Unknown'}</div>`;
            }
        } catch (err) {
            resultDiv.innerHTML = `<div class="error-text">Error: ${err}</div>`;
        } finally {
            btn.disabled = false;
            btn.textContent = 'Detect Anomaly';
        }
    });
}

async function renderDLNCF(content: HTMLElement): Promise<void> {
    content.innerHTML = '<div class="loading">Loading NCF data...</div>';
    const usersRes = await window.api.mlPredict('dl-ncf-users', {});
    if (!usersRes.success) {
        content.innerHTML = `<div class="error-text">Error: ${usersRes.error}</div>`;
        return;
    }
    const users = (usersRes.data as Record<string, any>).users as Record<string, any>[];
    let html = `<h2 class="section-title">Neural Collaborative Filtering</h2>`;
    html += '<p style="color:var(--text-secondary);margin-bottom:16px;">Get recommendations using a neural network trained on user ratings.</p>';
    html += '<div class="ml-form">';
    html += mlFormRow('User', '<select class="ml-input-field" id="dl-ncf-user">' +
        users.slice(0, 50).map(u => `<option value="${u.user_id}">User ${u.user_id} (${u.rating_count} ratings, avg ${parseFloat(u.avg_rating).toFixed(1)})</option>`).join('') +
        '</select>');
    html += mlFormRow('Top K', '<input type="number" class="ml-input-field" id="dl-ncf-topk" value="10" min="1" max="50">');
    html += '</div>';
    html += '<button class="btn btn-primary" id="dl-predict-ncf" style="margin-top:16px;">Get Neural Recommendations</button>';
    html += '<div id="dl-ncf-result" class="ml-result"></div>';
    content.innerHTML = html;
    document.getElementById('dl-predict-ncf')!.addEventListener('click', async () => {
        const btn = document.getElementById('dl-predict-ncf') as HTMLButtonElement;
        const resultDiv = document.getElementById('dl-ncf-result')!;
        btn.disabled = true;
        resultDiv.innerHTML = '<div class="loading">Generating recommendations...</div>';
        try {
            const params = {
                user_id: parseInt((document.getElementById('dl-ncf-user') as HTMLSelectElement).value),
                top_k: parseInt((document.getElementById('dl-ncf-topk') as HTMLInputElement).value) || 10,
            };
            const res = await window.api.mlPredict('dl-ncf-recommend', params);
            if (res.success && res.data) {
                const d = res.data as Record<string, any>;
                const recs = d.recommendations as Record<string, any>[];
                let rhtml = `<h3 style="margin:20px 0 12px;font-size:16px;">Top ${recs.length} for User ${d.user_id}</h3>`;
                rhtml += `<p style="color:var(--text-secondary);margin-bottom:12px;">Method: Neural CF${d.top_predicted_rating ? ' | Top predicted: ' + d.top_predicted_rating : ''}</p>`;
                rhtml += '<div style="overflow-x:auto;"><table><tr><th>Rank</th><th>Movie</th><th>Predicted</th><th>Rating</th></tr>';
                recs.forEach((r, i) => {
                    rhtml += `<tr><td>${i + 1}</td><td>${r.title}</td><td>${r.predicted_rating ? r.predicted_rating.toFixed(1) : 'N/A'}</td><td>${r.vote_average ? '&#9733; ' + r.vote_average : 'N/A'}</td></tr>`;
                });
                rhtml += '</table></div>';
                resultDiv.innerHTML = rhtml;
            } else {
                resultDiv.innerHTML = `<div class="error-text">Error: ${res.error}</div>`;
            }
        } catch (err) {
            resultDiv.innerHTML = `<div class="error-text">Error: ${err}</div>`;
        } finally {
            btn.disabled = false;
        }
    });
}

// ===================== Content-Based Recommendation =====================

function renderDLContentRec(content: HTMLElement): void {
    content.innerHTML = `
        <h2 class="section-title">Content-Based Recommendation</h2>
        <p style="color:var(--text-secondary);margin-bottom:16px;">Find similar movies based on plot and genre using TF-IDF + cosine similarity.</p>
        <div class="dl-tab-group">
            <button class="dl-tab active" id="cb-tab-title">By Movie Title</button>
            <button class="dl-tab" id="cb-tab-search">By Text Search</button>
        </div>
        <div id="cb-panel-title">
            <div class="ml-form" style="margin-top:16px;">
                ${mlFormRow('Movie Title', '<input type="text" class="ml-input-field" id="cb-title" placeholder="e.g. The Dark Knight">')}
                ${mlFormRow('Top K', '<input type="number" class="ml-input-field" id="cb-title-topk" value="10" min="1" max="50">')}
            </div>
            <button class="btn btn-primary" id="cb-title-btn" style="margin-top:12px;">Find Similar Movies</button>
        </div>
        <div id="cb-panel-search" class="hidden">
            <div class="ml-form" style="margin-top:16px;">
                <div class="ml-form-row" style="grid-column:1/-1;">
                    <label class="ml-label">Describe what you want</label>
                    <textarea id="cb-search-text" class="dl-textarea" placeholder="e.g. A space adventure with aliens..."></textarea>
                </div>
                ${mlFormRow('Top K', '<input type="number" class="ml-input-field" id="cb-search-topk" value="10" min="1" max="50">')}
            </div>
            <button class="btn btn-primary" id="cb-search-btn" style="margin-top:12px;">Search Movies</button>
        </div>
        <div id="cb-result" class="ml-result"></div>
    `;
    const tabTitle = document.getElementById('cb-tab-title')!;
    const tabSearch = document.getElementById('cb-tab-search')!;
    const panelTitle = document.getElementById('cb-panel-title')!;
    const panelSearch = document.getElementById('cb-panel-search')!;
    tabTitle.addEventListener('click', () => {
        tabTitle.classList.add('active'); tabSearch.classList.remove('active');
        panelTitle.classList.remove('hidden'); panelSearch.classList.add('hidden');
    });
    tabSearch.addEventListener('click', () => {
        tabSearch.classList.add('active'); tabTitle.classList.remove('active');
        panelSearch.classList.remove('hidden'); panelTitle.classList.add('hidden');
    });
    const renderRecResults = (recs: any[], queryLabel: string) => {
        const resultDiv = document.getElementById('cb-result')!;
        if (!recs || recs.length === 0) { resultDiv.innerHTML = '<div class="error-text">No results found.</div>'; return; }
        let html = `<h4 style="margin:12px 0;">${queryLabel}</h4>`;
        html += '<div style="overflow-x:auto;"><table><tr><th>#</th><th>Title</th><th>Similarity</th><th>Genres</th><th>Rating</th></tr>';
        recs.forEach((r: any, i: number) => {
            const simPct = Math.round((r.similarity || 0) * 100);
            html += `<tr><td>${i + 1}</td><td>${r.title}</td><td>
                <div style="display:flex;align-items:center;gap:6px;">
                    <div style="width:60px;height:8px;background:#e2e8f0;border:1px solid #000;"><div style="width:${simPct}%;height:100%;background:var(--primary);"></div></div>
                    <span>${simPct}%</span>
                </div></td><td style="font-size:12px;">${r.genres || '-'}</td><td>${r.vote_average || 'N/A'}</td></tr>`;
        });
        html += '</table></div>';
        resultDiv.innerHTML = html;
    };
    document.getElementById('cb-title-btn')!.addEventListener('click', async () => {
        const btn = document.getElementById('cb-title-btn') as HTMLButtonElement;
        const title = (document.getElementById('cb-title') as HTMLInputElement).value.trim();
        const topK = parseInt((document.getElementById('cb-title-topk') as HTMLInputElement).value) || 10;
        if (!title) return;
        btn.disabled = true;
        document.getElementById('cb-result')!.innerHTML = '<div class="loading">Searching...</div>';
        try {
            const res = await window.api.mlPredict('recommend-content', { title, top_k: topK });
            if (res.success && res.data) {
                const d = res.data as Record<string, any>;
                if (d.error) { document.getElementById('cb-result')!.innerHTML = `<div class="error-text">${d.error}</div>`; return; }
                renderRecResults(d.recommendations, `Movies similar to "${d.query_movie}"`);
            }
        } catch (err) { document.getElementById('cb-result')!.innerHTML = `<div class="error-text">Error: ${err}</div>`; }
        finally { btn.disabled = false; }
    });
    document.getElementById('cb-search-btn')!.addEventListener('click', async () => {
        const btn = document.getElementById('cb-search-btn') as HTMLButtonElement;
        const text = (document.getElementById('cb-search-text') as HTMLTextAreaElement).value.trim();
        const topK = parseInt((document.getElementById('cb-search-topk') as HTMLInputElement).value) || 10;
        if (!text) return;
        btn.disabled = true;
        document.getElementById('cb-result')!.innerHTML = '<div class="loading">Searching...</div>';
        try {
            const res = await window.api.mlPredict('recommend-content-search', { text, top_k: topK });
            if (res.success && res.data) {
                const d = res.data as Record<string, any>;
                if (d.error) { document.getElementById('cb-result')!.innerHTML = `<div class="error-text">${d.error}</div>`; return; }
                renderRecResults(d.recommendations, 'Search Results');
            }
        } catch (err) { document.getElementById('cb-result')!.innerHTML = `<div class="error-text">Error: ${err}</div>`; }
        finally { btn.disabled = false; }
    });
}

// ===================== Time Series =====================

function renderDLTimeSeries(content: HTMLElement): void {
    content.innerHTML = `
        <h2 class="section-title">Time Series Forecasting</h2>
        <p style="color:var(--text-secondary);margin-bottom:16px;">Enter a future year (2026-2035) to predict movie industry metrics for that year.</p>
        <div class="ml-form">
            ${mlFormRow('Year', '<input type="number" class="ml-input-field" id="ts-year" min="2026" max="2035" value="2026" placeholder="2026-2035">')}
            ${mlFormRow('Metric', '<select class="ml-input-field" id="ts-metric"><option value="total_revenue">Total Revenue</option><option value="movie_count">Movie Count</option><option value="avg_rating">Average Rating</option><option value="avg_budget">Average Budget</option><option value="avg_revenue">Average Revenue</option></select>')}
        </div>
        <button class="btn btn-primary" id="ts-forecast-btn" style="margin-top:12px;">Predict</button>
        <div id="ts-result" class="ml-result"></div>
    `;
    document.getElementById('ts-forecast-btn')!.addEventListener('click', async () => {
        const btn = document.getElementById('ts-forecast-btn') as HTMLButtonElement;
        const metric = (document.getElementById('ts-metric') as HTMLSelectElement).value;
        const yearVal = parseInt((document.getElementById('ts-year') as HTMLInputElement).value);
        if (isNaN(yearVal) || yearVal < 2026 || yearVal > 2035) {
            document.getElementById('ts-result')!.innerHTML = '<div class="error-text">Please enter a year between 2026 and 2035</div>';
            return;
        }
        btn.disabled = true;
        const resultDiv = document.getElementById('ts-result')!;
        resultDiv.innerHTML = '<div class="loading">Forecasting...</div>';
        try {
            const [forecastRes, infoRes] = await Promise.all([
                window.api.mlPredict('timeseries-forecast', { metric, year: yearVal }),
                window.api.mlPredict('timeseries-info', {}),
            ]);
            if (!forecastRes.success || !infoRes.success) {
                resultDiv.innerHTML = '<div class="error-text">Error: ' + (forecastRes.error || infoRes.error || 'Unknown') + '</div>';
                return;
            }
            const fc = (forecastRes as any).data as Record<string, any>;
            if (fc.error) {
                resultDiv.innerHTML = `<div class="error-text">${fc.error}</div>`;
                return;
            }
            const info = (infoRes as any).data as Record<string, any>;
            const pred = fc.prediction as Record<string, any>;
            const metricLabel = metric.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());

            let html = `<div class="ml-prediction-card" style="border-color:var(--primary);">
                <div class="ml-prediction-model">Best Model: ${info.winner || 'SARIMAX'}</div>
                <div class="ml-prediction-detail">Historical data range: ${info.year_range?.[0] || '?'} - ${info.year_range?.[1] || '?'}</div>
            </div>`;

            if (pred && pred.source === 'forecast') {
                const bestVal = pred.best_value;
                const stepsInfo = pred.steps_ahead ? ` (${pred.steps_ahead} years ahead)` : '';
                const display = bestVal != null ? (bestVal > 10000 ? `$${(bestVal / 1e6).toFixed(1)}M` : bestVal.toFixed(2)) : 'N/A';
                html += `<div class="ml-prediction-card ml-success" style="margin-top:16px;">
                    <div class="ml-prediction-model">Prediction for ${yearVal}${stepsInfo}</div>
                    <div class="ml-prediction-value">${display}</div>
                    <div class="ml-prediction-detail">Best model: ${pred.best_model}</div>
                </div>`;

                const models = pred.models as Record<string, number>;
                if (models && Object.keys(models).length > 0) {
                    html += '<h4 style="margin:16px 0 8px;">Model Comparison</h4>';
                    html += '<div style="overflow-x:auto;"><table><tr><th>Model</th><th>Predicted Value</th></tr>';
                    for (const [name, val] of Object.entries(models)) {
                        const vDisplay = val > 10000 ? `$${(val / 1e6).toFixed(1)}M` : val.toFixed(2);
                        const isBest = name === pred.best_model ? ' style="font-weight:bold;color:var(--primary);"' : '';
                        html += `<tr${isBest}><td>${name}${name === pred.best_model ? ' ★' : ''}</td><td>${vDisplay}</td></tr>`;
                    }
                    html += '</table></div>';
                }
            } else if (pred && pred.source === 'historical') {
                const v = pred.value;
                const display = v > 10000 ? `$${(v / 1e6).toFixed(1)}M` : v.toFixed(2);
                html += `<div class="ml-prediction-card" style="margin-top:16px;border-color:#f59e0b;">
                    <div class="ml-prediction-model">Historical Data for ${yearVal}</div>
                    <div class="ml-prediction-value">${display}</div>
                    <div class="ml-prediction-detail">This is actual historical data, not a forecast</div>
                </div>`;
            } else if (pred && pred.source === 'no_data') {
                html += `<div class="ml-prediction-card" style="margin-top:16px;border-color:#ef4444;">
                    <div class="ml-prediction-model">No Data for ${yearVal}</div>
                    <div class="ml-prediction-detail">The year ${yearVal} falls within the data range but has no recorded data for this metric.</div>
                </div>`;
            }

            const historical = fc.historical as any[];
            if (historical && historical.length > 0) {
                html += `<h4 style="margin:16px 0 8px;">Recent ${metricLabel} Trend</h4>`;
                html += '<div style="overflow-x:auto;"><table><tr><th>Year</th><th>Value</th></tr>';
                historical.slice(-10).forEach((r: any) => {
                    const v = r.value as number;
                    const display = v > 10000 ? `$${(v / 1e6).toFixed(1)}M` : v.toFixed(2);
                    html += `<tr><td>${r.year}</td><td>${display}</td></tr>`;
                });
                html += '</table></div>';
            }

            resultDiv.innerHTML = html;
        } catch (err) {
            resultDiv.innerHTML = `<div class="error-text">Error: ${err}</div>`;
        } finally {
            btn.disabled = false;
        }
    });
}
