"""Tiempos de servidor por consulta, sin registrar preguntas ni credenciales."""
import logging
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from time import perf_counter
from uuid import uuid4

logger = logging.getLogger('uvicorn.error.timing')
_trace = ContextVar('query_timing', default=None)


def record(stage, seconds, status='ok'):
    trace = _trace.get()
    if trace:
        logger.info('timing request=%s stage=%s seconds=%.3f status=%s',
                    trace[0], stage, seconds, status)


@contextmanager
def stage(name):
    start = perf_counter()
    status = 'ok'
    try:
        yield
    except BaseException:
        status = 'error'
        raise
    finally:
        record(name, perf_counter() - start, status)


def timed_query(function):
    @wraps(function)
    def wrapped(*args, **kwargs):
        if _trace.get():
            return function(*args, **kwargs)
        token = _trace.set((uuid4().hex, perf_counter()))
        try:
            with stage('total'):
                return function(*args, **kwargs)
        finally:
            _trace.reset(token)
    return wrapped


def first_text_emitter(emit):
    first = True
    def wrapped(kind, data):
        nonlocal first
        trace = _trace.get()
        if first and kind == 'delta' and data:
            first = False
            if trace:
                record('first_text', perf_counter() - trace[1])
        emit(kind, data)
    return wrapped
