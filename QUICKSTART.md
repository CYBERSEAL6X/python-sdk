# Python SDK quick start

Version 1.0.0 of the [PyPI package](https://pypi.org/project/cyberseal6x/)
does not support current `cs6x_` keys or the current single-scan response.
These instructions describe version 1.1.0 and later.
To run tests without an account or paid scans, see the local test instructions
in the [README](README.md#testing).

1. Install with `python -m pip install "cyberseal6x>=1.1.0"`. Alternatively,
   from a checkout of this repository:

   ```powershell
   python -m pip install -e .
   ```

2. Sign in to the dashboard of your intended environment and create an API key
   with `prompt:scan` access. Set `CYBERSEAL6X_API_KEY` and
   `CYBERSEAL6X_BASE_URL` as environment variables on a trusted server.

3. Run a scan:

   ```python
   import os
   from cyberseal6x import CyberSeal

   with CyberSeal(
       api_key=os.environ["CYBERSEAL6X_API_KEY"],
       base_url=os.environ["CYBERSEAL6X_BASE_URL"],
   ) as client:
       result = client.scan("Text to analyze")
       print(result.scan_id, result.risk_score, result.recommendation)
   ```

Successful development scans use one AMMO, and an interrupted request may
still be charged. A low-risk result is not a guarantee of safety.

For batch jobs, account activity, development-only audio, async usage, errors
and operational guidance, see the
[README](README.md) and [API documentation](https://cyberseal6x.com/tools/api-docs).
