"""Compliance manifest builder for a batch of access decisions."""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
from dataclasses import dataclass, field
from typing import Any

from data_act_iot_kit.decisions import AccessDecision

_MANIFEST_FORMAT_VERSION = "1.0"
_REGULATION = (
    "Regulation (EU) 2023/2854 of the European Parliament and of the Council "
    "of 13 December 2023 on harmonised rules on fair access to and use of data "
    "(Data Act)."
)


@dataclass
class ComplianceManifest:
    """The artifact attached to your tech file as Data Act conformity evidence."""

    format_version: str
    regulation: str
    generated_at_utc: str
    tool_name: str
    tool_version: str
    decision_count: int
    decisions_by_kind: dict[str, int]
    decisions: list[dict[str, Any]] = field(default_factory=list)
    audit_sha256: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "format_version": self.format_version,
            "regulation": self.regulation,
            "generated_at_utc": self.generated_at_utc,
            "tool_name": self.tool_name,
            "tool_version": self.tool_version,
            "decision_count": self.decision_count,
            "decisions_by_kind": self.decisions_by_kind,
            "decisions": self.decisions,
            "audit_sha256": self.audit_sha256,
        }


def _canonical_json(data: list[dict[str, Any]]) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")


def build_manifest(
    decisions: list[AccessDecision],
    tool_version: str = "0.0.1",
) -> ComplianceManifest:
    """Bundle a batch of decisions into a Data Act compliance manifest.

    SHA-256 over the canonical JSON of all decision dicts gives a tamper-
    evident chain: any later edit to the decisions list breaks the hash.
    """
    decisions_data = [d.as_dict() for d in decisions]
    digest = hashlib.sha256(_canonical_json(decisions_data)).hexdigest()
    counts: dict[str, int] = {}
    for d in decisions:
        counts[d.kind.value] = counts.get(d.kind.value, 0) + 1
    return ComplianceManifest(
        format_version=_MANIFEST_FORMAT_VERSION,
        regulation=_REGULATION,
        generated_at_utc=_dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
        tool_name="data-act-iot-kit",
        tool_version=tool_version,
        decision_count=len(decisions),
        decisions_by_kind=counts,
        decisions=decisions_data,
        audit_sha256=digest,
    )
