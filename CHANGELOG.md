

# Changelog

Historical entries are retained for release context. They describe past releases
and must not be interpreted as current service guarantees, pricing, performance,
privacy, availability, or feature commitments. See the [README](README.md) for
current guidance. The project-source version is not necessarily the version
published on PyPI.

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.1] - 2026-12-25

### Fixed
- Correct the logo and documentation links on PyPI.
- Update installation, testing, batch, and agent guidance.

## [1.1.0] - 2026-12-25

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
- **API key compatibility:** corrected SDK key validation for keys using the `cs6x_` prefix.
- Map current single-scan responses and retain detection-layer and vector status.
- Report non-JSON and non-object HTTP error responses as SDK errors.
- Provide async batch status and polling helpers.
- Update installation guidance and examples to match the current API.

## [1.0.1] - 2026-03-04

### Changed
- Updated historical pricing and response-time guidance.
- Removed unsupported claims of unlimited, free, or instantaneous service.
- Clarified registration, billing, and account requirements.
- Fixed documentation links to point to https://cyberseal6x.com/tools/sdk-docs.

## [1.0.0] - 2025-03-04

### Initial Release

First public release of the CyberSeal6x Python SDK!

#### Added
- Initial synchronous and asynchronous prompt-scanning client
- Batch job submission, polling, and result helpers
- Typed scan and batch models
- Custom exceptions for authentication, validation, rate limits, and API failures
- Retry utilities for eligible operations
- Usage and analytics interfaces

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


