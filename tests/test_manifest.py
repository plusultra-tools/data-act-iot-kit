"""Tests for data_act_iot_kit.manifest."""

from __future__ import annotations

from data_act_iot_kit.decisions import AccessRequest, evaluate_request
from data_act_iot_kit.manifest import build_manifest


def _sample_decisions(n: int = 3) -> list:
    return [
        evaluate_request(
            AccessRequest(
                user_id=f"u-{i}",
                product_id="device-1",
                scope=["m1", "m2"],
                is_third_party=False,
            )
        )
        for i in range(n)
    ]


def test_build_manifest_basic() -> None:
    decisions = _sample_decisions(3)
    m = build_manifest(decisions)
    assert m.decision_count == 3
    assert m.decisions_by_kind["grant"] == 3
    assert len(m.audit_sha256) == 64  # SHA-256 hex


def test_manifest_sha_is_deterministic() -> None:
    decisions = _sample_decisions(3)
    m1 = build_manifest(decisions)
    m2 = build_manifest(decisions)
    assert m1.audit_sha256 == m2.audit_sha256


def test_manifest_sha_changes_when_decision_changes() -> None:
    d1 = _sample_decisions(2)
    d2 = _sample_decisions(3)
    assert build_manifest(d1).audit_sha256 != build_manifest(d2).audit_sha256


def test_manifest_as_dict_json_serializable() -> None:
    import json
    m = build_manifest(_sample_decisions(1))
    json.dumps(m.as_dict())


def test_manifest_carries_regulation_text() -> None:
    m = build_manifest([])
    assert "2023/2854" in m.regulation
    assert "Data Act" in m.regulation


def test_manifest_format_version_present() -> None:
    m = build_manifest([])
    assert m.format_version == "1.0"


def test_empty_decisions_handled() -> None:
    m = build_manifest([])
    assert m.decision_count == 0
    assert m.decisions == []
    assert m.audit_sha256  # SHA of empty list is still deterministic
