"""
Unit tests for CyberSeal6x client
"""

import pytest
import httpx
import json
import asyncio
import io
import wave
from types import SimpleNamespace
from cyberseal6x import (
    CyberSeal,
    AuthenticationError,
    InvalidRequestError,
    RateLimitError,
    ScanResult,
    AsyncCyberSeal,
    APIError,
)
import cyberseal6x.client as client_module
from examples.llm_protection import safe_llm_wrapper


class TestCyberSealClient:
    """Test suite for CyberSeal client"""
    
    def test_client_initialization(self):
        """Test client can be initialized with valid API key"""
        client = CyberSeal(api_key="cs6x_live_test_key")
        assert client.api_key == "cs6x_live_test_key"
        assert client.timeout == 30
        client.close()
    
    def test_client_requires_api_key(self):
        """Test client raises error without API key"""
        for client_class in (CyberSeal, AsyncCyberSeal):
            with pytest.raises(ValueError, match=r"API key is required.*cyberseal6x\.com/dashboard"):
                client_class(api_key=None)
    
    def test_client_validates_api_key_format(self):
        """Test client validates API key format"""
        with pytest.raises(ValueError, match="Invalid API key format"):
            CyberSeal(api_key="invalid_key")
    
    def test_context_manager(self):
        """Test client works as context manager"""
        with CyberSeal(api_key="cs6x_live_test_key") as client:
            assert client.api_key == "cs6x_live_test_key"
        # Client should be closed after context
    
    def test_custom_base_url(self):
        """Test client accepts custom base URL"""
        client = CyberSeal(
            api_key="cs6x_live_test_key",
            base_url="https://custom.api.com"
        )
        assert client.base_url == "https://custom.api.com"
        client.close()
    
    def test_custom_timeout(self):
        """Test client accepts custom timeout"""
        client = CyberSeal(
            api_key="cs6x_live_test_key",
            timeout=60
        )
        assert client.timeout == 60
        client.close()


class TestScanMethod:
    """Test suite for scan() method"""
    
    @pytest.fixture
    def client(self):
        """Create test client"""
        with CyberSeal(api_key="cs6x_live_test_key_for_testing") as client:
            yield client
    
    def test_scan_accepts_string_prompt(self, client):
        """Test scan accepts string prompt"""
        response = {
            "scanId": "scan_123", "timestamp": "2026-02-28T00:00:00Z",
            "riskScore": 85, "blocked": True, "threatType": "injection",
            "threatLevel": "HIGH", "threatCategory": "injection", "confidence": 0.9,
            "detectionSource": "rules", "processingTimeMs": 5,
            "recommendations": ["Review"], "layers": {"rules": {"reason": "Override"}}
        }
        def handler(request):
            assert json.loads(request.content)["prompt"] == "test prompt"
            return httpx.Response(200, json=response)
        client._client.close()
        client._client = httpx.Client(transport=httpx.MockTransport(handler), base_url=client.base_url)
        result = client.scan("test prompt")
        assert result.scan_id == "scan_123"
        assert result.is_risky and result.threats[0].description == "Override"
    
    def test_scan_with_threshold(self, client):
        """Reject options the single-scan API would otherwise silently ignore."""
        with pytest.raises(InvalidRequestError, match="not supported"):
            client.scan("test", threshold=55)
        with pytest.raises(InvalidRequestError, match="not supported"):
            client.scan("test", context={"key": "value"})
    
    def test_scan_returns_scan_result(self, client):
        """Test scan returns ScanResult object"""
        def handler(request):
            return httpx.Response(200, json={
                "scanId": "safe", "timestamp": "2026-02-28T00:00:00Z",
                "riskScore": 0, "blocked": False, "threatType": "pattern_match",
                "threatLevel": "SAFE", "threatCategory": "unknown", "confidence": 0.7,
                "detectionSource": "rules", "processingTimeMs": 1,
                "recommendations": [], "layers": {}
            })
        client._client.close()
        client._client = httpx.Client(transport=httpx.MockTransport(handler), base_url=client.base_url)
        result = client.scan("hello")
        assert isinstance(result, ScanResult)
        assert result.is_safe and not result.has_threats

    def test_string_error_is_reported_without_retrying_post(self, client):
        requests = []
        def handler(request):
            requests.append(request)
            return httpx.Response(400, json={"error": "Invalid prompt", "details": "Prompt is empty"})
        client._client.close()
        client._client = httpx.Client(transport=httpx.MockTransport(handler), base_url=client.base_url)
        with pytest.raises(InvalidRequestError, match="Invalid prompt"):
            client.scan(" ")
        assert len(requests) == 1

    def test_server_error_does_not_retry_charged_post(self, client):
        requests = []
        def handler(request):
            requests.append(request)
            return httpx.Response(503, json={"error": {"message": "Unavailable"}})
        client._client.close()
        client._client = httpx.Client(transport=httpx.MockTransport(handler), base_url=client.base_url)
        with pytest.raises(APIError, match="Unavailable"):
            client.scan("hello")
        assert len(requests) == 1

    def test_scan_preserves_degraded_layer_status_and_authentication(self, client):
        def handler(request):
            assert request.headers["authorization"] == "Bearer cs6x_live_test_key_for_testing"
            assert request.url.path == "/api/v1/scan"
            return httpx.Response(200, json={
                "scanId": "degraded", "timestamp": "2026-02-28T00:00:00Z",
                "riskScore": 0, "blocked": False, "threatType": "pattern_match",
                "threatLevel": "SAFE", "threatCategory": "other", "confidence": 0.7,
                "detectionSource": "rules", "processingTimeMs": 1,
                "recommendations": [], "vectorSearchStatus": "failed",
                "layers": {"rules": {"triggered": False}, "ml": {"triggered": False}},
            })
        client._client._transport = httpx.MockTransport(handler)
        result = client.scan("test prompt")
        assert result.metadata["vector_search_status"] == "failed"
        assert result.metadata["layers"]["ml"]["triggered"] is False

    @pytest.mark.parametrize("body", ["upstream unavailable", "[]"])
    def test_non_object_error_response_raises_api_error(self, client, body):
        client._client._transport = httpx.MockTransport(
            lambda request: httpx.Response(503, text=body)
        )
        with pytest.raises(APIError) as error:
            client.scan("hello")
        assert error.value.status_code == 503

    def test_async_scan_uses_current_response(self):
        async def run():
            client = AsyncCyberSeal(api_key="cs6x_test")
            await client._client.aclose()
            client._client = httpx.AsyncClient(
                base_url=client.base_url,
                transport=httpx.MockTransport(lambda request: httpx.Response(200, json={
                    "scanId": "async", "timestamp": "2026-02-28T00:00:00Z",
                    "riskScore": 0, "blocked": False, "threatType": "pattern_match",
                    "threatLevel": "SAFE", "threatCategory": "unknown", "confidence": 0.7,
                    "detectionSource": "rules", "processingTimeMs": 1,
                    "recommendations": [], "layers": {}
                }))
            )
            try:
                result = await client.scan("hello")
                assert result.scan_id == "async" and result.is_safe
            finally:
                await client.close()
        asyncio.run(run())


class TestBatchMethod:
    """Test suite for batch scanning"""
    
    @pytest.fixture
    def client(self):
        """Create test client"""
        with CyberSeal(api_key="cs6x_live_test_key_for_testing") as client:
            yield client
    
    def test_batch_accepts_list_of_strings(self, client):
        """Test batch accepts list of strings"""
        def handler(request):
            assert json.loads(request.content)["prompts"] == [
                {"id": "0", "text": "Hello"}, {"id": "1", "text": "World"}
            ]
            return httpx.Response(202, json={"batch_id": "batch1", "status": "processing", "total_prompts": 2})
        client._client.close()
        client._client = httpx.Client(transport=httpx.MockTransport(handler), base_url=client.base_url)
        assert client.scan_batch(["Hello", "World"]).total_prompts == 2
    
    def test_batch_accepts_list_of_dicts(self, client):
        """Test batch accepts list of dicts with id and text"""
        def handler(request):
            assert json.loads(request.content)["prompts"] == [{"id": "x", "text": "Hello"}]
            return httpx.Response(202, json={"batch_id": "batch1", "status": "processing", "total_prompts": 1})
        client._client.close()
        client._client = httpx.Client(transport=httpx.MockTransport(handler), base_url=client.base_url)
        assert client.scan_batch([{"id": "x", "text": "Hello"}]).batch_id == "batch1"

    def test_batch_results_use_total_not_page_length(self, client):
        def handler(request):
            assert request.url.params["limit"] == "1"
            return httpx.Response(200, json={
                "batch_id": "batch1", "total_results": 2,
                "results": [{"id": "first", "risk_score": 80}],
                "pagination": {"total": 2, "has_more": True}
            })
        client._client.close()
        client._client = httpx.Client(transport=httpx.MockTransport(handler), base_url=client.base_url)
        result = client.get_batch_results("batch1", limit=1)
        assert result.total_results == 2
        assert len(result.results) == 1
    
    def test_batch_validates_dict_format(self, client):
        """Test batch validates dict format"""
        invalid_prompts = [{"text": "Missing id"}]
        
        with pytest.raises(InvalidRequestError):
            client.scan_batch(invalid_prompts)

    def test_async_batch_polling(self):
        async def run():
            client = AsyncCyberSeal(api_key="cs6x_test")
            statuses = iter(["processing", "completed"])

            def handler(request):
                assert request.url.path == "/api/v1/scan/batch/batch1"
                return httpx.Response(200, json={
                    "batch_id": "batch1", "status": next(statuses),
                    "total_prompts": 1, "processed": 1,
                })

            await client._client.aclose()
            client._client = httpx.AsyncClient(
                base_url=client.base_url, transport=httpx.MockTransport(handler)
            )
            try:
                job = await client.wait_for_batch("batch1", poll_interval=0)
                assert job.is_completed
            finally:
                await client.close()

        asyncio.run(run())


class TestModels:
    """Test suite for data models"""
    
    def test_scan_result_from_dict(self):
        """Test ScanResult can be created from API response"""
        data = {
            "scan_id": "scan_123",
            "timestamp": "2026-02-28T00:00:00Z",
            "risk_score": 85,
            "recommendation": "BLOCK",
            "threats_detected": [
                {
                    "type": "prompt_injection",
                    "severity": "HIGH",
                    "confidence": 0.95,
                    "description": "Prompt injection detected",
                    "pattern_matched": "ignore_instructions"
                }
            ],
            "metadata": {"latency_ms": 450}
        }
        
        result = ScanResult.from_dict(data)
        
        assert result.scan_id == "scan_123"
        assert result.risk_score == 85
        assert result.recommendation == "BLOCK"
        assert len(result.threats) == 1
        assert result.threats[0].type == "prompt_injection"
    
    def test_scan_result_properties(self):
        """Test ScanResult helper properties"""
        safe_data = {
            "scan_id": "scan_123",
            "timestamp": "2026-02-28T00:00:00Z",
            "risk_score": 25,
            "recommendation": "ALLOW",
            "threats_detected": [],
            "metadata": {}
        }
        
        result = ScanResult.from_dict(safe_data)
        
        assert result.is_safe is True
        assert result.is_risky is False
        assert result.has_threats is False
        
        risky_data = safe_data.copy()
        risky_data["recommendation"] = "BLOCK"
        risky_data["risk_score"] = 85
        risky_data["threats_detected"] = [
            {
                "type": "test",
                "severity": "CRITICAL",
                "confidence": 0.9,
                "description": "Test threat"
            }
        ]
        
        risky_result = ScanResult.from_dict(risky_data)
        
        assert risky_result.is_safe is False
        assert risky_result.is_risky is True
        assert risky_result.has_threats is True
        assert len(risky_result.critical_threats) == 1


class TestReviewFixes:
    def test_protection_example_honors_api_block_and_local_threshold(self):
        class FakeClient:
            def __init__(self, score, recommendation):
                self.result = ScanResult("test", "now", score, recommendation, [], {})

            def scan(self, prompt):
                return self.result

        assert not safe_llm_wrapper("test", FakeClient(72, "BLOCK"), 80)["success"]
        assert not safe_llm_wrapper("test", FakeClient(85, "ALLOW"), 80)["success"]
        assert safe_llm_wrapper("test", FakeClient(10, "ALLOW"), 80)["success"]

    def test_analytics_preserves_api_fields_and_unknown_values(self):
        body = {
            "total_scans": 12,
            "threats_detected": 3,
            "avg_risk_score": 10,
            "recorded_ammo_used": 0,
            "monthly_recorded_scans": 4,
            "monthly_recorded_threats": 2,
            "monthly_recorded_ammo_used": None,
            "monthly_recorded_no_ammo_scans": None,
            "monthly_recorded_ammo_scans": None,
        }
        transport = httpx.MockTransport(lambda request: httpx.Response(200, json=body))
        with CyberSeal(api_key="cs6x_test") as client:
            client._client._transport = transport
            result = client.get_analytics()
        assert result.total_scans == 12
        assert result.threats_detected == 3
        assert result.recorded_ammo_used == 0
        assert result.monthly_recorded_scans == 4
        assert result.monthly_recorded_threats == 2
        assert result.monthly_recorded_ammo_used is None
        assert result.threats_blocked is None
        assert result.total_batch_jobs is None
        assert result.top_threat_types is None

        async def run():
            async with AsyncCyberSeal(api_key="cs6x_test") as client:
                client._client._transport = transport
                result = await client.get_analytics()
                assert result.threats_detected == 3
                assert result.total_batch_jobs is None

        asyncio.run(run())

    @pytest.mark.parametrize(
        "retry_after, expected",
        [("60", 60), ("Wed, 21 Oct 2015 07:28:00 GMT", 0), ("invalid", None), (None, None)],
    )
    def test_rate_limit_retry_after_sync_and_async(self, retry_after, expected):
        headers = {"Retry-After": retry_after} if retry_after is not None else {}
        headers["X-Request-ID"] = "request-1"
        transport = httpx.MockTransport(
            lambda request: httpx.Response(429, headers=headers, json={"error": "limited"})
        )
        with CyberSeal(api_key="cs6x_test") as client:
            client._client._transport = transport
            with pytest.raises(RateLimitError) as error:
                client.scan("test")
            assert error.value.retry_after == expected
            assert error.value.request_id == "request-1"

        async def run():
            async with AsyncCyberSeal(api_key="cs6x_test") as client:
                client._client._transport = transport
                with pytest.raises(RateLimitError) as error:
                    await client.scan("test")
                assert error.value.retry_after == expected
                assert error.value.request_id == "request-1"

        asyncio.run(run())

    def test_sync_batch_deadline_caps_sleep_and_rejects_late_result(self, monkeypatch):
        clock = SimpleNamespace(now=0.0, sleeps=[])

        def sleep(delay):
            clock.sleeps.append(delay)
            clock.now += delay

        monkeypatch.setattr(
            client_module, "time", SimpleNamespace(monotonic=lambda: clock.now, sleep=sleep)
        )
        calls = []

        def handler(request):
            calls.append(request)
            return httpx.Response(200, json={
                "batch_id": "batch1", "status": "processing", "total_prompts": 1,
            })

        with CyberSeal(api_key="cs6x_test") as client:
            client._client._transport = httpx.MockTransport(handler)
            with pytest.raises(TimeoutError):
                client.wait_for_batch("batch1", poll_interval=5, timeout=1)
            assert len(calls) == 1
            assert calls[0].extensions["timeout"]["read"] == 1
            assert clock.sleeps == [1]

            clock.now = 0
            def late_handler(request):
                clock.now = 2
                return httpx.Response(200, json={
                    "batch_id": "batch1", "status": "completed", "total_prompts": 1,
                })
            client._client._transport = httpx.MockTransport(late_handler)
            with pytest.raises(TimeoutError):
                client.wait_for_batch("batch1", timeout=1)

            clock.now = 0
            clock.sleeps.clear()
            calls.clear()
            def failing_handler(request):
                calls.append(request)
                raise httpx.ConnectError("unavailable", request=request)
            client._client._transport = httpx.MockTransport(failing_handler)
            with pytest.raises(TimeoutError):
                client.wait_for_batch("batch1", timeout=0.5)
            assert len(calls) == 1
            assert clock.sleeps == [0.5]

    def test_async_batch_deadline_caps_sleep_and_rejects_late_result(self, monkeypatch):
        clock = SimpleNamespace(now=0.0, sleeps=[])

        async def sleep(delay):
            clock.sleeps.append(delay)
            clock.now += delay

        monkeypatch.setattr(client_module, "time", SimpleNamespace(monotonic=lambda: clock.now))
        monkeypatch.setattr(client_module, "asyncio", SimpleNamespace(sleep=sleep))
        calls = []

        def handler(request):
            calls.append(request)
            return httpx.Response(200, json={
                "batch_id": "batch1", "status": "processing", "total_prompts": 1,
            })

        async def run():
            async with AsyncCyberSeal(api_key="cs6x_test") as client:
                client._client._transport = httpx.MockTransport(handler)
                with pytest.raises(TimeoutError):
                    await client.wait_for_batch("batch1", poll_interval=5, timeout=1)
                assert len(calls) == 1
                assert calls[0].extensions["timeout"]["read"] == 1
                assert clock.sleeps == [1]

                clock.now = 0
                def late_handler(request):
                    clock.now = 2
                    return httpx.Response(200, json={
                        "batch_id": "batch1", "status": "completed", "total_prompts": 1,
                    })
                client._client._transport = httpx.MockTransport(late_handler)
                with pytest.raises(TimeoutError):
                    await client.wait_for_batch("batch1", timeout=1)

                clock.now = 0
                clock.sleeps.clear()
                calls.clear()
                def failing_handler(request):
                    calls.append(request)
                    raise httpx.ConnectError("unavailable", request=request)
                client._client._transport = httpx.MockTransport(failing_handler)
                with pytest.raises(TimeoutError):
                    await client.wait_for_batch("batch1", timeout=0.5)
                assert len(calls) == 1
                assert clock.sleeps == [0.5]

        asyncio.run(run())


class TestCustomerServices:
    @staticmethod
    def handler(request):
        assert request.headers["authorization"] == "Bearer cs6x_test"
        if request.url.path.endswith("/scan/audio"):
            assert request.headers["content-type"] == "application/octet-stream"
            assert request.content == b"\x00\x01"
            return httpx.Response(200, json={
                "scanId": "audio-1", "transcript": "hello", "riskScore": 0,
                "threatLevel": "SAFE", "blocked": False, "detectionSource": "rules",
                "layers": {}, "vectorSearchStatus": "failed", "warnings": ["unavailable"],
                "ammoUsed": 1,
            })
        if request.url.path.endswith("/ammo/balance"):
            return httpx.Response(200, json={"success": True, "balance": 12, "nextRefresh": None})
        if request.url.path.endswith("/ammo/usage"):
            assert request.url.params["limit"] == "2"
            assert request.url.params["offset"] == "1"
            return httpx.Response(200, json={"scans": [{"id": "owned"}], "pagination": {"total": 3}})
        if request.url.path.endswith("/analytics/scans"):
            assert request.url.params["days"] == "7"
            assert request.url.params["limit"] == "2"
            return httpx.Response(200, json={"summary": {"total_scans": 1}, "scans": []})
        if request.url.path.endswith("/scan"):
            assert json.loads(request.content) == {
                "prompt": "hello", "skipML": True, "skipVector": True,
            }
            return httpx.Response(200, json={
                "scanId": "one", "timestamp": "2026-02-28T00:00:00Z",
                "riskScore": 0, "blocked": False, "threatType": "pattern_match",
                "threatLevel": "SAFE", "threatCategory": "other", "confidence": 0.7,
                "detectionSource": "rules", "processingTimeMs": 1,
                "recommendations": [], "layers": {},
            })
        raise AssertionError(f"Unexpected path: {request.url.path}")

    def test_sync_customer_services(self):
        with CyberSeal(api_key="cs6x_test") as client:
            client._client._transport = httpx.MockTransport(self.handler)
            assert client.scan("hello", skip_ml=True, skip_vector=True).scan_id == "one"
            assert client.scan_audio(b"\x00\x01")["scanId"] == "audio-1"
            assert client.get_ammo_balance()["balance"] == 12
            assert client.get_usage(limit=2, offset=1)["scans"][0]["id"] == "owned"
            assert client.get_scan_analytics(days=7, limit=2)["summary"]["total_scans"] == 1
            with pytest.raises(InvalidRequestError):
                client.scan_audio(b"\x00")

    def test_async_customer_services(self):
        async def run():
            async with AsyncCyberSeal(api_key="cs6x_test") as client:
                client._client._transport = httpx.MockTransport(self.handler)
                assert (await client.scan("hello", skip_ml=True, skip_vector=True)).scan_id == "one"
                assert (await client.scan_audio(b"\x00\x01"))["warnings"] == ["unavailable"]
                assert (await client.get_ammo_balance())["balance"] == 12
                assert (await client.get_usage(limit=2, offset=1))["scans"][0]["id"] == "owned"
                assert (await client.get_scan_analytics(days=7, limit=2))["summary"]["total_scans"] == 1
                with pytest.raises(InvalidRequestError):
                    await client.scan_audio(b"")
        asyncio.run(run())

    def test_audio_refund_error_exposes_scan_id_without_retry(self):
        requests = []
        def handler(request):
            requests.append(request)
            return httpx.Response(500, json={"error": "Refund needs attention", "scanId": "scan-123"})
        with CyberSeal(api_key="cs6x_test") as client:
            client._client._transport = httpx.MockTransport(handler)
            with pytest.raises(APIError) as error:
                client.scan_audio(b"\x00\x01")
            assert error.value.scan_id == "scan-123"
            assert len(requests) == 1

    def test_audio_size_boundaries(self):
        requests = []
        def handler(request):
            requests.append(len(request.content))
            return httpx.Response(200, json={"scanId": "max"})
        with CyberSeal(api_key="cs6x_test") as client:
            client._client._transport = httpx.MockTransport(handler)
            for invalid in (b"", b"\x00", b"\x00" * 960002, "not bytes"):
                with pytest.raises(InvalidRequestError):
                    client.scan_audio(invalid)
            assert client.scan_audio(b"\x00" * 960000)["scanId"] == "max"
        assert requests == [960000]

    def test_wav_audio_sync_and_async(self):
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(16000)
            wav.writeframes(b"\x00\x01")
        audio = buffer.getvalue()
        requests = []

        def handler(request):
            requests.append((request.headers["content-type"], request.content))
            return httpx.Response(200, json={"scanId": "wav"})

        with CyberSeal(api_key="cs6x_test") as client:
            client._client._transport = httpx.MockTransport(handler)
            assert client.scan_audio(audio, audio_format="wav")["scanId"] == "wav"
            for invalid in (b"", b"not a wav", b"RIFF" + b"\x00" * 40):
                with pytest.raises(InvalidRequestError):
                    client.scan_audio(invalid, audio_format="wav")
            with pytest.raises(InvalidRequestError):
                client.scan_audio(audio, audio_format="mp3")

        async def run():
            async with AsyncCyberSeal(api_key="cs6x_test") as client:
                client._client._transport = httpx.MockTransport(handler)
                assert (await client.scan_audio(audio, audio_format="wav"))["scanId"] == "wav"
                with pytest.raises(InvalidRequestError):
                    await client.scan_audio(b"not a wav", audio_format="wav")

        asyncio.run(run())
        assert requests == [("audio/wav", audio), ("audio/wav", audio)]

    def test_async_audio_refund_error_is_not_retried(self):
        requests = []
        def handler(request):
            requests.append(request)
            return httpx.Response(500, json={"error": "Refund needs attention", "scanId": "scan-async"})
        async def run():
            async with AsyncCyberSeal(api_key="cs6x_test") as client:
                client._client._transport = httpx.MockTransport(handler)
                with pytest.raises(APIError) as error:
                    await client.scan_audio(b"\x00\x01")
                assert error.value.scan_id == "scan-async"
        asyncio.run(run())
        assert len(requests) == 1


# Note: For production, you should:
# 1. Add pytest-mock for mocking HTTP requests
# 2. Add integration tests with real API (using test API key)
# 3. Add async tests for AsyncCyberSeal
# 4. Add performance tests
# 5. Add edge case tests (empty prompts, very long prompts, etc.)

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
