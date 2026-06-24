import logging

from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from api.config import settings

logger = logging.getLogger(__name__)


def _storage_uri() -> str:
    if settings.environment == "test":
        return "memory://"
    try:
        from api.services.queue import redis_available

        if redis_available():
            return settings.redis_url
    except Exception:
        pass
    logger.warning("Redis unavailable for rate limiting — using in-memory storage")
    return "memory://"


limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[settings.rate_limit_default],
    storage_uri=_storage_uri(),
    strategy="fixed-window",
)


def register_rate_limiting(app) -> None:
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    logger.info("Rate limiting enabled")
