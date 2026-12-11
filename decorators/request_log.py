from datetime import datetime
from functools import wraps

from flask import request

from singleton.requests import Requests


def request_log(view):
    """Count and time every request around the route it wraps.

    The decorator only knows the request path and the clock. It does not build
    JSON, choose a status code, or open a data file.
    """

    @wraps(view)
    def wrapper(*args, **kwargs):
        requests = Requests.get_instance()
        started = datetime.now()
        requests.count = requests.count + 1
        requests.last_path = request.path
        try:
            return view(*args, **kwargs)
        finally:
            requests.last_seconds = (datetime.now() - started).total_seconds()
            print("request", requests.count, request.path, requests.last_seconds)

    return wrapper
