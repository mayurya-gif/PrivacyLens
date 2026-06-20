# PrivacyLens

Privacy risk intelligence for iOS apps — aggregates App Store nutrition labels, privacy policies, and tracker databases into a clear A–F grade.

**Repository:** https://github.com/mayureshkulkarni/PrivacyLens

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

1. Start PostgreSQL and Redis locally
2. Copy `.env.example` to `.env` and set `DATABASE_URL`
3. `alembic upgrade head`
4. `uvicorn api.main:app --reload`

### API endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| GET | `/search?q=` | Search App Store apps |
| GET | `/apps/{bundle_id}` | Get cached app profile |
| POST | `/apps/analyze` | Analyze app (`{"bundleId": "com.example.app"}`) |
| GET | `/apps/{bundle_id}/score` | Get risk score only |

### Example

```bash
# Search
curl "http://localhost:8000/search?q=signal"

# Analyze Signal
curl -X POST http://localhost:8000/apps/analyze \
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

```bash
cd web
cp .env.local.example .env.local
npm install
npm run dev
```

Open `http://localhost:3000`. Requires the backend API running at `http://localhost:8000`.

| Route | Description |
|-------|-------------|
| `/` | Landing + search |
| `/app/[bundleId]` | Shareable app privacy profile |
| `/compare` | Side-by-side comparison |

See `web/README.md` for deployment details.
