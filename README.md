# PrivacyLens

Privacy risk intelligence for iOS apps — aggregates App Store nutrition labels, privacy policies, and tracker databases into a clear A–F grade.

**Repository:** https://github.com/mayurya-gif/PrivacyLens

## Phase 1 checkpoint — Backend foundation

### Quick start (Docker)

```bash
cp .env.example .env
docker compose up --build
```

API available at `http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

### Apply migrations manually

```bash
pip install -r requirements.txt
alembic upgrade head
```

### Local development (without Docker)

Run these from the **repo root** (`PrivacyLens/`), not from `web/`.

**First-time setup:**

```bash
npm run setup:api
cp .env.example .env
alembic upgrade head
```

**Start the API** (auto-starts Postgres + Redis via Docker if needed):

```bash
npm run dev:api
```

Or start dependencies first, then the API:

```bash
npm run dev:deps   # Docker: Postgres + Redis + migrations
npm run dev:api
```

One-shot:

```bash
npm run dev:full
```

Equivalent manual command from repo root:

```bash
source .venv/bin/activate
uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
```

Requires PostgreSQL and Redis. **Without Docker**, dependencies are installed via Homebrew:

```bash
npm run dev:deps   # brew install + start postgresql@16 and redis
npm run dev:api
```

With Docker Desktop, `dev:deps` uses Docker instead.

If you see `Address already in use` on port 8000, a previous API process is still running:

```bash
npm run stop:api
npm run dev:api
```

### API endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| GET | `/search?q=` | Search App Store apps |
| GET | `/apps/{bundle_id}` | Get cached app profile |
| POST | `/apps/analyze` | Start analysis (async; use `?sync=true` for inline) |
| GET | `/apps/{bundle_id}/status` | Poll async analysis job status |
| GET | `/apps/{bundle_id}/score` | Get risk score only |
| GET | `/apps/{bundle_id}/scores/history` | Score history for charts |
| POST | `/trackers/refresh` | Reload Exodus + DDG tracker databases |
| GET | `/trackers/stats` | Tracker database count |

### Example

```bash
# Search
curl "http://localhost:8000/search?q=signal"

# Analyze (async by default — returns immediately, poll for completion)
curl -X POST http://localhost:8000/apps/analyze \
  -H "Content-Type: application/json" \
  -d '{"bundleId": "org.whispersystems.signal"}'

# Poll analysis status
curl http://localhost:8000/apps/org.whispersystems.signal/status

# Synchronous analyze (dev/testing, no worker required)
curl -X POST "http://localhost:8000/apps/analyze?sync=true" \
  -H "Content-Type: application/json" \
  -d '{"bundleId": "org.whispersystems.signal"}'
```

### Run tests

```bash
pytest
```

## Project structure

```
privacylens/
├── api/                  # FastAPI backend (Phase 1)
├── ios/                  # SwiftUI iOS app (Phase 2)
├── web/                  # Next.js dashboard (Phase 3)
├── migrations/           # Alembic migrations
├── tests/
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

## Environment variables

See `.env.example` for required variables.

**Note:** Policy NLP extraction uses Claude when `ANTHROPIC_API_KEY` is set; otherwise a heuristic fallback is used for local development.

## Phase 3 checkpoint — Web dashboard

From the repo root (starts **API + worker + web** together):

```bash
npm run dev
```

Open `http://localhost:3000`.

Or run separately:

```bash
npm run dev:api    # terminal 1 — API + worker
npm run dev:web    # terminal 2 — web only (needs API running)
```

| Route | Description |
|-------|-------------|
| `/` | Landing + search |
| `/app/[bundleId]` | Shareable app privacy profile |
| `/compare` | Side-by-side comparison |

See `web/README.md` for deployment details.

## Async analysis (Redis + RQ)

Policy NLP runs in a background worker by default:

```bash
# Start API + worker
docker compose up --build

# Or run worker locally
rq worker analysis --url redis://localhost:6379
```

Flow:
1. `POST /apps/analyze` → returns profile with `"analysisStatus": "pending"`
2. Worker runs Claude policy extraction + scoring
3. `GET /apps/{bundleId}` or `/status` → poll until `"analysisStatus": "complete"`

Falls back to synchronous analysis if Redis is unavailable.

## Phase 5 checkpoint — Production polish

### API hardening

- Structured error responses (`not_found`, `analysis_failed`, `internal_error`)
- Enhanced `/health` with database and Redis checks (`ok` / `degraded` / `unhealthy`)
- Rate limiting via SlowAPI (Redis-backed; in-memory fallback when Redis is down)
  - Search: 30/min · Analyze: 10/min · Default: 120/min

### Web UX

- Loading skeletons on app detail pages
- Error boundary with retry on app detail
- `AnalysisPending` component polls until scoring completes

### Deploy

**API + worker (Railway):**

1. Create a Railway project from this repo
2. Add PostgreSQL and Redis plugins
3. Deploy the `web` process from `Procfile` (API)
4. Add a second service using the `worker` process from `Procfile`
5. Set `DATABASE_URL`, `REDIS_URL`, `ANTHROPIC_API_KEY`, `CORS_ORIGINS`, `ENVIRONMENT=production`

**Web (Vercel):**

```bash
cd web && vercel
```

Set `API_URL` and `NEXT_PUBLIC_API_URL` to your Railway API URL.

### Quick run (all services)

From the repo root:

```bash
npm run dev:deps   # once: Postgres + Redis
npm run dev        # API + worker + web
```

## Phase 6 checkpoint — Premium + score history

### Score history
- Re-analyses append new rows instead of replacing prior scores
- `GET /apps/{bundleId}/scores/history` — up to 30 data points for charts
- Web: Recharts line chart on app detail pages
- iOS: Swift Charts score history on app detail

### iOS freemium (StoreKit 2)
| Free | Pro |
|------|-----|
| 5 analyses/day | Unlimited analyses |
| 5 watchlist apps | Unlimited watchlist |
| No grade alerts | Grade change alerts |

Product ID: `com.privacylens.pro.monthly`

Local StoreKit testing: attach `ios/PrivacyLens.storekit` in Xcode scheme → Options → StoreKit Configuration. Enable **Debug: Premium** toggle in the paywall for simulator testing without a purchase.
