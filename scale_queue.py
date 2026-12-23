"""Optional Redis/Celery execution queue. Workers return results; API owns SQLite."""
import os

def enabled():
    return bool(os.getenv('HIGHHX_REDIS_URL'))

def app():
    from celery import Celery
    url = os.environ['HIGHHX_REDIS_URL']
    a = Celery('highh', broker=url, backend=url)
    a.conf.update(task_serializer='json', result_serializer='json', accept_content=['json'], worker_prefetch_multiplier=1, task_acks_late=True, task_reject_on_worker_lost=True, result_expires=3600, broker_transport_options={'visibility_timeout':7200}, task_time_limit=3600)
    return a

def execute_batch(lang, items):
    a = app()
    result = a.send_task('highh.execute', args=[lang, items])
    try:
        return result.get(timeout=3600)
    finally:
        result.forget()
