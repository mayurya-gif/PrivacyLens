# PrivacyLens Web Dashboard

Next.js web frontend for shareable app privacy profiles and comparisons.

## Setup

From the repo root:

```bash
npm run dev
```

This starts the API, background analysis worker, and web dashboard together.

Or from this directory (API must already be running):

```bash
npm run dev:web
```

Do not append shell comments (e.g. `# note`) on the same line — Next.js treats extra words as a directory path.

Open `http://localhost:3000`.

Ensure the backend API is running at `http://localhost:8000` (see root README).

## Pages

| Route | Description |
|-------|-------------|
| `/` | Landing page with app search |
| `/app/[bundleId]` | Shareable app privacy profile |
| `/compare` | Side-by-side comparison of two apps |

## Stack

- Next.js 16 (App Router)
- TypeScript (strict)
- Tailwind CSS v4
- shadcn-style UI components
- TanStack Query v5
- Recharts (available for future score history charts)

## Environment

| Variable | Description |
|----------|-------------|
| `API_URL` | Backend URL for server-side fetches |
| `NEXT_PUBLIC_API_URL` | Browser API base — use `/api` (proxied via Next.js) |
| `NEXT_PUBLIC_APP_URL` | Public site URL for metadata |

## Deploy

Deploy to Vercel and set environment variables to your production API URL.

`vercel.json` includes basic security headers. Set:

| Variable | Description |
|----------|-------------|
| `API_URL` | Backend URL for server-side fetches (Railway) |
| `NEXT_PUBLIC_API_URL` | Backend URL for client-side search/analyze |

```bash
npm run build
vercel
```
