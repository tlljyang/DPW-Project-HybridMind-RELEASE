# npm Dependencies

This project uses two `package.json` files — one for the Electron desktop application and one for the Docker web frontend. All versions listed are minimum compatible versions (caret ranges).

---

## 1. Electron Desktop App (`Program/package.json`)

**Package**: `dpw-movie-analyzer` v1.0.0
**Runtime**: Node.js 18+, TypeScript 5.8

### devDependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `electron` | ^36.0.0 | Desktop application framework (Chromium + Node.js) |
| `electron-builder` | ^26.0.0 | Cross-platform packaging (AppImage / .exe / DMG) |
| `typescript` | ^5.8.0 | TypeScript compiler |
| `@types/node` | ^22.0.0 | Node.js type definitions for TypeScript |

### No runtime dependencies — the Electron app uses zero `dependencies`. All frontend logic is vanilla TypeScript/HTML/CSS. Python scripts (`analyze.py`, `predict.py`, `ai_summary.py`) are invoked as child processes and use their own pip dependencies separately.

### build configuration

- **Targets**: Linux (AppImage), Windows (portable .exe), macOS (DMG)
- **Extra resources** bundled into binary: `analyze.py`, `charts/`, `predict.py`, `ai_summary.py`, `deep_learning.py`, `AIGC.yaml`

---

## 2. Docker Web Frontend (`Docker/frontend/package.json`)

**Package**: `hybridmind-web` v1.0.0
**Runtime**: Node.js 18+, Next.js 15

### dependencies (runtime)

| Package | Version | Purpose |
|---------|---------|---------|
| `next` | ^15.1.0 | React framework (SSR, routing, API routes) |
| `react` | ^19.0.0 | UI component library |
| `react-dom` | ^19.0.0 | React DOM renderer |
| `recharts` | ^2.15.0 | Interactive charting library (line, bar, pie, area charts) |
| `class-variance-authority` | ^0.7.1 | Type-safe CSS variant utility |
| `clsx` | ^2.1.1 | Conditional className constructor |
| `tailwind-merge` | ^2.6.0 | Tailwind CSS class conflict resolution |
| `lucide-react` | ^0.468.0 | Icon library (1,400+ SVG icons) |

### dependencies (UI — Radix Primitives)

Radix UI provides unstyled, accessible headless components used as the base for shadcn/ui:

| Package | Version | Purpose |
|---------|---------|---------|
| `@radix-ui/react-slot` | ^1.1.1 | Polymorphic component composition |
| `@radix-ui/react-tabs` | ^1.1.2 | Tabbed interface (ML section switching) |
| `@radix-ui/react-dialog` | ^1.1.4 | Modal dialogs (AI summary overlay) |
| `@radix-ui/react-select` | ^2.1.4 | Dropdown select (user/model picker) |
| `@radix-ui/react-checkbox` | ^1.1.3 | Checkbox input (genre selection) |
| `@radix-ui/react-progress` | ^1.1.1 | Progress bars (analysis/ML progress) |
| `@radix-ui/react-separator` | ^1.1.1 | Horizontal/vertical dividers |
| `@radix-ui/react-scroll-area` | ^1.2.2 | Custom scrollable containers |
| `@radix-ui/react-tooltip` | ^1.1.6 | Hover tooltips |
| `@radix-ui/react-label` | ^2.1.1 | Accessible form labels |

### devDependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `typescript` | ^5.7.0 | TypeScript compiler |
| `@types/node` | ^22.0.0 | Node.js type definitions |
| `@types/react` | ^19.0.0 | React type definitions |
| `@types/react-dom` | ^19.0.0 | React DOM type definitions |
| `tailwindcss` | ^3.4.17 | Utility-first CSS framework |
| `postcss` | ^8.4.49 | CSS post-processor (required by Tailwind) |
| `autoprefixer` | ^10.4.20 | CSS vendor prefix auto-addition |
| `@tailwindcss/typography` | ^0.5.15 | Prose styling plugin for Tailwind |

---

## 3. Python Dependencies (pip)

Both applications invoke Python scripts. See `requirements.txt` for the full pinned list. Key packages:

| Package | Purpose |
|---------|---------|
| `pandas` | Data manipulation |
| `numpy` | Numerical computing |
| `matplotlib` | Chart generation |
| `seaborn` | Statistical visualization |
| `scikit-learn` | ML models (regression, classification, clustering) |
| `xgboost` | Gradient boosting |
| `lightgbm` | Gradient boosting |
| `joblib` | Model serialization |
| `torch` | Deep learning (NLP, Autoencoder, NCF) |
| `scipy` | Sparse matrix operations (SVD for recommendation) |
| `statsmodels` | SARIMAX time series forecasting |
| `fpdf2` | PDF generation (AI summary) |
| `PyYAML` | AIGC configuration parsing |
| `psycopg2` | PostgreSQL adapter (database scripts) |

---

## 4. Dependency Count Summary

| Layer | Runtime Deps | Dev Deps | Total |
|-------|-------------|----------|-------|
| Electron Desktop (npm) | 0 | 4 | **4** |
| Docker Frontend (npm) | 18 | 8 | **26** |
| Python Backend (pip) | 21 | — | **21** |
| **Total npm** | **18** | **12** | **30** |
