# Changelog

All notable changes to data-act-iot-kit are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

---

## [Unreleased]

### Planned

- `serve` subcommand: starlette-based reference HTTP endpoint at `/user-data-access`.
- Trade-secret negotiation flow per Art. 4(6) (operator + user co-sign).
- Inter-data-holder switching (Art. 23-31) — separate Q3 2027 deadline.

---

## [0.0.1] - 2026-05-19

### Added

- Initial alpha. Access-decision engine covering Art. 4(1), Art. 4(6), Art. 5(1), Art. 5(11).
- Verbatim-cited clause text travels with every decision.
- Compliance manifest with SHA-256 chain over decisions list.
- CLI `data-act-iot manifest` and `data-act-iot verify`.
- pytest suite covering decision engine, manifest, CLI.
