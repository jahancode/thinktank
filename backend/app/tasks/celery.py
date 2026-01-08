"""
Celery application configuration.
"""

from celery import Celery
from celery.schedules import crontab
from app.config import settings

# Create Celery app
celery_app = Celery(
    "thinktank",
    broker=settings.celery_broker,
    backend=settings.celery_backend,
    include=[
        "app.tasks.crawler",
        "app.tasks.translation",
        "app.tasks.pdf",
        "app.tasks.notification",
        "app.tasks.maintenance",
    ]
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 1 hour hard limit
    task_soft_time_limit=3000,  # 50 minutes soft limit
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)

# Beat schedule for periodic tasks
celery_app.conf.beat_schedule = {
    # Crawl all sources every 6 hours
    "crawl-all-sources": {
        "task": "app.tasks.crawler.crawl_all_sources",
        "schedule": crontab(minute=0, hour="*/6"),
    },
    # Translate pending reports every hour
    "translate-pending-reports": {
        "task": "app.tasks.translation.translate_pending_reports",
        "schedule": crontab(minute=0),
    },
    # Generate PDFs for new reports every 2 hours
    "generate-pending-pdfs": {
        "task": "app.tasks.pdf.generate_pending_pdfs",
        "schedule": crontab(minute=30, hour="*/2"),
    },
    # Send daily digest emails
    "send-daily-digests": {
        "task": "app.tasks.notification.send_daily_digests",
        "schedule": crontab(hour=8, minute=0),
    },
    # Send weekly digest emails
    "send-weekly-digests": {
        "task": "app.tasks.notification.send_weekly_digests",
        "schedule": crontab(day_of_week=1, hour=8, minute=0),
    },
    # Reset monthly quotas on 1st of each month
    "reset-monthly-quotas": {
        "task": "app.tasks.maintenance.reset_monthly_quotas",
        "schedule": crontab(day_of_month=1, hour=0, minute=0),
    },
    # Cleanup old logs and temp files daily
    "cleanup-old-data": {
        "task": "app.tasks.maintenance.cleanup_old_data",
        "schedule": crontab(hour=2, minute=0),
    },
}
