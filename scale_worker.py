from scale_queue import app
import remote_runner
celery = app()

@celery.task(name='highh.execute')
def execute(lang, items):
    return remote_runner.execute_batch(lang, items)
