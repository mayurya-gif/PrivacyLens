import logging

from redis import Redis
from redis.exceptions import RedisError
from rq.job import Job

from api.config import settings

logger = logging.getLogger(__name__)

ANALYSIS_QUEUE = "analysis"
JOB_KEY_PREFIX = "analysis:job:"


def get_redis() -> Redis:
    return Redis.from_url(settings.redis_url)


def _job_cache_key(bundle_id: str) -> str:
    return f"{JOB_KEY_PREFIX}{bundle_id}"


def clear_cached_job_id(bundle_id: str) -> None:
    try:
        get_redis().delete(_job_cache_key(bundle_id))
    except RedisError:
        pass


def enqueue_analysis(bundle_id: str) -> str:
    """Enqueue policy analysis job. Returns RQ job ID."""
    from rq import Queue

    redis_conn = get_redis()
    queue = Queue(ANALYSIS_QUEUE, connection=redis_conn)
    job = queue.enqueue(
        "api.jobs.analyze_job.run_analysis_job",
        bundle_id,
        job_timeout=600,
        result_ttl=86400,
        failure_ttl=86400,
    )
    redis_conn.set(_job_cache_key(bundle_id), job.id, ex=86400)
    logger.info("Enqueued analysis job %s for %s", job.id, bundle_id)
    return job.id


def get_cached_job_id(bundle_id: str) -> str | None:
    try:
        redis_conn = get_redis()
        job_id = redis_conn.get(_job_cache_key(bundle_id))
        if job_id is None:
            return None
        return job_id.decode() if isinstance(job_id, bytes) else job_id
    except RedisError:
        return None


def get_analysis_job_status(bundle_id: str) -> dict | None:
    """Return RQ job status for a bundle, if a job is tracked."""
    job_id = get_cached_job_id(bundle_id)
    if not job_id:
        return None

    try:
        redis_conn = get_redis()
        job = Job.fetch(job_id, connection=redis_conn)
    except RedisError:
        return None
    except Exception:
        return {"jobId": job_id, "status": "unknown"}

    status = job.get_status()
    result = {
        "jobId": job_id,
        "status": status,
        "bundleId": bundle_id,
    }
    if status == "failed":
        result["error"] = job.exc_info or "Analysis job failed"
    return result


def redis_available() -> bool:
    try:
        return bool(get_redis().ping())
    except RedisError:
        return False


def worker_available() -> bool:
    """True when at least one RQ worker is listening on the analysis queue."""
    if not redis_available():
        return False

    try:
        from rq import Worker

        redis_conn = get_redis()
        for worker in Worker.all(connection=redis_conn):
            queue_names = {q.name for q in worker.queues}
            if ANALYSIS_QUEUE in queue_names:
                return True
        return False
    except Exception:
        logger.debug("Could not detect RQ workers", exc_info=True)
        return False
