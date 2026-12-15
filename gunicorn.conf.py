def post_worker_init(worker):
    app = worker.wsgi
    if app.config["REMINDER_WORKER"]:
        from modules.reminders.delivery import start
        start(app)
