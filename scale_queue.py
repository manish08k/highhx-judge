"""Optional Redis/Celery execution queue. Workers return results; API owns SQLite."""
import os
import free_mode

def enabled():
    return not free_mode.enabled() and bool(os.getenv('HIGHHX_REDIS_URL'))

def app():
    from celery import Celery
    url = os.environ['HIGHHX_REDIS_URL']
    a = Celery('highh', broker=url, backend=url)
    a.conf.update(task_serializer='json', result_serializer='json', accept_content=['json'], worker_prefetch_multiplier=1, task_acks_late=True, task_reject_on_worker_lost=True, result_expires=3600, broker_transport_options={'visibility_timeout':7200}, task_time_limit=3600)
    if url.startswith('rediss://'):
        import ssl
        verify = {'ssl_cert_reqs': ssl.CERT_REQUIRED}
        a.conf.update(broker_use_ssl=verify, redis_backend_use_ssl=verify)
    a.conf.update(broker_connection_retry_on_startup=True)
    return a

def execute_batch(lang, items):
    if not items: return []
    from celery import group
    a = app()
    if os.getenv('HIGHHX_NATIVE_BACKEND') == 'docker':
        size = len(items)  # one container per submission: compile once
    else:
        size = max(1, min(100, int(os.getenv('HIGHHX_TASK_CHUNK', '25'))))
    tasks = group(a.signature('highh.execute', args=[lang, items[i:i+size]]) for i in range(0,len(items),size))
    result = tasks.apply_async()
    try:
        batches = result.get(timeout=3600)
        return [row for batch in batches for row in batch]
    finally:
        result.forget()
