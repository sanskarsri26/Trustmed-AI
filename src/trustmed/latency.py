"""Opt-in, request-local timing. Only static operation names and numbers are recorded."""

import json
import logging
import os
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from threading import Lock
from time import perf_counter

_trace = ContextVar("trustmed_latency", default=None)
_lane = ContextVar("trustmed_latency_lane", default="")


class RequestTimings:
    def __init__(self):
        self.stages = {}
        self.candidates = {}
        self.lock = Lock()

    def add(self, name, seconds):
        with self.lock:
            row = self.stages.setdefault(name, {"seconds": 0.0, "count": 0})
            row["seconds"] += seconds
            row["count"] += 1


@contextmanager
def capture():
    trace = RequestTimings()
    token = _trace.set(trace)
    try:
        yield trace
    finally:
        _trace.reset(token)


@contextmanager
def lane(name):
    token = _lane.set(name + ".")
    try:
        yield
    finally:
        _lane.reset(token)


@contextmanager
def span(name):
    trace = _trace.get()
    if trace is None:
        yield
        return
    start = perf_counter()
    try:
        yield
    finally:
        trace.add(_lane.get() + name, perf_counter() - start)


def timed(name):
    def decorate(function):
        @wraps(function)
        def measured(*args, **kwargs):
            if _trace.get() is None:
                return function(*args, **kwargs)
            with span(name):
                return function(*args, **kwargs)

        return measured

    return decorate


def observe(name, seconds):
    trace = _trace.get()
    if trace is not None:
        trace.add(_lane.get() + name, seconds)


def candidates(name, rows):
    trace = _trace.get()
    if trace is not None:
        with trace.lock:
            trace.candidates[_lane.get() + name] = len(rows)
    return rows


def startup_stage(function):
    @wraps(function)
    def run(*args, **kwargs):
        if os.getenv("TRUSTMED_PROFILE_LATENCY") != "1":
            return function(*args, **kwargs)
        with capture() as trace:
            try:
                with span(function.__qualname__):
                    return function(*args, **kwargs)
            finally:
                logging.info("latency_startup %s", json.dumps(trace.stages))

    return run
