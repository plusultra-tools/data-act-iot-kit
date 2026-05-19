"""data-act-iot command-line interface (v0.0.1: manifest + verify only).

`serve` subcommand reserved for v0.1.0 (Starlette/FastAPI optional dep).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from data_act_iot_kit import __version__
from data_act_iot_kit.decisions import AccessDecision, DecisionKind
from data_act_iot_kit.manifest import build_manifest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="data-act-iot",
        description=(
            "EU Data Act Art. 4-5 reference implementation: emit a verbatim-"
            "cited compliance manifest from a batch of access decisions."
        ),
    )
    parser.add_argument("--version", action="version", version=f"data-act-iot-kit {__version__}")

    sub = parser.add_subparsers(dest="command", required=True)

    m = sub.add_parser("manifest", help="Build manifest from a JSONL of decisions.")
    m.add_argument("decisions_path", help="Path to JSONL: one AccessDecision per line.")
    m.add_argument("--output", default="COMPLIANCE_MANIFEST.json", help="Where to write the manifest.")

    v = sub.add_parser("verify", help="Verify a manifest SHA chain against its decisions.")
    v.add_argument("--manifest", required=True, help="Path to COMPLIANCE_MANIFEST.json.")

    return parser


def _load_decisions(path: str) -> list[AccessDecision]:
    out: list[AccessDecision] = []
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        d = json.loads(line)
        out.append(
            AccessDecision(
                kind=DecisionKind(d["kind"]),
                clause_id=str(d["clause_id"]),
                clause_text=str(d["clause_text"]),
                granted_scope=list(d.get("granted_scope", [])),
                rejected_scope=list(d.get("rejected_scope", [])),
                rationale=str(d.get("rationale", "")),
            )
        )
    return out


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "manifest":
        decisions = _load_decisions(args.decisions_path)
        manifest = build_manifest(decisions)
        Path(args.output).write_text(
            json.dumps(manifest.as_dict(), indent=2),
            encoding="utf-8",
        )
        print(f"Wrote {args.output} ({manifest.decision_count} decisions, sha256={manifest.audit_sha256[:12]}...)")
        return 0

    if args.command == "verify":
        manifest_path = Path(args.manifest)
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        decisions_data = data.get("decisions", [])
        decisions = [
            AccessDecision(
                kind=DecisionKind(d["kind"]),
                clause_id=str(d["clause_id"]),
                clause_text=str(d["clause_text"]),
                granted_scope=list(d.get("granted_scope", [])),
                rejected_scope=list(d.get("rejected_scope", [])),
                rationale=str(d.get("rationale", "")),
            )
            for d in decisions_data
        ]
        rebuilt = build_manifest(decisions, tool_version=str(data.get("tool_version", __version__)))
        if rebuilt.audit_sha256 == data.get("audit_sha256"):
            print(f"PASS: manifest SHA matches ({rebuilt.audit_sha256[:12]}...)")
            return 0
        print(
            f"FAIL: manifest SHA mismatch. recorded={data.get('audit_sha256')[:12]}... "
            f"recomputed={rebuilt.audit_sha256[:12]}...",
            file=sys.stderr,
        )
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
