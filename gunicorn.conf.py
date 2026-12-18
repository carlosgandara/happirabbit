def post_worker_init(worker):
    app = worker.wsgi
    from modules import maintenance
    maintenance.start(app)
    if app.config["REMINDER_WORKER"]:
        from modules.reminders.delivery import start
        start(app)
