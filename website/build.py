"""Build the static evidence-window workbench from saved research artifacts."""

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "website"
OUT = WEB / "dist"
OUT.mkdir(exist_ok=True)
(OUT / "downloads").mkdir(exist_ok=True)
sample = json.loads((WEB / "cases.json").read_text())
research = ROOT / "results/study.json"
data = (
    json.loads(research.read_text())
    if research.exists()
    else {
        "status": "inference_pending",
        "rows": json.loads((ROOT / "results/sample-manifest.json").read_text()),
    }
)
private = {r["id"]: r for r in sample}
for row in data["rows"]:
    raw = private[row["id"]]
    row["claim_excerpt"] = raw["claim_excerpt"]
    row["doc_excerpt"] = raw.get("doc_excerpt", "")
    row["evidence_excerpts"] = raw.get("evidence_excerpts", {})
content = (WEB / "template.html").read_text()
status = "<div><strong>160</strong><span>sampled documents</span></div><div><strong>64 / 96</strong><span>development / test</span></div>"
if research.exists():
    status += "<div><strong>3</strong><span>measured evidence policies</span></div>"
    names = {
        "baseline": "Original chunks",
        "windows": "Small windows",
        "neighbors": "Neighbor pairs",
    }
    bars = []
    rows = []
    for index, (key, name) in enumerate(names.items()):
        metric = data["methods"][key]["test"]
        ba = metric["balanced_accuracy"]
        x = 240
        y = 32 + index * 56
        bars.append(
            f'<text x="0" y="{y + 17}">{name}</text><rect class="bar" x="{x}" y="{y}" width="{ba * 340:.2f}" height="24" rx="3"/><text x="{x + 350}" y="{y + 17}">{ba:.1%}</text>'
        )
        rows.append(
            f'<tr><th scope="row">{name}</th><td>{ba:.1%}</td><td>{metric["unsupported_recall"]:.1%}</td><td>{metric["supported_recall"]:.1%}</td></tr>'
        )
    results = (
        '<div class="chart-frame"><svg class="results-plot" viewBox="0 0 660 205" role="img" aria-label="Test balanced accuracy for each evidence policy, exact values in the next table">'
        + "".join(bars)
        + '</svg><table class="results-table"><caption>Held-out diagnostic test, thresholds selected on development</caption><thead><tr><th scope="col">Policy</th><th scope="col">Balanced accuracy</th><th scope="col">Unsupported recall</th><th scope="col">Supported recall</th></tr></thead><tbody>'
        + "".join(rows)
        + "</tbody></table></div>"
    )
    comparison = data["comparisons"]["neighbors"]
    delta = (
        data["methods"]["neighbors"]["test"]["balanced_accuracy"]
        - data["methods"]["baseline"]["test"]["balanced_accuracy"]
    )
    results = (
        f'<p class="result-verdict">Neighbor pairs changed test balanced accuracy by {delta * 100:+.1f} percentage points versus original chunks: {len(comparison["fixed"])} fix and {len(comparison["regressed"])} regressions. This small sample does not establish an improvement.</p>'
        + results
    )
    test = [row for row in data["rows"] if row["split"] == "test"]
    points = []
    score_rows = []
    for panel, (key, name) in enumerate(names.items()):
        left = 48 + panel * 220
        threshold = data["methods"][key]["dev"]["threshold"]
        y_threshold = 234 - threshold * 180
        points.append(
            f'<text x="{left}" y="24">{name}</text><path class="axis-line" d="M{left} 54v180h160" fill="none"/><path class="reference-line" d="M{left} {y_threshold:.2f}h160"/>'
        )
        for label in [0, 1]:
            subset = [row for row in test if row["label"] == label]
            for index, row in enumerate(subset):
                x = left + 12 + index * 3
                y = 234 - row["scores"][key] * 180
                if label:
                    points.append(
                        f'<circle class="score-supported" cx="{x}" cy="{y:.2f}" r="2.4"/>'
                    )
                else:
                    points.append(
                        f'<path class="score-unsupported" d="M{x - 2:.1f} {y - 2:.2f}h4v4h-4z"/>'
                    )
        metric = data["methods"][key]
        score_rows.append(
            f'<tr><th scope="row">{name}</th><td>{threshold:.3f}</td><td>{metric["test"]["brier"]:.3f}</td><td>{metric["chunk_calls"]}</td></tr>'
        )
    results += (
        '<div class="results-secondary"><h3>Where the scores land</h3><p class="caption">Each mark is one held-out claim. Circles: labelled supported. Squares: labelled unsupported. The dashed line is each policy’s development threshold. A support score is not a calibrated probability of truth.</p><div class="chart-frame"><svg class="results-plot" viewBox="0 0 700 260" role="img" aria-label="All 96 held-out support scores by policy and benchmark label; inspect exact per-case scores in the workbench"><text x="8" y="60">1</text><text x="8" y="238">0</text>'
        + "".join(points)
        + '</svg><table class="results-table"><caption>Thresholds, score error and test scoring budget</caption><thead><tr><th scope="col">Policy</th><th scope="col">Dev threshold</th><th scope="col">Brier score</th><th scope="col">Window calls</th></tr></thead><tbody>'
        + "".join(score_rows)
        + '</tbody></table></div><p class="caption">Brier score is mean squared score error; lower is better on this balanced sample. Window calls count each policy independently; shared windows were cached in the local run. These are not independent wall-clock benchmarks.</p></div>'
    )
    changes = []
    change_rows = []
    change_scale = 140 / max(
        1,
        *(
            len(comparison[category])
            for comparison in data["comparisons"].values()
            for category in ["fixed", "regressed"]
        ),
    )
    for index, (key, name) in enumerate(list(names.items())[1:]):
        comparison = data["comparisons"][key]
        fixed = len(comparison["fixed"])
        regressed = len(comparison["regressed"])
        y = 30 + index * 70
        lo, hi = comparison["paired_ba_delta_interval95"]
        changes.append(
            f'<text x="0" y="{y + 17}">{name}</text><rect class="score-supported" x="220" y="{y}" width="{fixed * change_scale:.2f}" height="20"/><text x="{228 + fixed * change_scale:.2f}" y="{y + 16}">{fixed} {"fix" if fixed == 1 else "fixes"}</text><rect class="score-unsupported" x="470" y="{y}" width="{regressed * change_scale:.2f}" height="20"/><text x="{478 + regressed * change_scale:.2f}" y="{y + 16}">{regressed} regressions</text>'
        )
        change_rows.append(
            f'<tr><th scope="row">{name}</th><td>{fixed}</td><td>{regressed}</td><td>{lo * 100:+.1f} to {hi * 100:+.1f} pp</td></tr>'
        )
    results += (
        '<div class="results-secondary"><h3>Keep the regressions in view</h3><p class="caption">A fix corrects an original-chunk decision; a regression breaks one. Both use development-selected thresholds. The review queue above opens cases whose final decision changes.</p><div class="chart-frame"><svg class="results-plot" viewBox="0 0 760 170" role="img" aria-label="Fixes and regressions compared with original chunks, exact counts and uncertainty in the next table">'
        + "".join(changes)
        + '</svg><table class="results-table"><caption>Paired test changes relative to original chunks</caption><thead><tr><th scope="col">Policy</th><th scope="col">Fixes</th><th scope="col">Regressions</th><th scope="col">95% interval for BA difference</th></tr></thead><tbody>'
        + "".join(change_rows)
        + '</tbody></table></div><p class="caption">Intervals use 1,000 paired document bootstrap resamples with frozen thresholds. They reflect this small selected sample, not uncertainty over all domains or threshold training.</p></div>'
    )
else:
    status += '<p class="pending">The public checkpoint is downloading. The sample and protocol are frozen; model results are not yet available.</p>'
    results = "<p>Inference has not completed. No model-quality improvement or measured score is claimed.</p>"
content = (
    content.replace(
        "<!-- RUN_STATUS -->",
        "Measured saved results" if research.exists() else "Inference pending",
    )
    .replace("<!-- STATUS -->", status)
    .replace("<!-- RESULTS -->", results)
)
content = content.replace("/* STYLE */", (WEB / "style.css").read_text() + "\n" + (WEB / "packet.css").read_text()).replace(
    "/* DATA */", json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
)
app = (WEB / "app.js").read_bytes()
content = content.replace("app.js?v=VERSION", "app.js?v=" + hashlib.sha256(app).hexdigest()[:12]).replace(
    "<!-- EDITOR -->", (WEB / "editor.html").read_text()
)
for label in ["Original accuracy comparison", "Original score distribution", "Original fixes and regressions"]:
    content = content.replace('<div class="chart-frame">', f'<div class="chart-frame" role="region" tabindex="0" aria-label="{label}, scroll horizontally">', 1)
from conflict_build import build as build_conflict
content = build_conflict(content, OUT)
(OUT / "index.html").write_text(content)
shutil.copy2(WEB / "app.js", OUT / "app.js")
shutil.copytree(WEB / "fonts", OUT / "fonts", dirs_exist_ok=True)
for source, target in [
    ("PROTOCOL.md", "protocol.md"),
    ("SOURCES.md", "sources.md"),
    ("FINDINGS.md", "findings.md"),
]:
    path = ROOT / source
    (OUT / "downloads" / target).write_text(
        path.read_text()
        if path.exists()
        else "# Results pending\n\nInference has not completed. No model result is claimed.\n"
    )
(OUT / "downloads/study.json").write_text(
    research.read_text()
    if research.exists()
    else json.dumps({"status": "inference_pending"})
)
print(
    "Built",
    OUT,
    "with",
    len(data["rows"]),
    "real sampled cases; inference",
    "complete" if research.exists() else "pending",
)
