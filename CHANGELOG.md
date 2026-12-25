

# Changelog

Historical entries below include claims that are not verified for the current
service. Do not use them as current pricing, performance, privacy, availability,
or feature commitments. See the [README](README.md) for current guidance. The
project-source version is not necessarily the version published on PyPI.

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.0] - Unreleased

### Added
- Add synchronous and asynchronous AMMO balance, usage history, and scan analytics methods.
- Add development-only raw PCM audio scanning and scan IDs on API errors.
- Accept supported PCM WAV input for development audio scans.
- Support explicit `skip_ml` and `skip_vector` single-scan options.

### Fixed
- Honor API block decisions in the LLM protection example.
- Preserve available analytics and represent unavailable summary values as None.
- Respect the polling deadline between requests and expose Retry-After delays.

Activity history methods require updated server routes. Audio availability
depends on the target environment. Email OAuth and admin routes remain session-based.

## [1.0.2] - 2026-03-30

### Fixed
- 🐛 **Critical: API key validation bug** — the SDK rejected all valid API keys because it checked for a `cs_` prefix, while the platform actually issues keys with a `cs6x_live_` prefix. Every real API key failed with `"Invalid API key format"`. The client now correctly validates against the `cs6x_` prefix.
- Map current single-scan responses and retain detection-layer and vector status.
- Report non-JSON and non-object HTTP error responses as SDK errors.
- Provide async batch status and polling helpers.
- Update installation guidance and examples to match the current API.

## [1.0.1] - 2026-03-04

### Changed
- ✅ **Updated pricing model**: 1,000 free scans/month, $0.01 per 1,000 scans after free tier
- ✅ **Clarified response time**: Updated to accurate 100-800ms range (was incorrectly listed as <50ms)
- ✅ **Added transparent pricing table** to README
- ✅ **Clarified registration requirements**: Credit card required for account setup (free tier available)
- ✅ **Fixed documentation links** to point to https://cyberseal6x.com/tools/sdk-docs

### Removed
- ❌ Removed misleading "100% FREE (no rate limits)" claim
- ❌ Removed "No signup required. No credit card needed. Free forever." statement

## [1.0.0] - 2025-03-04

### 🎉 Initial Release

First public release of the CyberSeal6x Python SDK!

#### Added
- ✅ **Real-time prompt scanning** with <800ms response time
- ✅ **Batch processing** support for up to 10,000 prompts
- ✅ **72 attack pattern detection** (prompt injection, jailbreaks, PII, etc.)
- ✅ **Async support** with `asyncio`/`await`
- ✅ **Full type hints** with mypy support
- ✅ **Context manager support** for automatic resource cleanup
- ✅ **Comprehensive error handling** with custom exceptions
- ✅ **Webhook integration** for batch completion callbacks
- ✅ **Analytics API** for usage statistics
- ✅ **Health check endpoint**
- ✅ **Batch job polling** with automatic retry logic
- ✅ **Custom threshold support** (0-100 risk score)
- ✅ **Metadata support** for contextual scanning
- ✅ **Zero data logging** - privacy-first design

#### Documentation
- Comprehensive README with 7+ examples
- API reference documentation
- Framework integration guides (FastAPI, Django, Flask, LangChain)
- Security best practices guide
- Contributing guidelines
- Changelog

#### Framework Support
- Python 3.8+
- Synchronous and asynchronous clients
- Type-safe with full mypy compatibility
- Cross-platform (Windows, macOS, Linux)

#### Dependencies
- `requests>=2.28.0` - HTTP client
- `aiohttp>=3.9.0` - Async HTTP client (optional)

---

## [Unreleased]

### Planned Features
- [ ] Streaming support for real-time scanning
- [ ] Bulk export for batch results
- [ ] Custom pattern rules API
- [ ] Redis caching support
- [ ] Prometheus metrics exporter
- [ ] CLI tool for testing
- [ ] Jupyter notebook examples

---

## Version Numbering

We follow [Semantic Versioning](https://semver.org/):
- **MAJOR** version for incompatible API changes
- **MINOR** version for new functionality (backward compatible)
- **PATCH** version for backward compatible bug fixes

---

[1.0.2]: https://github.com/cyberseal6x/python-sdk/releases/tag/v1.0.2
[1.0.1]: https://github.com/cyberseal6x/python-sdk/releases/tag/v1.0.1
[1.0.0]: https://github.com/cyberseal6x/python-sdk/releases/tag/v1.0.0


