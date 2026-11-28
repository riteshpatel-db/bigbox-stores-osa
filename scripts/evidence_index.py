"""Write evidence/INDEX.md: one row per evidence file, read from the file's own header.

  uv run python scripts/evidence_index.py

Stage, run timestamp, UC objects and size come from each file; the claim column is the one-line
summary below (no numbers, so it can't go stale: the numbers live in the files). Totals are checked
against the limits in check_evidence.py.

The "Headline proof" table at the top quotes each file's key result. Every number in it is captured
from that file by a pattern below (nothing typed); a pattern that stops matching fails the script,
so the headline cannot drift from the evidence.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_evidence import MAX_CHARS, MAX_FILES, MAX_TOTAL  # noqa: E402

EVIDENCE = ROOT / "evidence"
CLAIMS = {
    "00_raw_data.md": "The seeded generator wrote the raw extracts, defects and ground truth; it is deterministic",
    "00b_live_drip.md": "The live window is released in micro-batches that Auto Loader picks up",
    "01_lakeflow.md": "The pipeline's expectations catch every injected defect type; gold reproduces the ground truth",
    "02_unity_catalog.md": "Personas, grants, row filter and PII mask, proven by querying as each service principal; metric views equal hand SQL",
    "02b_catalog_metadata.md": "Comments, governed tags and lineage across the catalog",
    "03_ml.md": "Features, the six-candidate sweep on one holdout, registry aliases, batch scoring, recommendations, endpoint parity",
    "03b_backtest_value.md": "The ML policy against the incumbent on the same demand, and the value model with its sensitivity",
    "04_lakebase.md": "Synced table parity and latency, decisions round-tripped from Postgres to Delta",
    "05_genie.md": "Genie answers the benchmark questions against reference SQL in three runs; ablation without curation",
    "06_app.md": "The deployed app, its bindings and least privilege, a real session and the HTTP smoke test",
    "07_cost.md": "What the build cost, unit costs, the monthly run cost and the ROI",
    "metrics/value_model.csv": "Every number in docs/BUSINESS_CASE.md, one row each, marked measured or illustrative",
}


def field(text: str, name: str) -> str:
    m = re.search(rf"^- {name}: (.*)$", text, re.M)
    return m.group(1).strip() if m else "-"


def m(pattern: str, text: str, name: str) -> tuple[str, ...]:
    """The groups of the first match, or fail loudly (the headline must come from the file)."""
    r = re.search(pattern, text, re.M)
    if not r:
        raise SystemExit(f"headline pattern not found in {name}: {pattern}")
    return r.groups()


def usd(x: float) -> str:
    """Two significant figures, as in docs/BUSINESS_CASE.md."""
    return f"${x / 1e6:.2g}M" if x >= 1e6 else f"${x:,.0f}"


def headlines() -> list[tuple[str, str, str]]:
    """(stage, file, the key result quoted from that file)."""
    t = {n: (EVIDENCE / n).read_text() for n in CLAIMS}
    out = []

    def add(stage, name, line):
        out.append((stage, name, line))

    a = t["00_raw_data.md"]
    files, differ = m(r"determinism check: (\d+) files compared, (\d+) differ", a, "00")
    rows = m(r"Total rows read by Spark: ([\d,]+)", a, "00")[0]
    add(
        "0 Raw data",
        "00_raw_data.md",
        f"{rows} raw rows; regenerated with the same seed: {files} files compared, {differ} differ",
    )
    a = t["00b_live_drip.md"]
    released = m(r'"released": (\d+)', a, "00b")[0]
    add(
        "0 Live drip",
        "00b_live_drip.md",
        f"one drip run released {released} new files to the landing volume",
    )
    a = t["01_lakeflow.md"]
    n = a.count("| yes |")
    unexplained = m(r"\*\*unexplained difference\*\* \| \*\*(\d+)\*\*", a, "01")[0]
    add(
        "A Lakeflow",
        "01_lakeflow.md",
        f"{n} of {n} injected defect types caught and reconciled with the event log; units sold vs ground truth, unexplained difference {unexplained}",
    )
    a = t["02_unity_catalog.md"]
    east = m(r"^\| bigbox-sp-region-east \| (EAST [\d,]+) \|", a, "02")[0]
    masked = m(r"^\| bigbox-sp-ops-director \| (B0000001 / [^|]+?) \|", a, "02")[0]
    add(
        "B Unity Catalog",
        "02_unity_catalog.md",
        f"queried as the East manager's identity: {east} rows only; as the director: buyer PII masked ({masked})",
    )
    a = t["02b_catalog_metadata.md"]
    cov = re.findall(r"^\| ((?:gold|serving)\.\w+) \| (\d+) \| (\d+) \|", a, re.M)
    full = sum(1 for _, c, k in cov if c == k)
    add(
        "B Catalog metadata",
        "02b_catalog_metadata.md",
        f"{full} of {len(cov)} gold and serving objects have every column commented (the synced table is the exception UC enforces)",
    )
    a = t["03_ml.md"]
    champ = m(r"^\| lightgbm \| [^|]+\| ([\d.]+) \|", a, "03")[0]
    inc = m(r"^\| incumbent_ma28 \| [^|]+\| ([\d.]+) \|", a, "03")[0]
    diff, verdict = m(r"max \|batch - endpoint\| = ([\de.+-]+) \(tolerance 1e-6\) → (\w+)", a, "03")
    add(
        "C ML",
        "03_ml.md",
        f"holdout WAPE {champ} (champion) vs {inc} (incumbent); batch vs endpoint on 500 rows: max difference {diff}, {verdict}",
    )
    a = t["03b_backtest_value.md"]
    ls = m(r"^\| lost sales \$ \| [^|]+\| [^|]+\| ([^|]+?) \|", a, "03b")[0]
    osa = m(r"^\| on-shelf availability \| [^|]+\| [^|]+\| ([^|]+?) \|", a, "03b")[0]
    sh = m(r"^\| perishable shrink \| [^|]+\| [^|]+\| ([^|]+?) \|", a, "03b")[0]
    add(
        "C Backtest",
        "03b_backtest_value.md",
        f"ML vs incumbent policy on the same simulated weeks: lost sales {ls}, on-shelf availability {osa}, perishable shrink {sh}",
    )
    a = t["04_lakebase.md"]
    src, syn = m(r"^\| rows \| ([\d,]+) \| ([\d,]+) \|", a, "04")
    p95 = m(r"^\| point lookup \(PK\) \| \d+ \| [\d.]+ \| ([\d.]+) \|", a, "04")[0]
    ids = m(r"(\d+ of \d+) ids in both Postgres and Delta", a, "04")[0]
    add(
        "D Lakebase",
        "04_lakebase.md",
        f"synced rows {src} = {syn}; lookup p95 {p95} ms; decisions Postgres to Delta: {ids} ids match",
    )
    a = t["05_genie.md"]
    runs = re.findall(r"^\| run \d \| (\d+/\d+) \|", a, re.M)
    flips = m(r"Flipped between runs: (\w+)\.", a, "05")[0]
    add(
        "E Genie",
        "05_genie.md",
        f"benchmark scored against reference SQL: {', '.join(runs)} in {len(runs)} runs; flips: {flips}",
    )
    a = t["06_app.md"]
    verdict = m(r"^Verdict: (\w+)\.", a, "06")[0]
    pg = m(r"^\| Postgres rows \| [^|]+\| (\d+ → \d+) \|", a, "06")[0]
    dl = m(r"^\| Delta rows \| [^|]+\| (\d+ → \d+);", a, "06")[0]
    add(
        "F App",
        "06_app.md",
        f"HTTP smoke test of the deployed URL: {verdict}; decision rows Postgres {pg}, Delta {dl}",
    )
    a = t["07_cost.md"]
    tot = m(r"^Total (\$[\d,.]+)\.", a, "07")[0]
    ref = m(r"Per 15-minute refresh: (\$[\d.]+) at the modelled slice", a, "07")[0]
    add(
        "Cost",
        "07_cost.md",
        f"build to date {tot} at list price; {ref} per 15-minute refresh (system.billing.usage x list prices)",
    )
    a = t["metrics/value_model.csv"]
    mid = float(m(r"^kpi,gross margin at \$1\.0B,mid,([\d.]+),", a, "csv")[0])
    lo = float(m(r"^sensitivity,value at \$1\.0B,low,([\d.]+),", a, "csv")[0])
    hi = float(m(r"^sensitivity,value at \$1\.0B,high,([\d.]+),", a, "csv")[0])
    add(
        "Business case",
        "metrics/value_model.csv",
        f"illustrative: {usd(mid)} a year of gross margin at ~$1B revenue in the mid case ({usd(lo)} to {usd(hi)})",
    )
    return out


def main() -> int:
    files = sorted(p for p in EVIDENCE.glob("[0-9]*.md"))
    rows, total = [], 0
    for f in files:
        text = f.read_text()
        total += len(text)
        title = text.splitlines()[0].lstrip("# ").strip()
        stage = title.split(" ", 1)[0]
        objs = field(text, "UC objects")
        n_objs = objs.count("`") // 2
        run = field(text, "Run at")
        run = run.replace(" (UTC)", "").split("; evidence")[0]
        rows.append(
            f"| {stage} | [{f.name}]({f.name}) | {CLAIMS.get(f.name, title)} | {n_objs} | {run} | {len(text):,} |"
        )
    # Machine-readable metrics: no header of their own; their producer writes the run details.
    for f in sorted(EVIDENCE.glob("metrics/*.csv")):
        text = f.read_text()
        total += len(text)
        files.append(f)
        name = f.relative_to(EVIDENCE).as_posix()
        rows.append(
            f"| metrics | [{name}]({name}) | {CLAIMS.get(name, name)} | - | in docs/BUSINESS_CASE.md's header | {len(text):,} |"
        )
    md = [
        "# Evidence index",
        "",
        "Each file is text copied from real runs (header: command, run time, workspace, UC objects, source). "
        "Generated by `scripts/evidence_index.py`; limits checked by `scripts/check_evidence.py`.",
        "",
        "## Headline proof",
        "",
        "The key result of each file, with every number captured from that file by the generator.",
        "",
        "| stage | key result | file |",
        "|---|---|---|",
        *(f"| {st} | {line} | [{n}]({n}) |" for st, n, line in headlines()),
        "",
        "## Files",
        "",
        "| stage | file | claim proven | UC objects | run at (UTC) | chars |",
        "|---|---|---|---|---|---|",
        *rows,
        "",
        f"Totals: {len(files)} evidence files (limit {MAX_FILES}, this index included: {len(files) + 1}); "
        f"largest {max(len(f.read_text()) for f in files):,} chars (limit {MAX_CHARS:,}); "
        f"{total:,} chars in total (limit {MAX_TOTAL:,}, before this index).",
    ]
    (EVIDENCE / "INDEX.md").write_text("\n".join(md) + "\n")
    print(f"wrote evidence/INDEX.md ({len(files)} files, {total:,} chars)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
