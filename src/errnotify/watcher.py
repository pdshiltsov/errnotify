
from functools import wraps

from .problem import Problem
from .sender import BaseSender


class Watcher:
    def __init__(
        self,
        *senders: BaseSender,
        metadata: dict[str, str] | None = None,
    ):
        self.senders = senders
        self.metadata = dict(metadata or {})

    def watch(
        self,
        *,
        capture_locals: bool = False,
        capture_attributes: bool = False,
        capture_environment: bool = False,
        capture_process: bool = False,
    ):
        def _watch(func):
            @wraps(func)
            def wrapper(*args, **kwargs):
                try:
                    return func(*args, **kwargs)

                except Exception as exp:
                    try:
                        problem = Problem.from_exception(
                            exp,
                            capture_locals=capture_locals,
                            capture_attributes=capture_attributes,
                            capture_environment=capture_environment,
                            capture_process=capture_process,
                            metadata=self.metadata,
                        )
                    except Exception:
                        problem = None

                    if problem is not None:
                        for sender in self.senders:
                            try:
                                sender.send(problem)
                            except Exception:
                                continue

                    raise

            return wrapper

        return _watch
