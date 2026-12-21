
from __future__ import annotations

import json
import os
import platform
import socket
import sys
import threading
import traceback

from dataclasses import dataclass, field, asdict
from datetime import datetime, UTC
from typing import Self
from uuid import uuid4


def _safe_repr(value: object, limit: int = 2048) -> str:
    try:
        result = repr(value)
    except Exception:
        return "<repr failed>"

    if len(result) > limit:
        return result[:limit] + "..."

    return result


@dataclass(slots=True)
class StackFrame:
    filename: str
    function: str
    lineno: int | None
    end_lineno: int | None
    colno: int | None
    end_colno: int | None
    source: str | None
    locals: dict[str, str] | None = None


@dataclass(slots=True)
class ExceptionInfo:
    name: str
    qualname: str
    module: str
    message: str
    representation: str

    args: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    attributes: dict[str, str] = field(default_factory=dict)
    frames: list[StackFrame] = field(default_factory=list)

    cause: ExceptionInfo | None = None
    context: ExceptionInfo | None = None

    suppress_context: bool = False
    exceptions: list[ExceptionInfo] = field(default_factory=list)

    truncated: bool = False

    @classmethod
    def from_exception(
        cls,
        exception: BaseException,
        *,
        capture_locals: bool = False,
        capture_attributes: bool = False,
        max_depth: int = 16,
        _visited: frozenset[int] = frozenset(),
    ) -> Self:
        exception_type = type(exception)

        try:
            message = str(exception)
        except Exception:
            message = "<str failed>"

        info = cls(
            name=exception_type.__name__,
            qualname=exception_type.__qualname__,
            module=exception_type.__module__,
            message=message,
            representation=_safe_repr(exception),
        )

        if id(exception) in _visited or max_depth <= 0:
            info.truncated = True
            return info

        visited = _visited | {id(exception)}

        info.args = [
            _safe_repr(arg)
            for arg in exception.args
        ]

        info.notes = [
            note if isinstance(note, str) else _safe_repr(note)
            for note in getattr(exception, "__notes__", [])
        ]

        info.suppress_context = exception.__suppress_context__

        # Additional exception attributes.
        if capture_attributes:
            info.attributes = {
                name: _safe_repr(value)
                for name, value in vars(exception).items()
                if name != "__notes__"
            }

            # Attributes of built-in exception classes
            # are not necessarily stored in __dict__.
            known_attributes = (
                "errno",
                "strerror",
                "filename",
                "filename2",
                "winerror",
                "name",
                "path",
                "obj",
                "lineno",
                "end_lineno",
                "offset",
                "end_offset",
                "text",
                "encoding",
                "object",
                "start",
                "end",
                "reason",
                "value",
                "code",
                "characters_written",
            )

            for name in known_attributes:
                try:
                    value = getattr(exception, name)
                except Exception:
                    continue

                info.attributes[name] = _safe_repr(value)

        # Structured traceback.
        summary = traceback.extract_tb(
            exception.__traceback__
        )

        raw_tb = exception.__traceback__

        for frame in summary:
            local_values = None

            if capture_locals and raw_tb is not None:
                local_values = {
                    name: _safe_repr(value)
                    for name, value
                    in raw_tb.tb_frame.f_locals.copy().items()
                }

            info.frames.append(
                StackFrame(
                    filename=frame.filename,
                    function=frame.name,
                    lineno=frame.lineno,
                    end_lineno=frame.end_lineno,
                    colno=frame.colno,
                    end_colno=frame.end_colno,
                    source=frame.line,
                    locals=local_values,
                )
            )

            if raw_tb is not None:
                raw_tb = raw_tb.tb_next

        # Recursive exception extraction.
        def extract(error: BaseException) -> Self:
            return cls.from_exception(
                error,
                capture_locals=capture_locals,
                capture_attributes=capture_attributes,
                max_depth=max_depth - 1,
                _visited=visited,
            )

        if exception.__cause__ is not None:
            info.cause = extract(exception.__cause__)

        if exception.__context__ is not None:
            info.context = extract(exception.__context__)

        if isinstance(exception, BaseExceptionGroup):
            info.exceptions = [
                extract(error)
                for error in exception.exceptions
            ]

        return info


@dataclass(slots=True)
class EnvironmentInfo:
    python_version: str
    python_implementation: str
    executable: str
    os: str
    os_release: str
    os_version: str
    architecture: str
    hostname: str

    @classmethod
    def collect(cls) -> Self:
        return cls(
            python_version=platform.python_version(),
            python_implementation=platform.python_implementation(),
            executable=sys.executable,
            os=platform.system(),
            os_release=platform.release(),
            os_version=platform.version(),
            architecture=platform.machine(),
            hostname=socket.gethostname(),
        )


@dataclass(slots=True)
class ProcessInfo:
    pid: int
    ppid: int
    thread_id: int
    native_thread_id: int
    thread_name: str
    cwd: str | None

    @classmethod
    def collect(cls) -> Self:
        try:
            cwd = os.getcwd()
        except OSError:
            cwd = None

        return cls(
            pid=os.getpid(),
            ppid=os.getppid(),
            thread_id=threading.get_ident(),
            native_thread_id=threading.get_native_id(),
            thread_name=threading.current_thread().name,
            cwd=cwd,
        )


@dataclass(slots=True)
class Problem:
    exception: ExceptionInfo
    traceback: str

    id: str = field(
        default_factory=lambda: str(uuid4())
    )

    timestamp: datetime = field(
        default_factory=lambda: datetime.now(UTC)
    )

    environment: EnvironmentInfo | None = None
    process: ProcessInfo | None = None

    metadata: dict[str, str] = field(
        default_factory=dict
    )

    @classmethod
    def from_exception(
        cls,
        exception: BaseException,
        *,
        capture_locals: bool = False,
        capture_attributes: bool = False,
        capture_environment: bool = False,
        capture_process: bool = False,
        metadata: dict[str, str] | None = None,
    ) -> Self:
        timestamp = datetime.now(UTC)

        exception_info = ExceptionInfo.from_exception(
            exception,
            capture_locals=capture_locals,
            capture_attributes=capture_attributes,
        )

        formatted_traceback = "".join(
            traceback.format_exception(exception)
        )

        return cls(
            exception=exception_info,
            traceback=formatted_traceback,
            timestamp=timestamp,
            environment=(
                EnvironmentInfo.collect()
                if capture_environment
                else None
            ),
            process=(
                ProcessInfo.collect()
                if capture_process
                else None
            ),
            metadata=dict(metadata or {}),
        )

    def to_dict(self) -> dict:
        result = asdict(self)
        result["timestamp"] = self.timestamp.isoformat()
        return result

    def to_json(self, *, indent: int = 4) -> str:
        return json.dumps(
            self.to_dict(),
            ensure_ascii=False,
            indent=indent,
        )
