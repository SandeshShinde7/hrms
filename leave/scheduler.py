import calendar
import datetime as dt
import sys
from datetime import datetime, timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from dateutil.relativedelta import relativedelta


def leave_reset():
    from leave.models import LeaveType

    today = datetime.now()
    today_date = today.date()
    leave_types = LeaveType.objects.filter(reset=True)
    # Looping through filtered leave types with reset is true
    for leave_type in leave_types:
        # Looping through all available leaves
        available_leaves = leave_type.employee_available_leave.all()

        for available_leave in available_leaves:
            reset_date = available_leave.reset_date
            expired_date = available_leave.expired_date
            if reset_date == today_date:
                available_leave.update_carryforward()
                # new_reset_date = available_leave.set_reset_date(assigned_date=today_date,available_leave = available_leave)
                new_reset_date = available_leave.set_reset_date(
                    assigned_date=today_date, available_leave=available_leave
                )
                available_leave.reset_date = new_reset_date
                available_leave.save()
            if expired_date and expired_date <= today_date:
                new_expired_date = available_leave.set_expired_date(
                    available_leave=available_leave, assigned_date=today_date
                )
                available_leave.expired_date = new_expired_date
                available_leave.save()

        if (
            leave_type.carryforward_expire_date
            and leave_type.carryforward_expire_date <= today_date
        ):
            leave_type.carryforward_expire_date = leave_type.set_expired_date(
                today_date
            )
            leave_type.save()

def apply_monthly_increment():
    """
    Applies leave increments automatically based on each leave type’s settings.
    Supports both Monthly and Yearly increments.
    Handles catch-up if the server was off during increment day/month.
    """
    from datetime import datetime
    from calendar import monthrange
    from dateutil.relativedelta import relativedelta
    from leave.models import LeaveType, AvailableLeave

    today = datetime.now().date()
    current_month_start = today.replace(day=1)
    current_month_name = today.strftime("%B")

    print(f"⚙️ Checking leave increments — {current_month_name} {today.year}")

    # Only process leave types that have increment enabled
    leave_types = LeaveType.objects.filter(increment_enabled=True, monthly_increment__gt=0)
    total_updates = 0

    for leave_type in leave_types:
        last_run = leave_type.last_increment_month
        increment_period = leave_type.increment_period
        increment_day = leave_type.increment_day or 1
        increment_month = leave_type.increment_month  # Only for yearly
        months_pending = 0

        # 🧩 Catch-up: determine months difference (if last_run exists)
        if last_run:
            months_pending = (today.year - last_run.year) * 12 + (today.month - last_run.month)
        else:
            months_pending = 1  # First-time increment

        # 🧩 Handle Monthly Increment
        if increment_period == "Monthly":
            try:
                increment_date = today.replace(day=increment_day)
            except ValueError:
                # Handle invalid day (like Feb 30)
                increment_date = today.replace(day=monthrange(today.year, today.month)[1])

            # Run if (1) due this month, and (2) today >= increment date
            if (not last_run or last_run < current_month_start) and today >= increment_date:
                print(f"🚀 Applying monthly increment for {leave_type.name} (on {increment_day}th)")
                balances = AvailableLeave.objects.filter(leave_type_id=leave_type)
                for balance in balances:
                    balance.available_days += leave_type.monthly_increment
                    balance.save(update_fields=["available_days"])
                    # Sync the LeaveType total_days for visual update (demo purpose only)
                    leave_type.total_days += leave_type.monthly_increment
                    LeaveType.objects.filter(id=leave_type.id).update(total_days=leave_type.total_days)
                    total_updates += 1
                    print(f"  ➕ {balance.employee_id}: new balance = {balance.available_days}")

                leave_type.last_increment_month = current_month_start
                LeaveType.objects.filter(id=leave_type.id).update(last_increment_month=current_month_start)

        # 🧩 Handle Yearly Increment
        elif increment_period == "Yearly":
            if increment_month == current_month_name:
                try:
                    increment_date = today.replace(day=increment_day)
                except ValueError:
                    increment_date = today.replace(day=monthrange(today.year, today.month)[1])

                if (not last_run or last_run < current_month_start) and today >= increment_date:
                    print(f"🚀 Applying yearly increment for {leave_type.name} ({increment_month} {increment_day})")
                    balances = AvailableLeave.objects.filter(leave_type_id=leave_type)
                    for balance in balances:
                        balance.available_days += leave_type.monthly_increment
                        balance.save(update_fields=["available_days"])
                        # Sync the LeaveType total_days for visual update (demo purpose only)
                        leave_type.total_days += leave_type.monthly_increment
                        leave_type.save(update_fields=["total_days"])
                        total_updates += 1
                        print(f"  ➕ {balance.employee_id}: new balance = {balance.available_days}")

                    leave_type.last_increment_month = current_month_start
                    LeaveType.objects.filter(id=leave_type.id).update(last_increment_month=current_month_start)

    # ✅ Summary output
    if total_updates:
        print(f"✅ Leave increments applied for {total_updates} leave balances.")
    else:
        print("ℹ️ No leave increments due today.")

if not any(
    cmd in sys.argv
    for cmd in ["makemigrations", "migrate", "compilemessages", "flush", "shell"]
):
    """
    Initializes and starts background tasks using APScheduler when the server is running.
    """
    from leave.scheduler import apply_monthly_increment
    scheduler = BackgroundScheduler()
    scheduler.add_job(leave_reset, "interval", seconds=20)
    try:
        apply_monthly_increment()
    except Exception as e:
        print(f"⚠️ Error running initial increment check: {e}")
    #scheduler.add_job(apply_monthly_increment, "interval", minutes=1)
    scheduler.add_job(apply_monthly_increment, "interval", hours=24)
    #scheduler.add_job(apply_monthly_increment, "cron", hour=0, minute=5)

    scheduler.start()
