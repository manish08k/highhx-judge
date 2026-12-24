"""Optional Redis/Celery execution queue. Workers return results; API owns SQLite."""
import os
import time
import free_mode
import judge_health

def enabled():
    if os.getenv("HIGHHX_JUDGE_URL"): return False
    # Free mode may use an external judge, but only when one is named explicitly.
    allowed = not free_mode.enabled() or os.getenv('HIGHHX_NATIVE_BACKEND') == 'docker'
    return allowed and bool(os.getenv('HIGHHX_REDIS_URL'))

def app():
    from celery import Celery
    url = os.environ['HIGHHX_REDIS_URL']
    a = Celery('highh', broker=url, backend=url)
    a.conf.update(task_serializer='json', result_serializer='json', accept_content=['json'], worker_prefetch_multiplier=1, task_acks_late=True, task_reject_on_worker_lost=True, result_expires=600, broker_transport_options={'visibility_timeout':900}, task_time_limit=600, broker_pool_limit=2, redis_max_connections=10)
    if url.startswith('rediss://'):
        import ssl
        verify = {'ssl_cert_reqs': ssl.CERT_REQUIRED}
        a.conf.update(broker_use_ssl=verify, redis_backend_use_ssl=verify)
    a.conf.update(broker_connection_retry_on_startup=True)
    return a

def wait_for(result, timeout):
    """Wait for workers, giving up early if they all disappear."""
    grace = int(os.getenv('HIGHHX_WORKER_GRACE', '45'))
    started = seen = time.monotonic()
    pause = 0.1
    while not result.ready():
        now = time.monotonic()
        if os.getenv('HIGHHX_NATIVE_BACKEND') == 'docker':
            if judge_health.status()['workers']:
                seen = now
            elif now - seen > grace:
                raise RuntimeError('No healthy judge worker')
        if now - started > timeout:
            raise TimeoutError('Judge did not answer in time')
        time.sleep(pause)
        pause = min(1.0, pause * 1.5)
    return result.get(timeout=10)

def execute_batch(lang, items, timeout=1800):
    if not items: return []
    from celery import group
    a = app()
    if os.getenv('HIGHHX_NATIVE_BACKEND') == 'docker':
        size = len(items)  # one container per submission: compile once
    else:
        size = max(1, min(100, int(os.getenv('HIGHHX_TASK_CHUNK', '25'))))
    tasks = group(a.signature('highh.execute', args=[lang, items[i:i+size]]) for i in range(0,len(items),size))
    # Work nobody is waiting for any more is dropped instead of clogging the queue.
    result = tasks.apply_async(expires=timeout)
    try:
        batches = wait_for(result, timeout)
        return [row for batch in batches for row in batch]
    except Exception:
        result.revoke()
        raise
    finally:
        result.forget()
