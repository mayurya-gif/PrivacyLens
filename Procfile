web: uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8000}
worker: rq worker analysis --url ${REDIS_URL:-redis://localhost:6379}
