# celery_app.py
from celery import Celery
from celery.schedules import crontab

# Single, clean Celery instance
celery = Celery(
    "parking_app",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0",
    include=["tasks"],  # auto-load tasks.py
)

# Beat schedule (uses tasks defined in tasks.py)
celery.conf.beat_schedule = {
    # Daily reminders – every day at 20:00 (8PM)
    "daily-reminders": {
        "task": "tasks.daily_reminder_job",
        # "schedule": crontab(minute="*/1"),  # for testing: every 1 minute
        "schedule": crontab(hour=20, minute=0),  # production
    },
    # Monthly report – first day of month at 01:00
    "monthly-report": {
        "task": "tasks.monthly_report_job",
        #  "schedule": crontab(minute="*/1"),  # for testing: every 1 minute
        "schedule": crontab(day_of_month=1, hour=1, minute=0)  # production
    },
}

celery.conf.timezone = "Asia/Kolkata"
celery.conf.enable_utc = False