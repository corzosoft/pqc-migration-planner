"""Create an offline migration backlog and executive briefing from CSV evidence."""

import argparse
import csv
import html
import io
import os
import re
import sys
import tempfile
from collections import Counter
from datetime import date
from pathlib import Path

UNKNOWN = "unknown"
INVENTORY = ("schema_version", "asset_id", "service", "owner", "vendor", "key_exchange",
             "key_exchange_evidence", "observed_on")
CONTEXT = ("asset_id", "criticality", "confidentiality_years", "vendor_status", "change_window")
REPORT = ("priority", "asset_id", "service", "owner", "vendor", "criticality",
          "confidentiality_years", "vendor_status", "change_window", "key_exchange",
          "key_exchange_evidence", "observed_on", "rationale", "next_action", "follow_up")


def known(value):
    return value.casefold() != UNKNOWN


def check_date(value):
    if known(value):
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError("dates must use YYYY-MM-DD")
        date.fromisoformat(value)


def read_rows(path, required):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        headers = reader.fieldnames or []
        missing = set(required) - set(headers)
        if missing or len(headers) != len(set(headers)):
            raise ValueError(f"{path.name}: use unique headers including " + ", ".join(required))
        rows = {}
        for raw in reader:
            if None in raw or None in raw.values():
                raise ValueError(f"{path.name}, line {reader.line_num}: wrong number of columns")
            row = {key: raw[key].strip() or UNKNOWN for key in required}
            asset = row["asset_id"]
            if not known(asset) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", asset) or asset in rows:
                raise ValueError(f"{path.name}, line {reader.line_num}: invalid or duplicate asset_id")
            rows[asset] = row
    return rows


def assess(asset, context, threshold):
    row = {**dict.fromkeys(CONTEXT, UNKNOWN), **asset, **context}
    if row["schema_version"] != "1" or not known(row["service"]):
        raise ValueError("expected inventory schema_version 1 and a service name")
    observation = [known(row[k]) for k in ("key_exchange", "key_exchange_evidence", "observed_on")]
    if any(observation) and not all(observation):
        raise ValueError("an observed key exchange requires both an evidence reference and a date")
    check_date(row["observed_on"])
    check_date(row["change_window"])
    criticality = row["criticality"].lower()
    vendor = row["vendor_status"].lower()
    if criticality not in {"high", "medium", "low", UNKNOWN}:
        raise ValueError("criticality must be high, medium, low or unknown")
    if vendor not in {"ready", "planned", "unresponsive", "internal", UNKNOWN}:
        raise ValueError("invalid vendor_status")
    years = row["confidentiality_years"]
    if known(years) and not re.fullmatch(r"[0-9]+", years):
        raise ValueError("confidentiality_years must be a nonnegative integer or unknown")
    long_lived = known(years) and int(years) >= threshold
    reasons = []
    if criticality == "high":
        reasons.append("High business criticality")
    if long_lived:
        reasons.append(f"{years}-year confidentiality horizon meets the {threshold}-year threshold")
    if reasons:
        priority = "P1"
    elif criticality in {"medium", UNKNOWN} or not known(years) or vendor == "unresponsive":
        priority = "P2"
        if criticality in {"medium", UNKNOWN}:
            reasons.append(f"Business criticality: {criticality}")
        if not known(years):
            reasons.append("Confidentiality period is unknown")
        if vendor == "unresponsive":
            reasons.append("Vendor response is outstanding")
    else:
        priority = "P3"
        reasons.append("Low criticality and a confidentiality horizon below the threshold")

    actions = []
    if not known(row["owner"]):
        actions.append("Assign a business or technical owner")
    if not known(criticality) or not known(years):
        actions.append("Confirm business impact and the required confidentiality period")
    if not observation[0]:
        actions.append("Confirm the negotiated key exchange with the operator and record dated evidence")
    if vendor == "unresponsive":
        actions.append("Escalate the unanswered vendor request through procurement and agree a fallback")
    elif vendor == UNKNOWN:
        actions.append("Identify the provider and confirm its supported migration path")
    elif vendor == "planned":
        actions.append("Request a dated support milestone and access to a test environment")
    if not known(row["change_window"]):
        actions.append("Agree a test window with the service owner")
    actions.append("Validate target compatibility, performance and rollback in a bounded pilot")
    row.update(priority=priority, criticality=criticality, vendor_status=vendor,
               rationale="; ".join(reasons), next_action=actions[0], follow_up="; ".join(actions[1:]))
    return row


def markdown(text):
    text = html.escape(" ".join(text.split()), quote=False)
    return re.sub(r"([\\|*_`\[\]])", r"\\\1", text)


def reports(inventory_path, context_path, threshold):
    if threshold < 1:
        raise ValueError("long-lived-years must be at least 1")
    inventory = read_rows(inventory_path, INVENTORY)
    if not inventory:
        raise ValueError("inventory must contain at least one asset")
    contexts = read_rows(context_path, CONTEXT)
    extra = contexts.keys() - inventory.keys()
    if extra:
        raise ValueError("context refers to unknown asset IDs: " + ", ".join(sorted(extra)))
    rows = []
    for identifier, asset in inventory.items():
        try:
            rows.append(assess(asset, contexts.get(identifier, {}), threshold))
        except ValueError as exc:
            raise ValueError(f"{identifier}: {exc}") from exc
    rows.sort(key=lambda r: (r["priority"], r["asset_id"]))
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=REPORT, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    counts = Counter(r["priority"] for r in rows)
    briefing = [
        "# Post-quantum migration briefing", "",
        f"Scope: {len(rows)} assets. P1: {counts['P1']}. P2: {counts['P2']}. P3: {counts['P3']}.", "",
        f"The planning threshold for long-lived data is {threshold} years. Priorities order work; "
        "validation of deployed cryptography requires separate evidence.", "",
        "## Decisions and owners", "",
        "| Priority | Service | Owner | Why now | Next action | Planned window |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        fields = ("priority", "service", "owner", "rationale", "next_action", "change_window")
        briefing.append("| " + " | ".join(markdown(row[k]) for k in fields) + " |")
    briefing.extend(["", "The accompanying backlog.csv includes asset IDs, evidence references, "
                     "vendor status and all follow-up actions.", ""])
    return {"backlog.csv": output.getvalue(), "briefing.md": "\n".join(briefing)}


def save_snapshot(destination, documents):
    """Publish complete snapshots; repeating the same run is idempotent."""
    content = {name: text.encode("utf-8") for name, text in documents.items()}
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as scratch:
        staging = Path(scratch) / "plan"
        staging.mkdir()
        for name, data in content.items():
            (staging / name).write_bytes(data)
        try:
            if destination.exists():
                raise FileExistsError(destination)
            os.rename(staging, destination)
        except OSError:
            if destination.is_dir() and all((destination / n).is_file() and
                                           (destination / n).read_bytes() == data
                                           for n, data in content.items()):
                return
            if destination.exists():
                raise ValueError("output already exists with different content; choose a new snapshot directory")
            raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", required=True, type=Path)
    parser.add_argument("--context", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--long-lived-years", type=int, default=10,
                        help="organization-specific planning threshold (default: 10)")
    args = parser.parse_args(argv)
    try:
        result = reports(args.inventory, args.context, args.long_lived_years)
        save_snapshot(args.out_dir, result)
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(2, f"pqc-plan: {exc}\n")
    print(f"Wrote backlog.csv and briefing.md to {args.out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
