import logging
import os
import socket
import threading

from celery.signals import worker_init, worker_ready, worker_shutdown

from scale_queue import app
import judge_health
import judge_selftest
import remote_runner
celery = app()

NAME = f'{socket.gethostname()}-{os.getpid()}'
LANGUAGES = []
STOP = threading.Event()


@worker_init.connect
def self_test(**_):
    if os.getenv('HIGHHX_NATIVE_BACKEND') != 'docker':
        return
    LANGUAGES[:] = judge_selftest.working_languages()
    if 'python' not in LANGUAGES:  # this check also proves the sandbox works
        raise SystemExit('Sandbox self-test failed; refusing to accept work')
    logging.warning('Judge languages: %s', ', '.join(LANGUAGES))


def heartbeat():
    while not STOP.is_set():
        try:
            judge_health.beat(NAME, LANGUAGES)
        except Exception:
            logging.exception('Judge heartbeat failed')
        STOP.wait(judge_health.ttl() / 3)


@worker_ready.connect
def announce(**_):
    if LANGUAGES:
        threading.Thread(target=heartbeat, daemon=True).start()


@worker_shutdown.connect
def retire(**_):
    STOP.set()
    if LANGUAGES:
        try:
            judge_health.remove(NAME)
        except Exception:
            logging.exception('Judge deregistration failed')


@celery.task(name='highh.execute')
def execute(lang, items):
    return remote_runner.execute_batch(lang, items)
