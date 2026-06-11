from app.core.config import get_settings


settings = get_settings()

try:
    from celery import Celery
except ImportError:  # pragma: no cover - optional runtime dependency boundary.
    celery_app = None
else:  # pragma: no cover - exercised only when Celery is installed.
    celery_app = Celery(
        "llm_wiki",
        broker=settings.redis_url,
        backend=settings.redis_url,
    )
