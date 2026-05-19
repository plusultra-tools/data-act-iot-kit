"""Tests for data_act_iot_kit.cli."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from data_act_iot_kit.cli import main
from data_act_iot_kit.decisions import AccessRequest, evaluate_request
from data_act_iot_kit.manifest import build_manifest


def _write_decisions_jsonl(path: Path, n: int = 2) -> None:
    decisions = [
        evaluate_request(
            AccessRequest(user_id=f"u-{i}", product_id="dev-1", scope=["s"])
        )
        for i in range(n)
    ]
    path.write_text(
        "\n".join(json.dumps(d.as_dict()) for d in decisions),
        encoding="utf-8",
    )


def test_manifest_subcommand(tmp_path: Path) -> None:
    decisions = tmp_path / "decisions.jsonl"
    _write_decisions_jsonl(decisions, 3)
    out = tmp_path / "manifest.json"
    rc = main(["manifest", str(decisions), "--output", str(out)])
    assert rc == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["decision_count"] == 3
    assert data["audit_sha256"]


def test_verify_passes_for_clean_manifest(tmp_path: Path) -> None:
    decisions = [
        evaluate_request(
            AccessRequest(user_id="u-1", product_id="dev-1", scope=["a"])
        )
    ]
    manifest = build_manifest(decisions)
    out = tmp_path / "manifest.json"
    out.write_text(json.dumps(manifest.as_dict()), encoding="utf-8")
    rc = main(["verify", "--manifest", str(out)])
    assert rc == 0


def test_verify_fails_on_tampered_manifest(tmp_path: Path) -> None:
    decisions = [
        evaluate_request(
            AccessRequest(user_id="u-1", product_id="dev-1", scope=["a"])
        )
    ]
    manifest = build_manifest(decisions)
    data = manifest.as_dict()
    # Tamper: change the recorded SHA to something else
    data["audit_sha256"] = "0" * 64
    out = tmp_path / "manifest.json"
    out.write_text(json.dumps(data), encoding="utf-8")
    rc = main(["verify", "--manifest", str(out)])
    assert rc == 1


def test_no_subcommand_errors() -> None:
    with pytest.raises(SystemExit):
        main([])
