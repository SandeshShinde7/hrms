Horilla Chatbot (automation)
=============================

This mini-app provides a simple assistant automation for Horilla.

Features:
- HTTP endpoints to start automation and query status
- A small modal UI wired into the floating action button
- A scheduled runner using APScheduler that triggers the automation periodically

Configuration:
- HORILLA_CHATBOT_SCHEDULE_MINUTES (Django settings) - integer minutes between scheduled runs. Default: 5

Notes:
- This is a minimal implementation. For production use, consider:
  - Using Celery + Redis for reliable background tasks
  - Persisting status to the database or cache for multi-process deployments
  - Adding authentication/permission checks
