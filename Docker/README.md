# HybridMind Docker Deployment

Web version of HybridMind.

## Quick Start

```bash
# Option 1: Use build script (handles proxy automatically)
sudo bash build.sh
sudo bash build.sh --proxy  # if behind proxy

# Option 2: Manual
sudo docker-compose up -d --build
```

Access: **http://localhost:20000**

## Architecture

| Service | Technology | Port |
|---------|-----------|------|
| frontend | Next.js + Tailwind + shadcn + Recharts | 20000 (→ 3000) |
| backend | FastAPI + Celery | 8000 (internal) |
| worker | Celery worker | - |
| redis | Message broker | 6379 |

## Data Mounts

Data is mounted from the parent project directory (read-only except reports):

- `Dataset-Modified/` → `/data/dataset` (analysis input)
- `Analysis-Report/` → `/data/reports` (analysis output)
- `Analysis-Script/` → `/data/scripts` (Python scripts)
- `Model-Script/` → `/data/ml-scripts` (ML scripts)
- `Models/` → `/data/models` (pre-trained models)

## Features

All original Electron features are replicated:

- 35+ data analyses with interactive Recharts visualizations
- Fuzzy search for movies and keywords
- ML predictions (regression, classification, clustering, recommendations)
- AI Summary generation (Doubao Seed 2.0)
- Real-time progress via SSE

## Management

```bash
sudo docker-compose logs -f           # Follow logs
sudo docker-compose logs backend      # Backend logs only
sudo docker-compose restart worker    # Restart Celery worker
sudo docker-compose down              # Stop all services
sudo docker-compose down -v           # Stop and remove volumes
```
