from functools import wraps
from dataclasses import dataclass


class Watcher(ABC):
    def __init__(self, *senders):
        self.senders = senders # It will be an iterable of Senders

    def watch(self, func):
        @wraps
        def wrapper(*args, **kwargs):
            # test version
            try:
                return func(*args, **kwargs)
            except Exception as exp:
                print(exp)
                raise

        return wrapper
