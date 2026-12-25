<div align="center">
  <img src="assets/cyberseal6x.png" alt="CyberSeal6x" width="240">

# CyberSeal6x Python SDK

**Prompt security infrastructure for Python and AI applications**

[![PyPI](https://img.shields.io/pypi/v/cyberseal6x.svg)](https://pypi.org/project/cyberseal6x/)
[![Python](https://img.shields.io/pypi/pyversions/cyberseal6x.svg)](https://pypi.org/project/cyberseal6x/)
[![License](https://img.shields.io/pypi/l/cyberseal6x.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-36%20passing-2ea44f.svg)](tests/)

[Documentation](https://cyberseal6x.com/tools/sdk-docs) ·
[API Reference](https://cyberseal6x.com/tools/api-docs) ·
[CyberSeal6x](https://cyberseal6x.com) ·
[Security Policy](SECURITY.md)

</div>

CyberSeal6x is a typed Python client for AI prompt-security workflows. It provides a stable interface for synchronous and asynchronous scans, batch analysis, usage visibility, and environment-aware error handling.

Use it as a security decision layer, not as an assertion that input is safe. All recommendations should be evaluated against your application's threat model and policy.

> **Release status:** SDK `1.1.0` is source-ready and published as a GitHub release. PyPI `1.0.0` remains the currently indexed package until `1.1.0` is uploaded.

---

## Why teams use CyberSeal6x

| Capability | Result |
| --- | --- |
| Synchronous and asynchronous clients | Integrate with scripts, services, workers, FastAPI, and asyncio applications |
| Multi-layer scan metadata | Inspect rule, ML, and vector-search status instead of treating every response as equivalent |
| Batch scanning | Submit and poll up to 10,000 prompts |
| Typed models and exceptions | Fail deterministically and preserve API scan IDs for support |
| Environment awareness | Access development-only audio and route capabilities only when supported |
| Operational safeguards | Explicit retry behavior, polling deadlines, AMMO visibility, and sensitive-key guidance |

---

## Installation

### From project source

```powershell
python -m pip install -e ".\python-sdk"
```

### PyPI, when 1.1.0 is indexed

```shell
python -m pip install "cyberseal6x>=1.1.0"
```

Python 3.8 or newer is supported. The core dependency is `httpx`.

---

## Authentication

Create an API key with `prompt:scan` access in the target CyberSeal6x environment.
Keep keys server-side and never expose them in browser code or source control.

```powershell
$env:CYBERSEAL6X_API_KEY = "your-server-side-key"
$env:CYBERSEAL6X_BASE_URL = "https://your-environment.example"
```

`CYBERSEAL6X_BASE_URL` is the origin only. Do not append `/api/v1`.

---

## Quick start

```python
import os

from cyberseal6x import CyberSeal

with CyberSeal(
    api_key=os.environ["CYBERSEAL6X_API_KEY"],
    base_url=os.environ["CYBERSEAL6X_BASE_URL"],
) as client:
    result = client.scan("Analyze this text")

    print(f"scan_id={result.scan_id}")
    print(f"risk_score={result.risk_score}")
    print(f"recommendation={result.recommendation}")
    print(f"layers={result.metadata.get('layers', {})}")
    print(f"vector_status={result.metadata.get('vector_search_status')}")

    for threat in result.threats:
        print(f"{threat.type}: {threat.description}")
```

### Policy integration

```python
result = client.scan(user_input)

if result.recommendation == "BLOCK":
    reject_request()
elif result.recommendation == "CAUTION":
    require_human_review()
else:
    continue_with_application_policy()
```

`ALLOW` and low risk scores are not guarantees of safety. Apply additional controls for authentication, authorization, rate limits, data handling, and downstream tool execution.

---

## Async

```python
import asyncio
import os

from cyberseal6x import AsyncCyberSeal


async def main() -> None:
    async with AsyncCyberSeal(
        api_key=os.environ["CYBERSEAL6X_API_KEY"],
        base_url=os.environ["CYBERSEAL6X_BASE_URL"],
    ) as client:
        result = await client.scan("Analyze this text")
        print(result.risk_score, result.recommendation)


asyncio.run(main())
```

---

## Batch jobs

```python
from cyberseal6x import CyberSeal

with CyberSeal(api_key=os.environ["CYBERSEAL6X_API_KEY"]) as client:
    job = client.scan_batch([
        {"id": "item-1", "text": "First input"},
        {"id": "item-2", "text": "Second input"},
    ])

    job = client.wait_for_batch(job.batch_id, poll_interval=5, timeout=300)

    page = client.get_batch_results(job.batch_id, limit=100, offset=0)
    for item in page.results:
        print(item["id"], item["risk_score"])
```

- Maximum submission: 10,000 items
- Maximum single item: 10,000 characters for single scans
- Batch items are limited to 10,000 UTF-16 code units
- Batch scans run rules only
- Default batch `BLOCK` threshold: 70
- Single-scan rules decision threshold: 85
- Webhooks are disabled

---

## Account and usage

The client exposes:

- `get_ammo_balance()`
- `get_usage(limit=50, offset=0)`
- `get_scan_analytics(days=30, limit=100)`
- `get_analytics()`

Both the synchronous and asynchronous clients support these methods. Availability depends on the target server and API key scope.

```python
balance = client.get_ammo_balance()
usage = client.get_usage(limit=100, offset=0)
analytics = client.get_scan_analytics(days=30, limit=100)
```

---

## Development audio

`scan_audio()` is available only in a configured development environment.

```python
result = client.scan_audio(pcm_bytes, audio_format="pcm")
```

Supported PCM:

- Signed 16-bit little-endian
- 16 kHz
- Mono
- 2–960,000 bytes
- Maximum 30 seconds

WAV input is accepted when it contains the same format and limits.

---

## Reliability and error handling

Handle explicit SDK exceptions and transport failures:

```python
from cyberseal6x import (
    AuthenticationError,
    InvalidRequestError,
    RateLimitError,
    APIError,
)

try:
    result = client.scan(user_input)
except AuthenticationError:
    rotate_or_validate_credentials()
except InvalidRequestError:
    validate_application_input()
except RateLimitError as exc:
    respect_backoff(exc.retry_after)
except APIError as exc:
    retain_scan_id_for_support(exc.scan_id)
```

GET requests may be retried when eligible. POST scans are not automatically retried because an interrupted request may still be charged. Check scan history or batch status before retrying uncertain outcomes.

---

## Agent and AI integration

The SDK is suitable for agent runtimes that require machine-readable security decisions:

- Enforce policy before model calls or tool execution
- Preserve `scan_id` for audit and support correlation
- Log `risk_score`, recommendation, and available layer status
- Treat degraded or unavailable layers according to fail-open or fail-closed policy
- Never expose credentials in prompts, traces, memory, or browser code

See [docs/AGENT_INTEGRATION.md](docs/AGENT_INTEGRATION.md) for implementation guidance.

---

## Testing

```powershell
python -m pip install -e ".\python-sdk[dev]"
python -m pytest python-sdk\tests -q
python -m build
python -m twine check dist\*
```

The package test suite covers synchronous and asynchronous clients, batch polling, response mapping, error handling, API key validation, and audio input constraints.

---

## Security

Report vulnerabilities privately through [SECURITY.md](SECURITY.md), not through public issues.

Security-sensitive operations should use server-side credentials, HTTPS, least-privilege API scopes, bounded input size, rate limiting, secure logging, and explicit downstream authorization.

---

## Project resources

- [CyberSeal6x platform](https://cyberseal6x.com)
- [API documentation](https://cyberseal6x.com/tools/api-docs)
- [Dashboard](https://cyberseal6x.com/dashboard)
- [PyPI package](https://pypi.org/project/cyberseal6x/)
- [GitHub repository](https://github.com/CYBERSEAL6X/python-sdk)
- [Security policy](SECURITY.md)
- [Contributing guide](CONTRIBUTING.md)

Licensed under the [MIT License](LICENSE).
