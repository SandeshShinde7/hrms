import threading
import time
import sys
from django.http import JsonResponse
from django.shortcuts import render
from django.conf import settings

from apscheduler.schedulers.background import BackgroundScheduler


# Simple in-memory status store (process-lifetime). For production use a DB or cache.
_automation_status = {"running": False, "last_run": None, "message": "idle"}


def _automation_worker():
    global _automation_status
    _automation_status["running"] = True
    _automation_status["message"] = "automation started"
    prompt = _automation_status.get("last_prompt")
    if prompt:
        # store a simple echo to show the worker received the prompt
        _automation_status["message"] = f"processing prompt ({len(prompt)} chars)"
    # Simulate automation work; replace with real automation steps
    try:
        for i in range(5):
            # do small pieces of work without blocking main thread
            time.sleep(1)
        _automation_status["message"] = "automation completed"
    except Exception as e:
        _automation_status["message"] = f"error: {e}"
    finally:
        _automation_status["running"] = False
        _automation_status["last_run"] = time.time()


def start_automation(request):
    """HTTP endpoint to trigger automation. Starts background thread and returns status."""
    global _automation_status
    # If requested by UI to render a modal, return modal HTML instead of starting
    if request.method == "GET" and request.GET.get("render_modal"):
        # render the modal template which includes JS to call status endpoints
        return render(request, "horilla_chatbot/chat_modal.html", {"status": _automation_status})

    # Accept POST with a 'prompt' field to start the automation
    if request.method == "POST":
        prompt = request.POST.get("prompt", "")
        _automation_status["last_prompt"] = prompt
        if _automation_status.get("running"):
            return JsonResponse({"status": "already_running", "detail": _automation_status})

        thread = threading.Thread(target=_automation_worker, daemon=True)
        thread.start()
        return JsonResponse({"status": "started", "detail": _automation_status})

    # Fallback for GET without render_modal: return current status
    return JsonResponse({"status": "ok", "detail": _automation_status})


def automation_status(request):
    """Return current automation status."""
    return JsonResponse({"status": "ok", "detail": _automation_status})


def _scheduled_runner():
    """Wrapper called by APScheduler to start the automation worker if not already running."""
    global _automation_status
    if _automation_status.get("running"):
        # already running; skip this schedule
        return
    # run worker in a separate thread so the scheduled job finishes quickly
    t = threading.Thread(target=_automation_worker, daemon=True)
    t.start()


# Initialize scheduler only when not running management commands
if not any(
    cmd in sys.argv
    for cmd in ["makemigrations", "migrate", "compilemessages", "flush", "shell"]
):
    try:
        scheduler = BackgroundScheduler()
        # interval minutes from settings, default 5
        minutes = getattr(settings, "HORILLA_CHATBOT_SCHEDULE_MINUTES", 5)
        scheduler.add_job(_scheduled_runner, "interval", minutes=int(minutes))
        scheduler.start()
    except Exception:
        # Fail quietly; in some test or import environments APScheduler may not be available
        pass
