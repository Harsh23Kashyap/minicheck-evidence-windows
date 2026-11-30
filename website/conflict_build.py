"""Build the new application only from independently checked saved records."""
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / 'website'
EXP = ROOT / 'experiments/evidence-conflict-v2'


def build(content, out):
    sys.path.insert(0, str(EXP))
    from verify_release import verify_release
    receipt = verify_release()
    assert receipt == json.loads((EXP / 'run-01/independent-validation.json').read_text())
    subprocess.run(['node', '--test', str(WEB / 'test-packet-model.mjs')], check=True)
    analysis = json.loads((EXP / 'run-01/analysis.json').read_text())
    projection = json.loads((WEB / 'packets.json').read_text())
    assert projection['rows'] == analysis['rows'] and projection['groups'] == analysis['groups']
    assert projection['primary'] == analysis['primary']
    assert projection['analysis_sha256'] == receipt['analysis_sha256']
    assert projection['cohort_sha256'] == hashlib.sha256((EXP / 'cases.json').read_bytes()).hexdigest()
    assert projection['registration_sha256'] == analysis['registration_sha256']
    for name in ['packet.js','packet-model.mjs','reading.js','packets.json']:
        shutil.copy2(WEB / name, out / name)
    result = '<h2>No advantage on the primary bridge task</h2><p class="result-verdict">Joined and fragment:16/64 correct each (25%). Difference0.0pp,95% family-bootstrap interval−4.7 to+4.7pp. Two fixes, two regressions,60 correctness ties.</p>'
    result += '<div class="packet-table-scroll"><table class="results-table"><caption>Held-out authored packets; strict threshold&gt;0.5 for both polarity channels</caption><thead><tr><th scope="col">Cohort</th><th scope="col">Fragment correct</th><th scope="col">Joined correct</th></tr></thead><tbody>'
    for key, label in [('test-bridge','Bridge (primary)'),('test-direct','Direct'),('test-all','All held-out')]:
        table = analysis['groups'][key]
        result += f'<tr><th scope="row">{label}</th><td>{table["fragment"]["correct"]}/{table["fragment"]["n"]} ({table["fragment"]["accuracy"]:.1%})</td><td>{table["joined"]["correct"]}/{table["joined"]["n"]} ({table["joined"]["accuracy"]:.1%})</td></tr>'
    result += '</tbody></table></div><p class="caption">Conflict recall:0/16 primary bridge conflicts;0/32 all held-out conflicts, for both methods. Constant four-state prediction scores25% on this balanced cohort. It is a sanity check; the joined equally informed method is the primary control.</p><p class="caption">Each method uses768 logical scoring calls across192 cases. Fragment21464 input tokens; joined33328 (55.3% more). Exact caching yields1200 unique calls from1536 logical calls. Equal calls do not imply equal compute. Actual session65.72s including3.33s loading; timings are descriptive under shared local load.</p><p class="caption">Post-run diagnosis: every positive support channel stayed below0.5. This two-channel proxy failed on short authored fixtures. Low positive support does not prove refutation. The95% interval is conditional on16 lexical families with shared grammar and one checkpoint/runtime.</p>'
    for source, target in [('PROTOCOL.md','conflict-protocol.md'),('FINDINGS.md','conflict-findings.md'),('run-01/analysis.json','conflict-analysis.json')]:
        shutil.copy2(EXP / source, out / 'downloads' / target)
    names = [p for p in EXP.rglob('*') if p.is_file() and p.suffix in ['.md','.py','.json','.jsonl'] and '__pycache__' not in p.parts]
    with zipfile.ZipFile(out / 'downloads/conflict-source.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(names):
            z.write(p, 'evidence-conflict-v2/' + p.relative_to(EXP).as_posix())
    return content.replace('<!-- PACKET_APP -->',(WEB / 'packet.html').read_text()).replace('<!-- CONFLICT_RESULTS -->',result).replace('/* STYLE */',(WEB/'packet.css').read_text()).replace('READING_VERSION',hashlib.sha256((WEB/'reading.js').read_bytes()).hexdigest()[:12]).replace('PACKET_VERSION',hashlib.sha256((WEB/'packet.js').read_bytes()).hexdigest()[:12])
