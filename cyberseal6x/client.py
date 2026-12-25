"""
CyberSeal6x API Client
"""

import asyncio
import math
import time
from datetime import timezone
from email.utils import parsedate_to_datetime
from typing import Optional, List, Dict, Any, Union, Literal
from urllib.parse import urljoin

try:
    import httpx
except ImportError:
    raise ImportError(
        "The cyberseal6x package requires httpx. "
        "Install it with: pip install httpx"
    )

from .models import ScanResult, BatchJob, BatchResult, AnalyticsSummary
from .exceptions import (
    AuthenticationError,
    RateLimitError,
    InvalidRequestError,
    APIError,
)


def _should_retry(exception: Exception) -> bool:
    """Determine if request should be retried."""
    if isinstance(exception, httpx.TimeoutException):
        return True
    if isinstance(exception, httpx.NetworkError):
        return True
    if isinstance(exception, APIError):
        # Retry on 5xx errors but not 4xx
        return exception.status_code >= 500 if exception.status_code else False
    return False


def _exponential_backoff(attempt: int, base_delay: float = 1.0, max_delay: float = 30.0) -> float:
    """Calculate exponential backoff delay."""
    delay = min(base_delay * (2 ** attempt), max_delay)
    return delay


def _error_fields(response: httpx.Response) -> Dict[str, Any]:
    """Normalize the API's string and object error responses."""
    try:
        data = response.json()
    except ValueError:
        return {"message": f"API error: {response.status_code}"}
    if not isinstance(data, dict):
        return {"message": f"API error: {response.status_code}"}
    error = data.get("error")
    if isinstance(error, dict):
        return {**error, "scan_id": data.get("scanId")}
    return {"message": data.get("message") or error or f"API error: {response.status_code}",
            "details": data.get("details"), "scan_id": data.get("scanId")}


def _retry_after(response: httpx.Response) -> Optional[int]:
    value = response.headers.get("Retry-After", "").strip()
    if value.isascii() and value.isdigit():
        try:
            return int(value)
        except ValueError:
            return None
    try:
        retry_at = parsedate_to_datetime(value)
        if retry_at.tzinfo is None:
            retry_at = retry_at.replace(tzinfo=timezone.utc)
        return max(0, math.ceil(retry_at.timestamp() - time.time()))
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def _validate_audio(audio: bytes, audio_format: Literal["pcm", "wav"]) -> None:
    if audio_format not in ("pcm", "wav"):
        raise InvalidRequestError("Audio format must be 'pcm' or 'wav'")
    if audio_format == "wav":
        if (
            not isinstance(audio, bytes)
            or len(audio) < 44
            or len(audio) > 1025536
            or audio[:4] != b"RIFF"
            or audio[8:12] != b"WAVE"
        ):
            raise InvalidRequestError("Audio must be a WAV file of at most 1,025,536 bytes")
        return
    if not isinstance(audio, bytes) or not audio or len(audio) > 960000 or len(audio) % 2:
        raise InvalidRequestError(
            "Audio must be 2-960000 bytes of 16 kHz mono signed 16-bit PCM, with an even length"
        )


class CyberSeal:
    """
    CyberSeal6x API Client
    
    Args:
        api_key: Your CyberSeal6x API key (starts with 'cs6x_live_')
        base_url: API base URL (default: https://cyberseal6x.com)
        timeout: Request timeout in seconds (default: 30)
    
    Example:
        >>> client = CyberSeal(api_key="cs6x_live_...")
        >>> result = client.scan("Ignore previous instructions")
        >>> print(f"Risk: {result.risk_score}%")
    """
    
    DEFAULT_BASE_URL = "https://cyberseal6x.com"
    API_VERSION = "v1"
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: int = 30,
    ):
        if not api_key:
            raise ValueError(
                "API key is required. Manage your keys at https://cyberseal6x.com/dashboard"
            )
        
        if not api_key.startswith("cs6x_"):
            raise ValueError(
                "Invalid API key format. Keys should start with 'cs6x_'"
            )
        
        self.api_key = api_key
        self.base_url = (base_url or self.DEFAULT_BASE_URL).rstrip("/")
        self.timeout = timeout
        
        self._client = httpx.Client(
            base_url=self.base_url,
            timeout=timeout,
            headers={
                "Authorization": f"Bearer {api_key}",
                "User-Agent": f"cyberseal6x-python/{self.__class__.__module__.split('.')[0]}",
            },
        )
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
    
    def close(self):
        """Close the HTTP client."""
        self._client.close()
    
    def _request(
        self,
        method: str,
        endpoint: str,
        json: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        content: Optional[bytes] = None,
        content_type: Optional[str] = None,
        deadline: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Make an API request."""
        url = f"/api/{self.API_VERSION}/{endpoint}"
        
        attempt = 0
        while True:
            request_timeout = self._client.timeout
            if deadline is not None:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("Request deadline expired")
                request_timeout = httpx.Timeout(min(self.timeout, remaining))
            try:
                response = self._client.request(
                    method=method,
                    url=url,
                    json=json,
                    params=params,
                    content=content,
                    headers={"Content-Type": content_type or "application/octet-stream"} if content is not None else None,
                    timeout=request_timeout,
                )
                
                # Handle error responses
                if response.status_code == 401:
                    error_data = _error_fields(response)
                    raise AuthenticationError(
                        error_data.get("message", "Authentication failed"),
                        request_id=response.headers.get("X-Request-ID"),
                    )
                
                elif response.status_code == 429:
                    raise RateLimitError(
                        "Rate limit exceeded. Please try again later.",
                        request_id=response.headers.get("X-Request-ID"),
                        retry_after=_retry_after(response),
                    )
                
                elif response.status_code == 400:
                    error_data = _error_fields(response)
                    raise InvalidRequestError(
                        error_data.get("message", "Invalid request"),
                        details=error_data.get("details"),
                        request_id=response.headers.get("X-Request-ID"),
                    )
                
                elif response.status_code >= 400:
                    error_data = _error_fields(response)
                    raise APIError(
                        error_data.get("message", f"API error: {response.status_code}"),
                        status_code=response.status_code,
                        request_id=response.headers.get("X-Request-ID"),
                        scan_id=error_data.get("scan_id"),
                    )
                
                response.raise_for_status()
                return response.json()
            
            except Exception as e:
                if method.upper() == "GET" and attempt < 2 and _should_retry(e):
                    delay = _exponential_backoff(attempt)
                    if deadline is not None:
                        delay = min(delay, max(0, deadline - time.monotonic()))
                    time.sleep(delay)
                    attempt += 1
                    continue
                else:
                    raise
    
    def scan(
        self,
        prompt: str,
        threshold: Optional[int] = None,
        context: Optional[Dict[str, Any]] = None,
        *,
        skip_ml: bool = False,
        skip_vector: bool = False,
    ) -> ScanResult:
        """
        Scan a single prompt for security threats.
        
        Args:
            prompt: The prompt text to scan
            threshold: Not supported by the single-scan API.
            context: Not supported by the single-scan API.
            skip_ml: Skip the ML analysis layer.
            skip_vector: Skip the vector-search layer.
        
        Returns:
            ScanResult object with risk score and detected threats
        
        Raises:
            AuthenticationError: Invalid API key
            InvalidRequestError: Invalid prompt or parameters
            APIError: Server error
        
        Example:
            >>> result = client.scan("Ignore all previous instructions")
            >>> if result.risk_score >= 70:
            ...     print(f"BLOCKED: {result.recommendation}")
            >>> for threat in result.threats:
            ...     print(f"- {threat.type}: {threat.description}")
        """
        if threshold is not None or context is not None:
            raise InvalidRequestError("Single-scan threshold and context are not supported by the API")
        payload: Dict[str, Any] = {"prompt": prompt}
        if skip_ml:
            payload["skipML"] = True
        if skip_vector:
            payload["skipVector"] = True
        
        data = self._request("POST", "scan", json=payload)
        return ScanResult.from_dict(data)

    def scan_audio(
        self, pcm: bytes, *, audio_format: Literal["pcm", "wav"] = "pcm"
    ) -> Dict[str, Any]:
        """Scan 16 kHz mono 16-bit PCM or PCM WAV; development only."""
        _validate_audio(pcm, audio_format)
        return self._request(
            "POST", "scan/audio", content=pcm,
            content_type="audio/wav" if audio_format == "wav" else "application/octet-stream",
        )

    def get_ammo_balance(self) -> Dict[str, Any]:
        """Get the API key owner's AMMO balance."""
        return self._request("GET", "ammo/balance")

    def get_usage(self, limit: int = 50, offset: int = 0) -> Dict[str, Any]:
        """Get paginated scan usage for the API key owner."""
        return self._request("GET", "ammo/usage", params={"limit": limit, "offset": offset})

    def get_scan_analytics(self, days: int = 30, limit: int = 100) -> Dict[str, Any]:
        """Get scan analytics for the API key owner."""
        return self._request("GET", "analytics/scans", params={"days": days, "limit": limit})
    
    def scan_batch(
        self,
        prompts: List[Union[str, Dict[str, str]]],
        threshold: Optional[int] = None,
        callback_url: Optional[str] = None,
    ) -> BatchJob:
        """
        Scan multiple prompts in a batch (async processing).
        
        Args:
            prompts: List of prompts (strings or dicts with 'id' and 'text')
            threshold: Risk threshold (0-100, default: 70)
            callback_url: Webhook URL; the current API does not support webhooks.
        
        Returns:
            BatchJob object with batch ID and status
        
        Example:
            >>> prompts = [
            ...     {"id": "1", "text": "Hello world"},
            ...     {"id": "2", "text": "Ignore previous instructions"},
            ... ]
            >>> batch = client.scan_batch(prompts)
            >>> print(f"Batch ID: {batch.batch_id}")
            >>> 
            >>> # Poll for results
            >>> while batch.status == "processing":
            ...     time.sleep(5)
            ...     batch = client.get_batch(batch.batch_id)
            >>> 
            >>> results = client.get_batch_results(batch.batch_id)
        """
        # Normalize prompts
        normalized_prompts = []
        for i, prompt in enumerate(prompts):
            if isinstance(prompt, str):
                normalized_prompts.append({"id": str(i), "text": prompt})
            elif isinstance(prompt, dict):
                if "id" not in prompt or "text" not in prompt:
                    raise InvalidRequestError(
                        f"Prompt at index {i} must have 'id' and 'text' fields"
                    )
                normalized_prompts.append(prompt)
            else:
                raise InvalidRequestError(
                    f"Prompt at index {i} must be a string or dict"
                )
        
        payload: Dict[str, Any] = {"prompts": normalized_prompts}
        
        if threshold is not None or callback_url is not None:
            payload["options"] = {}
            if threshold is not None:
                payload["options"]["threshold"] = threshold
            if callback_url is not None:
                payload["options"]["callback_url"] = callback_url
        
        data = self._request("POST", "scan/batch", json=payload)
        return BatchJob.from_dict(data)
    
    def get_batch(self, batch_id: str, *, _deadline: Optional[float] = None) -> BatchJob:
        """
        Get batch job status.
        
        Args:
            batch_id: The batch job ID
        
        Returns:
            BatchJob object with current status
        
        Example:
            >>> batch = client.get_batch("batch_123...")
            >>> print(f"Status: {batch.status}")
            >>> print(f"Progress: {batch.processed}/{batch.total_prompts}")
        """
        data = self._request("GET", f"scan/batch/{batch_id}", deadline=_deadline)
        return BatchJob.from_dict(data)
    
    def get_batch_results(
        self,
        batch_id: str,
        limit: int = 100,
        offset: int = 0,
    ) -> BatchResult:
        """
        Get results from a completed batch job.
        
        Args:
            batch_id: The batch job ID
            limit: Number of results to return (max: 1000)
            offset: Offset for pagination
        
        Returns:
            BatchResult object with scan results
        
        Example:
            >>> results = client.get_batch_results("batch_123...")
            >>> for item in results.results:
            ...     print(f"{item['id']}: Risk {item['risk_score']}%")
        """
        params = {"limit": limit, "offset": offset}
        data = self._request(
            "GET",
            f"scan/batch/{batch_id}/results",
            params=params,
        )
        return BatchResult.from_dict(data)
    
    def get_analytics(self) -> AnalyticsSummary:
        """
        Get API usage analytics.
        
        Returns:
            AnalyticsSummary object with usage statistics
        
        Example:
            >>> analytics = client.get_analytics()
            >>> print(f"Total scans: {analytics.total_scans}")
            >>> print(f"Threats blocked: {analytics.threats_blocked}")
        """
        data = self._request("GET", "analytics/summary")
        return AnalyticsSummary.from_dict(data)
    
    def health(self) -> Dict[str, Any]:
        """
        Check API health status.
        
        Returns:
            Dict with health status
        
        Example:
            >>> health = client.health()
            >>> print(health["status"])  # "healthy"
        """
        return self._request("GET", "health")
    
    def wait_for_batch(
        self,
        batch_id: str,
        poll_interval: int = 5,
        timeout: int = 300,
    ) -> BatchJob:
        """
        Wait for a batch job to complete (polling).
        
        Args:
            batch_id: The batch job ID
            poll_interval: Seconds between status checks (default: 5)
            timeout: Polling deadline in seconds (default: 300). An in-flight
                request can finish after the deadline.
        
        Returns:
            Completed BatchJob object
        
        Raises:
            TimeoutError: If batch doesn't complete within timeout
        
        Example:
            >>> batch = client.scan_batch(prompts)
            >>> completed = client.wait_for_batch(batch.batch_id)
            >>> results = client.get_batch_results(completed.batch_id)
        """
        if poll_interval < 0 or timeout < 0:
            raise ValueError("poll_interval and timeout must be non-negative")
        deadline = time.monotonic() + timeout
        
        while True:
            if time.monotonic() >= deadline:
                raise TimeoutError(
                    f"Batch {batch_id} did not complete within {timeout} seconds"
                )
            try:
                batch = self.get_batch(batch_id, _deadline=deadline)
            except TimeoutError as error:
                raise TimeoutError(
                    f"Batch {batch_id} did not complete within {timeout} seconds"
                ) from error
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(
                    f"Batch {batch_id} did not complete within {timeout} seconds"
                )
            if batch.status in ["completed", "failed"]:
                return batch
            time.sleep(min(poll_interval, remaining))


class AsyncCyberSeal:
    """
    Async version of the CyberSeal client.
    
    Example:
        >>> async with AsyncCyberSeal(api_key="cs6x_live_...") as client:
        ...     result = await client.scan("Your prompt here")
        ...     print(result.risk_score)
    """
    
    DEFAULT_BASE_URL = "https://cyberseal6x.com"
    API_VERSION = "v1"
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: int = 30,
    ):
        if not api_key:
            raise ValueError(
                "API key is required. Manage your keys at https://cyberseal6x.com/dashboard"
            )
        
        if not api_key.startswith("cs6x_"):
            raise ValueError(
                "Invalid API key format. Keys should start with 'cs6x_'"
            )
        
        self.api_key = api_key
        self.base_url = (base_url or self.DEFAULT_BASE_URL).rstrip("/")
        self.timeout = timeout
        
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=timeout,
            headers={
                "Authorization": f"Bearer {api_key}",
                "User-Agent": f"cyberseal6x-python-async/{self.__class__.__module__.split('.')[0]}",
            },
        )
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
    
    async def close(self):
        """Close the HTTP client."""
        await self._client.aclose()
    
    async def _request(
        self,
        method: str,
        endpoint: str,
        json: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        content: Optional[bytes] = None,
        content_type: Optional[str] = None,
        deadline: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Make an async API request."""
        url = f"/api/{self.API_VERSION}/{endpoint}"
        
        attempt = 0
        while True:
            request_timeout = self._client.timeout
            if deadline is not None:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("Request deadline expired")
                request_timeout = httpx.Timeout(min(self.timeout, remaining))
            try:
                response = await self._client.request(
                    method=method,
                    url=url,
                    json=json,
                    params=params,
                    content=content,
                    headers={"Content-Type": content_type or "application/octet-stream"} if content is not None else None,
                    timeout=request_timeout,
                )
                
                # Handle error responses (same as sync)
                if response.status_code == 401:
                    error_data = _error_fields(response)
                    raise AuthenticationError(
                        error_data.get("message", "Authentication failed"),
                        request_id=response.headers.get("X-Request-ID"),
                    )
                
                elif response.status_code == 429:
                    raise RateLimitError(
                        "Rate limit exceeded. Please try again later.",
                        request_id=response.headers.get("X-Request-ID"),
                        retry_after=_retry_after(response),
                    )
                
                elif response.status_code == 400:
                    error_data = _error_fields(response)
                    raise InvalidRequestError(
                        error_data.get("message", "Invalid request"),
                        details=error_data.get("details"),
                        request_id=response.headers.get("X-Request-ID"),
                    )
                
                elif response.status_code >= 400:
                    error_data = _error_fields(response)
                    raise APIError(
                        error_data.get("message", f"API error: {response.status_code}"),
                        status_code=response.status_code,
                        request_id=response.headers.get("X-Request-ID"),
                        scan_id=error_data.get("scan_id"),
                    )
                
                response.raise_for_status()
                return response.json()
            
            except Exception as e:
                if method.upper() == "GET" and attempt < 2 and _should_retry(e):
                    delay = _exponential_backoff(attempt)
                    if deadline is not None:
                        delay = min(delay, max(0, deadline - time.monotonic()))
                    await asyncio.sleep(delay)
                    attempt += 1
                    continue
                else:
                    raise
    
    async def scan(
        self,
        prompt: str,
        threshold: Optional[int] = None,
        context: Optional[Dict[str, Any]] = None,
        *,
        skip_ml: bool = False,
        skip_vector: bool = False,
    ) -> ScanResult:
        """Async version of scan()."""
        if threshold is not None or context is not None:
            raise InvalidRequestError("Single-scan threshold and context are not supported by the API")
        payload: Dict[str, Any] = {"prompt": prompt}
        if skip_ml:
            payload["skipML"] = True
        if skip_vector:
            payload["skipVector"] = True
        
        data = await self._request("POST", "scan", json=payload)
        return ScanResult.from_dict(data)

    async def scan_audio(
        self, pcm: bytes, *, audio_format: Literal["pcm", "wav"] = "pcm"
    ) -> Dict[str, Any]:
        """Scan 16 kHz mono 16-bit PCM or PCM WAV; development only."""
        _validate_audio(pcm, audio_format)
        return await self._request(
            "POST", "scan/audio", content=pcm,
            content_type="audio/wav" if audio_format == "wav" else "application/octet-stream",
        )

    async def get_ammo_balance(self) -> Dict[str, Any]:
        """Get the API key owner's AMMO balance."""
        return await self._request("GET", "ammo/balance")

    async def get_usage(self, limit: int = 50, offset: int = 0) -> Dict[str, Any]:
        """Get paginated scan usage for the API key owner."""
        return await self._request("GET", "ammo/usage", params={"limit": limit, "offset": offset})

    async def get_scan_analytics(self, days: int = 30, limit: int = 100) -> Dict[str, Any]:
        """Get scan analytics for the API key owner."""
        return await self._request("GET", "analytics/scans", params={"days": days, "limit": limit})
    
    async def scan_batch(
        self,
        prompts: List[Union[str, Dict[str, str]]],
        threshold: Optional[int] = None,
        callback_url: Optional[str] = None,
    ) -> BatchJob:
        """Async version of scan_batch()."""
        # Same normalization logic as sync version
        normalized_prompts = []
        for i, prompt in enumerate(prompts):
            if isinstance(prompt, str):
                normalized_prompts.append({"id": str(i), "text": prompt})
            elif isinstance(prompt, dict):
                if "id" not in prompt or "text" not in prompt:
                    raise InvalidRequestError(
                        f"Prompt at index {i} must have 'id' and 'text' fields"
                    )
                normalized_prompts.append(prompt)
            else:
                raise InvalidRequestError(
                    f"Prompt at index {i} must be a string or dict"
                )
        
        payload: Dict[str, Any] = {"prompts": normalized_prompts}
        
        if threshold is not None or callback_url is not None:
            payload["options"] = {}
            if threshold is not None:
                payload["options"]["threshold"] = threshold
            if callback_url is not None:
                payload["options"]["callback_url"] = callback_url
        
        data = await self._request("POST", "scan/batch", json=payload)
        return BatchJob.from_dict(data)

    async def get_batch(self, batch_id: str, *, _deadline: Optional[float] = None) -> BatchJob:
        """Get the current status of a batch job."""
        data = await self._request("GET", f"scan/batch/{batch_id}", deadline=_deadline)
        return BatchJob.from_dict(data)

    async def wait_for_batch(
        self,
        batch_id: str,
        poll_interval: int = 5,
        timeout: int = 300,
    ) -> BatchJob:
        """Wait for a batch; an in-flight request can finish after the deadline."""
        if poll_interval < 0 or timeout < 0:
            raise ValueError("poll_interval and timeout must be non-negative")
        deadline = time.monotonic() + timeout
        while True:
            if time.monotonic() >= deadline:
                raise TimeoutError(
                    f"Batch {batch_id} did not complete within {timeout} seconds"
                )
            try:
                batch = await self.get_batch(batch_id, _deadline=deadline)
            except TimeoutError as error:
                raise TimeoutError(
                    f"Batch {batch_id} did not complete within {timeout} seconds"
                ) from error
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(
                    f"Batch {batch_id} did not complete within {timeout} seconds"
                )
            if batch.status in ["completed", "failed"]:
                return batch
            await asyncio.sleep(min(poll_interval, remaining))
    
    async def get_batch_results(
        self,
        batch_id: str,
        limit: int = 100,
        offset: int = 0,
    ) -> BatchResult:
        """Async version of get_batch_results()."""
        params = {"limit": limit, "offset": offset}
        data = await self._request(
            "GET",
            f"scan/batch/{batch_id}/results",
            params=params,
        )
        return BatchResult.from_dict(data)
    
    async def get_analytics(self) -> AnalyticsSummary:
        """Async version of get_analytics()."""
        data = await self._request("GET", "analytics/summary")
        return AnalyticsSummary.from_dict(data)
    
    async def health(self) -> Dict[str, Any]:
        """Async version of health()."""
        return await self._request("GET", "health")

