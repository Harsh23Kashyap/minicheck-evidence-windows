"""Make the original study's wide figures reachable with a keyboard."""
from pathlib import Path
from html.parser import HTMLParser
import hashlib,json,re,sys
root=Path(sys.argv[1]);assert (root/'index.html').is_file()
class FocusRegions(HTMLParser):
 def __init__(self,source):
  super().__init__(convert_charrefs=False);self.source=source;self.lines=[0];self.edits=[]
  for m in re.finditer('\n',source):self.lines.append(m.end())
 def handle_starttag(self,tag,attrs):
  attrs=dict(attrs)
  if tag!='div' or 'tabindex' in attrs:return
  if 'chart-frame' not in attrs.get('class','').split() and attrs.get('id')!='path-region':return
  text=self.get_starttag_text();extra=' tabindex="0"'
  if 'role' not in attrs:extra+=' role="region"'
  if not any(k.startswith('aria-label') for k in attrs):extra+=' aria-label="Recorded result comparison"'
  line,col=self.getpos();start=self.lines[line-1]+col
  self.edits.append((start+len(text)-1,extra))
 def edited(self):
  self.feed(self.source);text=self.source
  for start,extra in reversed(self.edits):text=text[:start]+extra+text[start:]
  return text
keyboard_pan = """<script id="study-horizontal-scroll">
document.addEventListener('keydown', (event) => {
  const region = event.target;
  if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey
      || (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight')) return;
  if (!(region instanceof HTMLElement)
      || !region.matches(':is(.chart-frame,.chart-scroll,#path-region)[tabindex="0"]')
      || region.scrollWidth <= region.clientWidth + 1) return;

  const previous = region.scrollLeft;
  const step = Math.max(40, Math.floor(region.clientWidth / 4));
  region.scrollBy({left: event.key === 'ArrowRight' ? step : -step, behavior: 'instant'});
  if (region.scrollLeft !== previous) event.preventDefault();
});
</script>"""
count=0
for p in root.rglob('*.html'):
 parser=FocusRegions(p.read_text());new=parser.edited()
 if parser.edits:
  assert '</body>' in new
  before,after=new.rsplit('</body>',1)
  new=before+keyboard_pan+'\n</body>'+after
  p.write_text(new)
  count+=len(parser.edits)
for p in sorted(root.rglob('*manifest*.json'),key=lambda p:len(p.parts),reverse=True):
 try:outer=json.loads(p.read_text());data=outer.get('files',outer)
 except Exception:continue
 if not isinstance(data,dict) or not data:continue
 if not all(isinstance(v,str) and re.fullmatch('[a-f0-9]{64}',v) and (p.parent/k).is_file() for k,v in data.items()):continue
 for name in data:data[name]=hashlib.sha256((p.parent/name).read_bytes()).hexdigest()
 p.write_text(json.dumps(outer,indent=2)+'\n')
assert count>0,'No matching original figures'
print(f'Keyboard focus and horizontal panning added to {count} wide figures.')
