import os
import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from django_apscheduler.jobstores import DjangoJobStore
from django.conf import settings


def backup_postgres():
    """Create a timestamped PostgreSQL backup."""
    print("🕙 Running scheduled PostgreSQL backup...")

    db_name = os.getenv("DB_NAME", "horilla_db")
    db_user = os.getenv("DB_USER", "horilla_user")
    db_pass = os.getenv("DB_PASSWORD", "horilla_pass")
    db_host = os.getenv("DB_HOST", "localhost")
    db_port = os.getenv("DB_PORT", "5432")

    # Create backup directory inside your Django project
    backup_dir = os.path.join(settings.BASE_DIR, "backups")
    os.makedirs(backup_dir, exist_ok=True)

    date_str = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M")
    file_path = os.path.join(backup_dir, f"{db_name}_{date_str}.backup")

    os.environ["PGPASSWORD"] = db_pass

    # Path to pg_dump — adjust version if different
    pg_dump_path = r"C:\Program Files\PostgreSQL\16\bin\pg_dump.exe"

    cmd = (
        f'"{pg_dump_path}" -U {db_user} -h {db_host} -p {db_port} '
        f'-F c -b -v -f "{file_path}" {db_name}'
    )

    result = os.system(cmd)

    if result == 0:
        print(f"✅ Backup successful → {file_path}")
    else:
        print("❌ Backup failed.")


def start_scheduler():
    """Start the background scheduler when Django starts."""
    scheduler = BackgroundScheduler(timezone="Asia/Kolkata")
    scheduler.add_jobstore(DjangoJobStore(), "default")

    # Run every day at 10:00 AM IST
    scheduler.add_job(
        backup_postgres,
        trigger="cron",
        hour=10,
        minute=0,
        id="daily_postgres_backup",
        replace_existing=True,
    )

    scheduler.start()
    print("✅ Backup scheduler started (daily at 10:00 AM)")
