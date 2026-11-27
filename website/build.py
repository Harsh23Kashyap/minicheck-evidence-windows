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
    row["doc_excerpt"] = raw["doc_excerpt"]
content = (WEB / "template.html").read_text()
status = "<div><strong>160</strong><span>sampled documents</span></div><div><strong>64 / 96</strong><span>development / test</span></div>"
if research.exists():
    status += "<div><strong>3</strong><span>measured evidence policies</span></div>"
    names = {
        "baseline": "Original chunks",
        "windows": "Small windows",
        "neighbors": "Neighbor repair",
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
content = content.replace("/* STYLE */", (WEB / "style.css").read_text()).replace(
    "/* DATA */", json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
)
app = (WEB / "app.js").read_bytes()
content = content.replace("VERSION", hashlib.sha256(app).hexdigest()[:12]).replace(
    "<!-- EDITOR -->", (WEB / "editor.html").read_text()
)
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
