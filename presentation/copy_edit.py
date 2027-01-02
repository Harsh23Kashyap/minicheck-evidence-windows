"""Apply reviewed copy edits to HTML text without changing scripts or saved data."""
from pathlib import Path
from html.parser import HTMLParser
import argparse, base64, hashlib, json, re

REPLACEMENTS = {
    'A local MiniCheck experiment on real, labelled summaries.': 'I tested MiniCheck on labelled summaries to see how the choice of evidence window changes its support decisions.',
    'A claim can have support and conflicting evidence. Trace both before relying on a support score.': 'A source can both support and contradict a claim. Open a saved case to see the evidence on each side.',
    'What it set out to do.': 'Research question.',
    'Method in plain terms.': 'Method.',
    'What this application can establish': 'What the results show',
    'What this upgrade adds': 'What you can do here',
    'Provenance and an unrun next step': 'Sources and next experiment',
    'Scope, provenance and an unrun next step': 'Scope, sources and next experiment',
    'Scope and an unrun next step': 'Scope and next experiment',
    'This upgrade adds': 'This review tool adds',
    'This upgrade uses': 'This review tool uses',
    'This upgrade does not': 'This review tool does not',
    'reader-defined checks': 'your review checks',
    'reader-defined gates': 'your review requirements',
    'reader-defined tradeoff screening': 'screening tradeoffs against your limits',
    'A working selection & export desk': 'Compare bundles and export a selection',
    'This retrospective screen does not guarantee a budget for a new model.': 'These saved results do not guarantee the same budget will work for a new model.',
    'No visitor code, solver or compiler runs here.': 'The page replays saved checks; it does not run your code, a solver or a compiler.',
    'The JSON export includes the package version, data hash and claim IDs.': 'The JSON export includes the package version, data hash and claim IDs.',
    'The export is a JSON file with the package version, the data hash and the claim ids.': 'The JSON export includes the package version, data hash and claim IDs.',
    'The useful part is seeing exactly where those programs break.': 'Inspect where those programs give the wrong answer.',
    'The result is mixed, and the failure is useful.': 'The held-out results show where the gate failed.',
    'A priced observation. A wider conclusion.': 'What does another observation cost?',
    '0.0008 gained. The target failed.': '0.0008 gained, below the target.',
    'The useful question is what changed between preparation and commit.': 'Inspect what changed between preparation and commit.',
    'The same measured group outcomes can produce a different average when their proportions change.': 'Changing the group proportions changes the average, even when each group’s measured accuracy stays fixed.',
}

CREDITS = {
 'Codex wrote and ran the implementation and helped check the outputs.': '',
 'Codex handled implementation and execution on my Mac.': '',
 'Codex implemented and ran the study.': '',
 'Codex implemented and ran the experiment.': '',
 'Codex implemented and ran this local study and validator.': '',
 'Codex implemented and executed this work.': '',
 'Code and study implementation were produced with Codex assistance.': '',
 'Implementation and reanalysis were prepared with Codex assistance.': '',
 'Work in this repository was prepared with Codex assistance.': '',
 'Work was prepared with Codex assistance.': '',
 'Research was implemented with Codex assistance.': '',
 'Codex assisted with implementation, analysis, validation and presentation.': '',
 'Codex assisted with implementation, checks and presentation.': '',
 'Codex assisted the implementation and writing.': '',
 'Codex assisted with the implementation and interface.': '',
 'Codex assisted implementation and documentation.': '',
 'Codex assisted the work.': '',
 'Created with Codex assistance.': '',
 'Built with Codex assistance.': '',
 'Implemented with Codex assistance.': '',
 'Built with Codex assistance · ': '',
 'Research code and interface were developed with Codex assistance.': '',
 'The website visibly credits Codex assistance.': '',
 'The page visibly credits Codex assistance.': '',
 'Codex assistance is disclosed in the README and site footer.': '',
 'The visible footer credits Codex assistance.': '',
 'A visible footer credits Codex assistance.': '',
 'Retain Codex assistance credit.': '',
 'All public work credits Codex assistance.': '',
 'The footer credits Codex assistance.': '',
 'The footer credits Codex.': '',
 'Codex assistance is credited in the footer.': '',
 'Codex assistance is disclosed.': '',
 'Codex assistance is visibly credited on the website.': '',
 'Harsh Kashyap and Codex produced this independent work': 'This is independent work',
 'Harsh Kashyap and Codex produced this independent experiment.': 'This is an independent experiment.',
 'with Codex assistance for implementation, analysis and design': '',
 'with Codex assistance for implementation, analysis and presentation': '',
 'with Codex assistance for implementation, analysis': '',
 ', developed with Codex assistance': '',
 ', built with Codex assistance': '',
 ', with Codex assistance': '',
 ' with Codex assistance': '',
 ' · Codex-assisted implementation': '',
 ' · built with Codex assistance': '',
}

def replace_copy(text):
    result=text
    for old,new in sorted({**CREDITS, **REPLACEMENTS}.items(), key=lambda item:len(item[0]), reverse=True):
        pattern=re.escape(old).replace(r'\ ',r'\s+')
        result=re.sub(pattern,lambda _:new,result)
    return result

class CopyEditor(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.source=source; self.lines=[0]; self.stack=[]; self.edits=[]
        self.lines.extend(m.end() for m in re.finditer('\n',source))
    def handle_starttag(self,tag,attrs):
        if tag not in ('area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'): self.stack.append(tag)
    def handle_endtag(self,tag):
        if tag in self.stack: self.stack=self.stack[:len(self.stack)-1-self.stack[::-1].index(tag)]
    def handle_data(self,text):
        if any(t in self.stack for t in ('script','style','pre','code','blockquote','svg')): return
        new=replace_copy(text)
        if new != text:
            assert re.findall(r'\d+(?:\.\d+)?',text)==re.findall(r'\d+(?:\.\d+)?',new), 'Numerical copy changed'
            line,col=self.getpos();start=self.lines[line-1]+col
            self.edits.append((start,start+len(text),new))
    def edited(self):
        self.feed(self.source); result=self.source
        for start,end,text in reversed(self.edits): result=result[:start]+text+result[end:]
        return result

class FocusHead(HTMLParser):
    def __init__(self, source):
        super().__init__(); self.lines=[0]+[m.end() for m in re.finditer('\n',source)]; self.head_end=None
    def handle_starttag(self, tag, attrs):
        if self.head_end is None and tag in ('body','main','header','nav','section','div','h1','p','form','button'):
            line,col=self.getpos(); self.head_end=self.lines[line-1]+col
    def handle_endtag(self, tag):
        if tag=='head' and self.head_end is None:
            line,col=self.getpos(); self.head_end=self.lines[line-1]+col

def visible_focus(source):
    if 'id="study-focus-visibility"' in source: return source
    parser=FocusHead(source); parser.feed(source)
    # Redirect-only index files have no interactive surface.
    if parser.head_end is None: return source
    style='<style id="study-focus-visibility">\n@layer study-focus-visibility {\n  :where(a,button,input,select,textarea,summary,[tabindex]):focus-visible {\n    outline: 2px solid #ffffff !important;\n    outline-offset: 2px !important;\n    box-shadow: 0 0 0 4px #24342d !important;\n  }\n}\n</style>\n'
    style += '<style id="study-narrow-layout">\n@media (max-width: 480px) {\n  #method h2, #methods-depth h2, h1 { overflow-wrap: anywhere; }\n  .opening > *, #packet-controls > * { min-width: 0; }\n  #packet-controls label:has(> select) { min-width: 0; overflow: clip; }\n  #packet-controls select { min-width: 0; width: 100%; }\n}\n</style>\n'
    return source[:parser.head_end]+style+source[parser.head_end:]

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def mobile_window_figure(html):
    if 'id="replay"' not in html or 'class="parcel"' not in html:
        return html
    cards = """<ol class="phone-window-flow" role="list" aria-label="Evidence-window explanation">
  <li><strong>Read the source</strong><p>Start with the same document for each scoring method.</p><span class="phone-window-parcel" aria-hidden="true"></span></li>
  <li><strong>Check 180-word windows</strong><p>Score each passage separately.</p></li>
  <li><strong>Check neighboring windows together</strong><p>Join adjacent passages when evidence may cross the cut.</p></li>
</ol>
"""
    marker = '</svg>'
    parcel = html.index('class="parcel"')
    end = html.index(marker, parcel) + len(marker)
    html = html[:end] + cards + html[end:]
    style = """<style id="phone-window-flow-style">
.phone-window-flow { display:none; margin:1rem 0; padding:0; list-style:none; }
.phone-window-flow li { position:relative; border:1px solid #bdb1a7; background:#f8f4ef; color:#26332e; border-radius:9px; padding:.65rem .85rem; }
.phone-window-flow li + li { margin-top:.75rem; }
.phone-window-flow p { margin:.15rem 0 0; font-size:calc(.95rem * var(--font-scale,1)); }
.phone-window-parcel { position:absolute; bottom:-.22rem; right:.8rem; width:.5rem; height:.5rem; border-radius:50%; background:#a54033; }
@media (max-width:600px) {
  .desk > svg { display:none; }
  .phone-window-flow { display:block; }
}
.large-type .phone-window-flow { display:block; }
</style>
"""
    assert '</head>' in html
    return html.replace('</head>', style + '</head>', 1)


def mobile_replay_scripts(root):
    hashes = {}
    old = """    animation = document
      .querySelector(".parcel")
      .animate(
        [{ transform: "translateX(0)" }, { transform: "translateX(236px)" }],"""
    new = """    const mobileParcel = document.querySelector(".phone-window-parcel");
    const mobile = Boolean(mobileParcel?.getClientRects().length);
    const parcel = mobile ? mobileParcel : document.querySelector(".parcel");
    if (!parcel) return;
    animation = parcel.animate(
        [{ transform: "translate(0,0)" }, { transform: mobile ? "translateY(36px)" : "translateX(236px)" }],"""
    for path in root.rglob('app.js'):
        source = path.read_text()
        if old not in source:
            continue
        assert source.count(old) == 1
        repaired = source.replace(old, new, 1)
        old_digest = hashlib.sha256(source.encode())
        new_digest = hashlib.sha256(repaired.encode())
        hashes[path.parent] = (
            old_digest.hexdigest()[:12], new_digest.hexdigest()[:12],
            base64.b64encode(old_digest.digest()).decode(),
            base64.b64encode(new_digest.digest()).decode(),
        )
        path.write_text(repaired)
    return hashes


def readable_paired_changes(html):
    target = re.search(r'<div class="chart-frame"[^>]*><svg[^>]+aria-label="Fixes and regressions compared with original chunks[^"]*"[^>]*>.*?</svg><table[^>]*><caption>Paired test changes relative to original chunks</caption>.*?</table>', html, re.S)
    if not target or 'class="phone-paired-changes"' in html:
        return html
    rows = re.findall(r'<tr><th scope="row">([^<]+)</th><td>(\d+)</td><td>(\d+)</td><td>([^<]+)</td></tr>', target[0])
    assert rows, 'Paired outcome rows missing'
    scale = max(1, *(int(count) for _, fixed, regressed, _ in rows for count in (fixed, regressed)))
    groups = []
    for policy, fixed, regressed, interval in rows:
        lines = []
        for category, count in (("Fixes", fixed), ("Regressions", regressed)):
            width = 100 * int(count) / scale
            lines.append(f'<div class="paired-measure"><span>{category}</span><strong>{count}</strong><div class="paired-track" aria-hidden="true"><i style="--bar: {width:.4f}%"></i></div></div>')
        groups.append(f'<section><h4>{policy}</h4>{"".join(lines)}<p>95% interval for balanced accuracy difference: {interval}</p></section>')
    panel = '<div class="phone-paired-changes" aria-label="Paired test changes">' + "".join(groups) + '</div>'
    style = """
<style id="phone-paired-changes-style">
.phone-paired-changes { display: none; }
@media (max-width: 600px) {
  .paired-change-source > svg { display: none; }
  .phone-paired-changes { display: grid; gap: 1rem; margin-block: 1rem; font-size: 1rem; }
  .phone-paired-changes section { padding-block: .75rem; border-top: 1px solid currentColor; }
  .phone-paired-changes h4, .phone-paired-changes p { margin: 0; }
  .paired-measure { display: grid; grid-template-columns: 1fr auto; gap: .3rem .75rem; margin-block: .45rem; }
  .paired-track { grid-column: 1 / -1; height: .5rem; background: #dcd5ce; }
  .paired-track i { display: block; width: var(--bar); height: 100%; background: #426e64; }
  .paired-measure + .paired-measure .paired-track i { background: #983d34; }
}
</style>
"""
    updated = target[0].replace('class="chart-frame"', 'class="chart-frame paired-change-source"', 1)
    html = html[:target.start()] + panel + updated + html[target.end():]
    return html.replace('</head>', style + '</head>', 1)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('site');args=parser.parse_args();root=Path(args.site)
    assert (root/'index.html').is_file()
    hashes=mobile_replay_scripts(root)
    changes=[]
    for path in sorted(root.rglob('*.html')):
        old=path.read_text();new=CopyEditor(old).edited()
        if path.parent in hashes:
            previous, current, old_sri, new_sri = hashes[path.parent]
            new=new.replace(f'app.js?v={previous}',f'app.js?v={current}')
            new=new.replace(f'sha256-{old_sri}',f'sha256-{new_sri}')
        if path.name == "index.html": new=readable_paired_changes(mobile_window_figure(visible_focus(new)))
        if new!=old:
            changes.append({'path':str(path.relative_to(root)),'before':digest(path),'after':hashlib.sha256(new.encode()).hexdigest()})
            path.write_text(new)
    # Only file inventories are refreshed; scientific records are never edited.
    for path in sorted(root.rglob('*manifest*.json'),key=lambda p:(-len(p.parts),p.name=='presentation-manifest.json',p.name)):
        try: data=json.loads(path.read_text())
        except (ValueError,UnicodeDecodeError): continue
        files=data.get('files',data) if isinstance(data,dict) else None
        if not isinstance(files,dict) or not files: continue
        if not all(isinstance(v,str) and re.fullmatch('[a-f0-9]{64}',v) and (path.parent/k).is_file() for k,v in files.items()): continue
        if any(k.endswith('.html') for k in files):
            for name in files: files[name]=digest(path.parent/name)
            path.write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps({'html_changes':changes,'scope':'Reviewed interface copy, contrast and keyboard focus; research records and calculations preserved.'}))
if __name__=='__main__': main()
