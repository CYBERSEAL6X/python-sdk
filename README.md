# CYBERSEAL6X Python SDK

The project-source Python client connects to the CYBERSEAL6X prompt security API.
It provides synchronous and asynchronous clients for prompt and batch scans,
account activity, and development audio scans. Your application is responsible
for deciding how to use the signals.

## Published package compatibility

Version 1.0.0 on [PyPI](https://pypi.org/project/cyberseal6x/) rejects current
`cs6x_` keys and does not map the current single-scan response. The examples
below describe the project-source version 1.1.0. Until a compatible release is published,
install from project source or use the REST API.

## Installation

Once version 1.1.0 or newer is available on PyPI, install it with:

```shell
python -m pip install "cyberseal6x>=1.1.0"
```

Alternatively, with the project source available, install from the project root:

```shell
python -m pip install ./python-sdk
```

On Windows PowerShell, `python -m pip install .\python-sdk` also works. The
package declares Python 3.8 or later and installs `httpx`; the regular
installation supports both synchronous and asynchronous clients.

## Test locally without an account

From the project root, install the SDK's development dependencies and the
project's Node dependencies. Node 22.13 or later is required for the local
SQLite test fixture. For example, in Windows PowerShell:

```powershell
python -m pip install -e ".\python-sdk[dev]"
npm ci
python -m pytest python-sdk\tests -q
$env:CYBERSEAL_SDK_TEST_PYTHON = (Get-Command python).Source
node --test tests\sdk-server-integration.test.mjs
Remove-Item Env:\CYBERSEAL_SDK_TEST_PYTHON
```

The integration test runs the real SDK against local API handlers with an
in-memory database, a synthetic key, simulated AMMO and simulated AI. It
checks synchronous and asynchronous scans and batch jobs, activity, and
refund handling. It does not test a deployed Worker, real AI, or live billing.

## Get started

Sign in to the dashboard for the environment you intend to use and create an API
key with the `prompt:scan` scope. Keep the key on a trusted server, and set
`CYBERSEAL6X_API_KEY` in its environment. Do not put keys in browser code or
commit them to source control.

```python
import os
from cyberseal6x import CyberSeal

with CyberSeal(
    api_key=os.environ["CYBERSEAL6X_API_KEY"],
    base_url=os.environ["CYBERSEAL6X_BASE_URL"],
) as client:
    result = client.scan("Text to analyze")
    print("Scan ID:", result.scan_id)
    print("Risk score:", result.risk_score)
    print("Recommendation:", result.recommendation)
    print("Detection layers:", result.metadata.get("layers"))
    print("Vector status:", result.metadata.get("vector_search_status"))
    for threat in result.threats:
        print(threat.type, threat.description)
```

Set `CYBERSEAL6X_BASE_URL` to the origin of the intended environment, without
`/api/v1`. If omitted, the client's default is `https://cyberseal6x.com`.
Verify that the target environment supports the operation before using it.
Prompts must be non-empty and are limited to 10,000 characters for single scans.
Higher API risk scores indicate more risk; a low score or `ALLOW` is not a
guarantee that content is safe.
For current API responses, `metadata["layers"]` and
`metadata["vector_search_status"]` expose available layer details. A missing
or untriggered layer can indicate that it was skipped or unavailable; use
these fields when applying your own policy.
The optional `skip_ml=True` and `skip_vector=True` arguments deliberately skip
analysis layers and can reduce detection. Both default to `False`.

## Async client

```python
import asyncio
import os
from cyberseal6x import AsyncCyberSeal

async def main():
    async with AsyncCyberSeal(
        api_key=os.environ["CYBERSEAL6X_API_KEY"],
        base_url=os.environ["CYBERSEAL6X_BASE_URL"],
    ) as client:
        result = await client.scan("Text to analyze")
        print(result.scan_id, result.risk_score)

asyncio.run(main())
```

## Batch jobs

Submit up to 10,000 items, poll the job and page through its results. Each item
is limited to 10,000 UTF-16 code units. Webhooks are disabled.
Check the job status before requesting results; a failed job may have partial
results. The helper's risk counts describe the returned page, not the whole job.
Batch scans run rules only. Their default `BLOCK` recommendation threshold is
70 and can be changed with `threshold`. Single scans can use additional
layers, and their rules decision uses 85, so results can differ between modes.

```python
import os
from cyberseal6x import CyberSeal

with CyberSeal(
    api_key=os.environ["CYBERSEAL6X_API_KEY"],
    base_url=os.environ["CYBERSEAL6X_BASE_URL"],
) as client:
    job = client.scan_batch([
        {"id": "item-1", "text": "First input"},
        {"id": "item-2", "text": "Second input"},
    ])
    job = client.wait_for_batch(job.batch_id, poll_interval=5, timeout=300)
    print("Job status:", job.status, "failed items:", job.failed)

    offset = 0
    while True:
        page = client.get_batch_results(job.batch_id, limit=100, offset=offset)
        for item in page.results:
            print(item["id"], item["risk_score"])
        if not page.pagination or not page.pagination["has_more"]:
            break
        offset += len(page.results)
```

`wait_for_batch` returns a job for either completed or failed status and raises
`TimeoutError` if its timeout expires. A timeout does not cancel the job.
The deadline limits polling, retry delays and per-request inactivity timeouts.
It cannot guarantee a hard wall-clock limit for an in-flight request.
The async client also provides `get_batch` and `wait_for_batch`.
`threshold` and `context` are not supported for single scans. Do not pass a
`callback_url` to batch scans while webhooks are disabled.

## Account activity and audio

The synchronous and asynchronous clients expose `get_ammo_balance()`,
`get_usage(limit=50, offset=0)`, and `get_scan_analytics(days=30, limit=100)`.
They return API response dictionaries for the API key owner. Usage accepts
limits 1-100 and non-negative offsets; analytics accepts days 1-3650 and
limits 1-1000. History and scan analytics require the updated server routes
in this project; they are not available through an older deployment.
`get_analytics()` exposes summary values such as `threats_detected` and
`recorded_ammo_used`; unavailable values are `None`, not zero. Detected threats
are not the same as blocked threats.
The `prompt:scan` scope grants access to the owner's scan history and analytics
on the updated server; treat such keys as sensitive.

`scan_audio(pcm)` is available only in the development environment when its
audio service is configured. Pass raw signed 16-bit little-endian PCM at
16 kHz, mono, with an even length of 2-960,000 bytes (30 seconds maximum).
Alternatively, pass a PCM WAV file with `scan_audio(wav_bytes, audio_format="wav")`.
It must use the same mono, 16 kHz, 16-bit format, with at most 960,000 PCM
bytes and 1,025,536 total file bytes. Compressed or stereo WAV files and other
sample rates are not supported. This option also works with `AsyncCyberSeal`;
it requires the updated server and is not yet a deployed release.
The returned dictionary includes
the transcript, scan ID, detection layers, vector status, and warnings.
If an `APIError` has a `scan_id`, retain it for support, especially after an
audio refund failure. Never automatically retry a scan on an uncertain outcome.

Email OAuth operations and administrative services require their respective
browser sessions and permissions; ordinary SDK API keys do not provide access.
Availability, billing and supported methods depend on the target environment.

## Costs, errors and safety

In the development environment, a successful API scan uses one AMMO. Batch
submission checks for sufficient AMMO before processing; charges and
availability can differ by environment. An interrupted request may still be
charged, so check scan history or job status before retrying. The client
automatically retries eligible GET failures, not POST requests.

Handle `AuthenticationError`, `InvalidRequestError`, `RateLimitError` and
`APIError`, as well as network and timeout errors. The service can return
insufficient-AMMO, rate-limit and service errors. Analysis layers can be skipped
or unavailable. Apply your own policy and safeguards, and review applicable
data-handling arrangements before submitting sensitive information.
When the server supplies a valid `Retry-After` header, `RateLimitError.retry_after`
contains the delay in seconds; rate-limited requests are not retried automatically.
When the development server's fail-closed policy is enabled, an unavailable
required analysis layer returns HTTP 503 after refund handling instead of a
paid fallback. An `APIError.scan_id` identifies the reservation for support.
Explicitly skipped layers and decisive fast paths are not treated as outages.

## Reference and support

- [API documentation](https://cyberseal6x.com/tools/api-docs)
- [SDK documentation](https://cyberseal6x.com/tools/sdk-docs)
- [Dashboard](https://cyberseal6x.com/dashboard)
- [PyPI listing](https://pypi.org/project/cyberseal6x/)
- Support: security@cyberseal6x.com

The SDK is licensed under the [MIT License](LICENSE).
