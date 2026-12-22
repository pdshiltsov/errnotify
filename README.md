# errnotify

A lightweight, extensible Python library for capturing exceptions, collecting diagnostic information, and delivering error reports through custom senders.

## Features

- Exception capturing through decorators.
- Structured exception reports.
- Full traceback and stack frame information.
- Exception chaining and exception group support.
- Optional local variables, environment, and process information.
- Custom metadata.
- JSON serialization.
- Extensible sender interface.
- Zero third-party runtime dependencies.

## Requirements

Python 3.12 or newer.

## Installation

Clone the repository and install it locally:

```bash
git clone <repository-url>
cd errnotify
uv sync
```

## Quick Start

Create a custom sender and register it with a `Watcher`:

```python
from errnotify import Watcher, Problem, BaseSender


class ConsoleSender(BaseSender):
    def send(self, problem: Problem) -> None:
        print(problem.to_json())


watcher = Watcher(
    ConsoleSender(),
    metadata={"application": "MyApp"},
)


@watcher.watch()
def main():
    return 10 / 0


main()
```

The watcher captures the exception, creates a diagnostic report, passes it to registered senders, and re-raises the original exception.

## API Reference

### Watcher

Captures exceptions raised by decorated functions and distributes diagnostic reports to registered senders.

```python
watcher = Watcher(
    sender1,
    sender2,
    metadata={"application": "MyApp"},
)
```

The `watch()` decorator accepts the following optional parameters:

| Parameter | Default | Description |
|---|---|---|
| `capture_locals` | `False` | Collect local variables from stack frames. |
| `capture_attributes` | `False` | Collect additional exception attributes. |
| `capture_environment` | `False` | Collect Python and operating system information. |
| `capture_process` | `False` | Collect process and thread information. |

```python
@watcher.watch(
    capture_locals=True,
    capture_attributes=True,
    capture_environment=True,
    capture_process=True,
)
def main():
    ...
```

### Problem

A structured diagnostic report containing information about an exception.

Reports can also be created manually:

```python
try:
    raise ValueError("Invalid value")
except Exception as error:
    problem = Problem.from_exception(error)
```

Available fields:

| Field | Description |
|---|---|
| `id` | Unique report identifier. |
| `timestamp` | Report creation time in UTC. |
| `exception` | Structured exception information. |
| `traceback` | Formatted traceback. |
| `environment` | Optional environment information. |
| `process` | Optional process information. |
| `metadata` | User-defined metadata. |

Serialization:

```python
problem.to_dict()
problem.to_json()
```

### BaseSender

An abstract base class for implementing custom delivery mechanisms.

Every sender must implement the `send()` method:

```python
from errnotify import BaseSender, Problem


class CustomSender(BaseSender):
    def send(self, problem: Problem) -> None:
        # Implement your delivery mechanism here.
        ...
```

Senders can deliver reports through Telegram, email, webhooks, logging systems, or any other mechanism.

No built-in delivery integrations are provided.

## Architecture

```
Exception
    |
    v
 Watcher
    |
    v
 Problem
    |
    +---> Sender A
    +---> Sender B
    +---> Sender C
```

## Security

Diagnostic reports may contain sensitive information, including credentials, personal data, source code, and filesystem paths.

Review and sanitize reports before transmitting them to external services.

## Limitations

- Synchronous functions only.
- No built-in delivery integrations.
- No automatic sensitive data redaction.
- Experimental and not extensively tested.

## License

GNU Affero General Public License v3.0 (AGPL-3.0-only).

See [LICENSE](LICENSE) for details.