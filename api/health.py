from api.config import settings
from api.database import async_session_factory
from api.services.queue import redis_available


async def check_database() -> bool:
    try:
        from sqlalchemy import text

        async with async_session_factory() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def get_health_status() -> dict:
    db_ok = await check_database()
    redis_ok = redis_available()

    checks = {
        "database": "ok" if db_ok else "error",
        "redis": "ok" if redis_ok else "unavailable",
    }

    if not db_ok:
        overall = "unhealthy"
    elif not redis_ok:
        overall = "degraded"
    else:
        overall = "ok"

    return {
        "status": overall,
        "version": settings.app_version,
        "environment": settings.environment,
        "checks": checks,
    }
