#!/usr/bin/env python3
"""Build the practical report from the CSVs in templates/.

    python3 build_report.py            # -> report_part2_built.md
    python3 build_report.py --pdf      # -> report_part2_built.md + report_part2.pdf

The prose lives in report_part2.md. Table markers such as

    <!-- TABLE:findings -->

are replaced with Markdown tables rendered from templates/<name>.csv, and
<!-- TABLE:evidence_index --> is generated from the evidence/ directory.

The builder refuses to be silently optimistic: it distinguishes a *blocking* placeholder
(`TBD`, "fill after") from a recorded, deliberate status of `CANDIDATE` — a finding that
was planned and honestly not tested. Blocking placeholders stamp the build as a draft;
candidate rows are listed in the build status so the gap stays visible without pretending
the work is unfinished. The builder also checks the project risk heuristic (R = L x I and
the band boundaries) on every row that carries scores.
"""
import csv
import os
import re
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(ROOT, "templates")
EVID = os.path.join(ROOT, "evidence")
SRC = os.path.join(ROOT, "report_part2.md")
OUT_MD = os.path.join(ROOT, "report_part2_built.md")
OUT_PDF = os.path.join(ROOT, "report_part2.pdf")

HEADERS = {
    "port": "Port", "protocol": "Proto", "service": "Service",
    "version_banner": "Version / banner", "state": "State",
    "evidence_file": "Evidence file", "scanned_at_utc": "Scanned (UTC)",
    "component": "Component", "role": "Role", "detail": "Detail",
    "version_or_value": "Version / value",
    "id": "ID", "status": "Status", "host": "Host", "title": "Finding",
    "weakness": "Weakness", "cve_cwe": "CVE / CWE",
    "poc_summary": "Proof of concept", "confidence": "Confidence",
    "cvss_vector": "CVSS vector", "likelihood": "L",
    "impact_confidentiality": "I(C)", "impact_integrity": "I(I)",
    "impact_availability": "I(A)", "risk_score": "R", "risk_band": "Band",
    "mitigation": "Mitigation", "owner": "Owner",
    "retest_status": "Retest", "notes": "Notes",
    "finding_id": "ID", "finding": "Finding", "nmap_nse": "Nmap NSE",
    "nmap_version_detection": "Nmap -sV", "nikto": "Nikto", "wapiti": "Wapiti",
    "openvas": "OpenVAS", "manual_review": "Manual",
    "agreement": "Agreement", "unique_contribution": "Unique contribution",
    "comment": "Comment", "asset": "Asset", "response_guide": "Response",
    "residual_likelihood": "Residual L", "residual_impact": "Residual I",
    "residual_band": "Residual band", "rationale": "Rationale",
}

PLACEHOLDER = re.compile(r"\b(TBD|fill after)\b", re.I)
CANDIDATE = re.compile(r"\bCANDIDATE\b")


def band(score):
    if score is None:
        return ""
    if 1 <= score <= 4:
        return "Low"
    if 5 <= score <= 9:
        return "Moderate"
    if 10 <= score <= 16:
        return "High"
    if 17 <= score <= 25:
        return "Critical"
    return "out of range"


def as_int(v):
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        return None


def to_int_row(row):
    L = as_int(row.get("likelihood"))
    impacts = [as_int(row.get(k)) for k in
               ("impact_confidentiality", "impact_integrity", "impact_availability")]
    if L is None or any(i is None for i in impacts):
        return None
    return L, max(impacts)


def load(name):
    path = os.path.join(TPL, name + ".csv")
    if not os.path.exists(path):
        return None, []
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return path, [r for r in rows if any((v or "").strip() for v in r.values())]


def md_table(rows, columns=None):
    if not rows:
        return "_No rows recorded yet._"
    columns = columns or list(rows[0].keys())
    head = "| " + " | ".join(HEADERS.get(c, c.replace("_", " ").title()) for c in columns) + " |"
    rule = "|" + "|".join("---" for _ in columns) + "|"
    body = []
    for r in rows:
        cells = []
        for c in columns:
            v = (r.get(c) or "").strip().replace("|", "\\|").replace("\n", " ")
            cells.append(v if v else "—")
        body.append("| " + " | ".join(cells) + " |")
    return "\n".join([head, rule] + body)


def check_risk(rows, warnings, label):
    for r in rows:
        key = r.get("finding_id") or r.get("id") or "?"
        if (r.get("status") or "").strip().upper().startswith("CANDIDATE"):
            continue  # planned but never tested: no score exists to check
        calc = to_int_row(r)
        declared = as_int(r.get("risk_score"))
        declared_band = (r.get("risk_band") or "").strip()
        if calc is None:
            warnings.append(f"{label} {key}: likelihood/impact not filled, score cannot be derived")
            continue
        score = calc[0] * calc[1]
        if declared is not None and declared != score:
            warnings.append(f"{label} {key}: declared R={declared} but L x max(I) = {score}")
        expected = band(score)
        if declared_band and declared_band.lower() != expected.lower():
            warnings.append(f"{label} {key}: declared band '{declared_band}' but score {score} is '{expected}'")


def evidence_index():
    if not os.path.isdir(EVID):
        return "_No evidence directory._"
    files = sorted(f for f in os.listdir(EVID) if not f.startswith("."))
    if not files:
        return "_The evidence directory is empty: no phase has been run yet._"
    rows = []
    for name in files:
        p = os.path.join(EVID, name)
        size = os.path.getsize(p)
        mtime = datetime.fromtimestamp(os.path.getmtime(p), timezone.utc)
        rows.append({"file": name, "size": f"{size/1024:.1f} kB",
                     "recorded": mtime.strftime("%Y-%m-%d %H:%M UTC")})
    table_cols = ["file", "size", "recorded"]
    head = "| Artefact | Size | Recorded |\n|---|---|---|"
    body = "\n".join(f"| `{r['file']}` | {r['size']} | {r['recorded']} |" for r in rows)
    return head + "\n" + body + f"\n\n_{len(rows)} artefacts._"


def build():
    if not os.path.exists(SRC):
        sys.exit(f"missing {SRC}")
    text = open(SRC, encoding="utf-8").read()
    warnings = []
    tables = {}

    for name in ("environment", "services", "tool_comparison", "findings", "risk_register"):
        path, rows = load(name)
        if path is None:
            warnings.append(f"templates/{name}.csv missing")
            tables[name] = "_No data file for this table._"
            continue
        tables[name] = md_table(rows)
        if name in ("findings", "risk_register"):
            check_risk(rows, warnings, name)
        if not rows:
            warnings.append(f"templates/{name}.csv has no data rows")

    tables["evidence_index"] = evidence_index()

    for name, md in tables.items():
        marker = f"<!-- TABLE:{name} -->"
        if marker in text:
            text = text.replace(marker, md)
        else:
            warnings.append(f"marker {marker} not used in report_part2.md")

    unresolved, candidates = [], []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        if PLACEHOLDER.search(line):
            unresolved.append(line)
        elif CANDIDATE.search(line):
            candidates.append(line)

    if unresolved:
        stamp = ("> **DRAFT — UNVERIFIED DATA.** This build still contains "
                 f"{len(unresolved)} table row(s) marked TBD. Replace them "
                 "with observed values before submission.\n\n")
        text = stamp + text

    open(OUT_MD, "w", encoding="utf-8").write(text)

    os.makedirs(EVID, exist_ok=True)
    status = os.path.join(EVID, "report_build_status.txt")
    with open(status, "w", encoding="utf-8") as fh:
        fh.write(f"build: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}\n")
        fh.write(f"placeholder table rows (TBD): {len(unresolved)}\n")
        fh.write(f"candidate rows (planned, not tested): {len(candidates)}\n")
        for line in candidates:
            fh.write(f"  · {line.strip()[:120]}\n")
        fh.write(f"warnings ({len(warnings)}):\n")
        for w in warnings:
            fh.write(f"  - {w}\n")

    print(f"wrote {OUT_MD}")
    print(f"placeholder rows remaining: {len(unresolved)}")
    print(f"candidate rows (planned, not tested): {len(candidates)}")
    for w in warnings:
        print(f"  ! {w}")

    if "--pdf" in sys.argv:
        import md2pdf
        md2pdf.convert(OUT_MD, OUT_PDF)

    return 1 if unresolved else 0


if __name__ == "__main__":
    sys.exit(build())

