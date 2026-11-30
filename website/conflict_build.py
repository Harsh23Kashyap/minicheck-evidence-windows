"""Build the new application only from independently checked saved records."""
import base64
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
    model_name = 'packet-model-' + hashlib.sha256((WEB / 'packet-model.mjs').read_bytes()).hexdigest()[:16] + '.mjs'
    for old in out.glob('packet-model*.mjs'):
        old.unlink()
    shutil.copy2(WEB / 'packet-model.mjs', out / model_name)
    (out / 'packet.js').write_text((WEB / 'packet.js').read_text().replace('./packet-model.mjs', './' + model_name))
    for name in ['reading.js', 'packets.json']:
        shutil.copy2(WEB / name, out / name)
    result = '<h2>No advantage on the primary bridge task</h2><p class="result-verdict">Joined and fragment: 16/64 correct each (25%). Difference 0.0 pp, 95% family-bootstrap interval −4.7 to +4.7 pp. Two fixes, two regressions, 60 correctness ties.</p>'
    result += '<div class="packet-table-scroll" role="region" tabindex="0" aria-label="Held-out comparison, scroll horizontally"><table class="results-table"><caption>Held-out authored packets; strict threshold&gt;0.5 for both polarity channels</caption><thead><tr><th scope="col">Cohort</th><th scope="col">Fragment correct</th><th scope="col">Joined correct</th></tr></thead><tbody>'
    for key, label in [('test-bridge','Bridge (primary)'),('test-direct','Direct'),('test-all','All held-out')]:
        table = analysis['groups'][key]
        result += f'<tr><th scope="row">{label}</th><td>{table["fragment"]["correct"]}/{table["fragment"]["n"]} ({table["fragment"]["accuracy"]:.1%})</td><td>{table["joined"]["correct"]}/{table["joined"]["n"]} ({table["joined"]["accuracy"]:.1%})</td></tr>'
    result += '</tbody></table></div><p class="caption">Conflict recall: 0/16 primary bridge conflicts; 0/32 all held-out conflicts, for both methods. Constant four-state prediction scores 25% on this balanced cohort. It is a sanity check; the joined equally informed method is the primary control.</p><p class="caption">Each method uses 768 logical scoring calls across 192 cases. Fragment 21,464 input tokens; joined 33,328 (55.3% more). Exact caching yields 1,200 unique calls from 1,536 logical calls. Equal calls do not imply equal compute. Actual session 65.72 s including 3.33 s loading; timings are descriptive under shared local load.</p><p class="caption">Post-run diagnosis: every positive support channel stayed below 0.5. This two-channel proxy failed on short authored fixtures. Low positive support does not prove refutation. The 95% interval is conditional on 16 lexical families with shared grammar and one checkpoint/runtime.</p>'
    for source, target in [('PROTOCOL.md','conflict-protocol.md'),('FINDINGS.md','conflict-findings.md'),('run-01/analysis.json','conflict-analysis.json')]:
        shutil.copy2(EXP / source, out / 'downloads' / target)
    names = [p for p in EXP.rglob('*') if p.is_file() and p.suffix in ['.md','.py','.json','.jsonl'] and '__pycache__' not in p.parts]
    with zipfile.ZipFile(out / 'downloads/conflict-source.zip', 'w') as z:
        for p in sorted(names):
            info = zipfile.ZipInfo('evidence-conflict-v2/' + p.relative_to(EXP).as_posix(), (2026, 11, 30, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_STORED
            z.writestr(info, p.read_bytes())
    content = content.replace('<!-- PACKET_APP -->',(WEB / 'packet.html').read_text()).replace('<!-- CONFLICT_RESULTS -->',result).replace('/* STYLE */',(WEB/'packet.css').read_text()).replace('READING_VERSION',hashlib.sha256((WEB/'reading.js').read_bytes()).hexdigest()[:12]).replace('PACKET_VERSION',hashlib.sha256((out/'packet.js').read_bytes()).hexdigest()[:12])

    import re
    for name in ['app.js', 'reading.js', 'packet.js']:
        raw = (WEB / name).read_bytes() if name == 'app.js' else (out / name).read_bytes()
        sri = 'sha256-' + base64.b64encode(hashlib.sha256(raw).digest()).decode()
        content = re.sub(r'(<script[^>]*src="\./' + re.escape(name) + r'[^"]*")', lambda m: m[1] + ' integrity="' + sri + '" crossorigin="anonymous"', content)
    return content
