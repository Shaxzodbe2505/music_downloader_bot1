# bot/tasks/celery_app.py
from celery import Celery

celery_app = Celery(
    'telegram_bot',
    broker='redis://localhost:6379/1',
    backend='redis://localhost:6379/2'
)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=600,
    worker_prefetch_multiplier=2,
)

# bot/tasks/download_tasks.py
from bot.tasks.celery_app import celery_app

@celery_app.task(bind=True, max_retries=3)
def download_media_task(self, url: str, format: str, user_id: int):
    """Background task for downloading media."""
    try:
        # Download logic here
        return {"status": "success", "file_path": "/path/to/file"}
    except Exception as e:
        # Retry with exponential backoff
        raise self.retry(exc=e, countdown=2 ** self.request.retries)