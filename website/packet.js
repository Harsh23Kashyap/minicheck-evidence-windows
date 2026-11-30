import { LABELS, PROXY_LABELS, derivePacket, validateData, parseReviews, exportPacket, packetMarkdown, selectedReplay } from './packet-model.mjs';
const $ = id => document.getElementById(id);
const KEY = 'greg-evidence-reviews-v2';
const esc = value => String(value).replace(/[&<>"']/g, c => ({ '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;' })[c]);
const pct = n => (n * 100).toFixed(1) + '%';
let data, loading = false, selected, reviews = Object.create(null), drafts = Object.create(null), undo;
let storageWritable = true, storageMessage = '', step = 0, animation, playing = false, visible = false, globallyPaused = false;
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const observer = new IntersectionObserver(entries => {
  visible = entries[0]?.isIntersecting || false;
  if (!visible) stop();
}, { threshold: .2 });

function current() { return data?.rows.find(r => r.id === selected); }
function draft() {
  if (!drafts[selected]) drafts[selected] = reviews[selected] ? { ...reviews[selected], included:[...reviews[selected].included] } : { included:[true,true], order:'ab', disposition:'other', note:'' };
  return drafts[selected];
}
function storageStatus() { if ($('packet-storage-status')) $('packet-storage-status').textContent = storageMessage; }
function persist() {
  if (!storageWritable) return false;
  try {
    localStorage.setItem(KEY, JSON.stringify({ schema:2, cohort_sha256:data.cohort_sha256, reviews:Object.values(reviews) }));
    return true;
  } catch {
    storageWritable = false;
    storageMessage = 'Browser storage is unavailable. Reviews remain in this session; export a packet to keep a copy.';
    storageStatus(); return false;
  }
}
function filtered() {
  const term = $('packet-search').value.trim().toLowerCase();
  return data.rows.filter(r => {
    const filter = $('packet-filter').value;
    return ($('packet-split').value === 'all' || r.split === $('packet-split').value) &&
      ($('packet-mode').value === 'all' || r.mode === $('packet-mode').value) &&
      (!term || (r.id + ' ' + r.subject + ' ' + r.positive_claim).toLowerCase().includes(term)) &&
      (filter === 'all' || filter === 'disagree' && r.methods.fragment.state !== r.methods.joined.state ||
      filter === 'conflict' && r.gold === 'both' || filter === 'reviewed' && Boolean(reviews[r.id]) || filter === 'unreviewed' && !reviews[r.id]);
  });
}
function showList() {
  const rows = filtered();
  if (!rows.some(r => r.id === selected)) selected = rows.filter(r => r.mode === 'bridge' && r.gold === 'both').sort((a,b) => a.id.localeCompare(b.id))[0]?.id || rows[0]?.id;
  $('packet-count').textContent = `${rows.length} matching packets · ${Object.keys(reviews).length} saved review${Object.keys(reviews).length === 1 ? '' : 's'}`;
  $('packet-select').innerHTML = rows.length ? rows.map(r => `<option value="${esc(r.id)}">${esc(r.subject)} · ${r.mode} · ${esc(r.id)}</option>`).join('') : '<option>No matching packet</option>';
  $('packet-select').disabled = !rows.length;
  if (selected) $('packet-select').value = selected;
  showCase();
}
function proofText(row, result, positive) {
  const terminal = positive ? result.positive : result.negative;
  if (!terminal) return `No ${positive ? 'positive' : 'explicit negative'} target derivation from the included blocks.`;
  const byKey = new Map(result.facts.map(f => [JSON.stringify(f.fact), f]));
  const path = [], visit = fact => { for (const key of fact.premises) visit(byKey.get(key)); path.push(`Block ${fact.block ? 'B' : 'A'}: ${fact.sentence}`); };
  visit(terminal);
  return path.join(' → ') + ` → ${positive ? row.positive_claim : row.negative_claim}`;
}
function motionMarkup(row, result, included) {
  const support = Boolean(result.positive), negative = Boolean(result.negative);
  const active = support || negative;
  const startLabel = included[0] && included[1] ? 'Blocks A + B' : included[0] ? 'Block A only' : included[1] ? 'Block B only' : 'No blocks';
  return `<figure class="packet-motion" aria-labelledby="packet-sequence-title"><figcaption id="packet-sequence-title">${esc(row.subject)}: ${esc(row.target)} · two signed proof paths</figcaption>
  <svg viewBox="0 0 720 200" role="img" aria-label="Selected evidence: ${esc(startLabel)}. ${support ? 'A positive target proof exists.' : 'No positive target proof.'} ${negative ? 'An explicit negative target proof exists.' : 'No explicit negative target proof.'} Exact sentences are listed above.">
  <path class="proof-rail" stroke-dasharray="${active ? 'none' : '5 5'}" d="M48 100H340"/>
  ${support ? '<path class="proof-positive" d="M340 100H440V48H672"/>' : ''}
  ${negative ? '<path class="proof-negative" d="M340 100H440V152H672"/>' : ''}
  <rect class="proof-stop" x="12" y="75" width="160" height="50" rx="3"/><rect class="proof-stop" x="240" y="75" width="160" height="50" rx="3"/>
  <rect class="proof-stop" x="502" y="23" width="206" height="50" rx="3"/><rect class="proof-stop" x="502" y="127" width="206" height="50" rx="3"/>
  <text x="24" y="105">${esc(startLabel)}</text><text x="254" y="105">${row.mode === 'bridge' ? 'Fact + signed rule' : 'Literal target facts'}</text>
  <text x="516" y="54">${support ? 'Positive proof exists' : 'No positive proof'}</text><text x="516" y="158">${negative ? 'Negative proof exists' : 'No negative proof'}</text>
  <circle class="proof-marker" cx="48" cy="100" r="6"/></svg>
  <div class="packet-actions" role="group" aria-label="Proof reading sequence"><button type="button" id="packet-play">Play explanation</button><button type="button" data-packet-step="0" aria-pressed="true">1 · Premises</button><button type="button" data-packet-step="1" aria-pressed="false">2 · ${row.mode === 'bridge' ? 'Rules' : 'Signed facts'}</button><button type="button" data-packet-step="2" aria-pressed="false">3 · Conclusions</button></div><p id="packet-step-text" role="status"></p><p class="caption">Connected branches correspond to the exact target proofs above. The moving marker explains reading order; it is not a neural attention trace.</p></figure>`;
}
function showCase() {
  stop(); observer.disconnect();
  const row = current();
  $('packet-review').hidden = !row;
  $('packet-undo').hidden = !undo;
  if (!row) { $('packet-case').innerHTML = '<h3>No matching packet</h3><p>Reset filters to inspect the authored cohort. Your notes remain available when you return to a case.</p>'; return; }
  const d = draft(), result = derivePacket(row, d.included), order = d.order === 'ba' ? [1,0] : [0,1];
  const full = d.included.every(Boolean), replay = selectedReplay(row,d.included,d.order);
  const rows = ['fragment','joined'].map(m => {
    const saved = replay[m];
    return `<tr><th scope="row">${m === 'joined' ? 'Joined selected order' : full ? 'Fragment maximum' : 'Included fragment maximum'}</th><td>${saved ? pct(saved.channels.positive.max) : 'Unscored subset'}</td><td>${saved ? pct(saved.channels.negative.max) : 'Unscored subset'}</td><td>${saved ? PROXY_LABELS[saved.state] : 'No matching saved context'}</td></tr>`;
  }).join('');
  $('packet-case').innerHTML = `<p class="caption">${esc(row.id)} · ${row.split === 'test' ? 'Held-out lexical family' : 'Development family'} · ${row.mode} · authored fixture</p>
  <h3 class="packet-claim">${esc(row.positive_claim)}</h3><p>Include or remove evidence. The restricted proof updates locally; the saved model outputs remain fixed.</p>
  <label>Reading order<select id="packet-order"><option value="ab">A then B</option><option value="ba">B then A</option></select></label>
  <div class="packet-strips">${order.map(i => `<section class="packet-strip ${d.included[i] ? '' : 'is-excluded'}" aria-label="Evidence block ${i ? 'B' : 'A'}"><label><input type="checkbox" data-packet-block="${i}" ${d.included[i] ? 'checked' : ''}>Include block ${i ? 'B' : 'A'}</label><p>${esc(row.blocks[i])}</p></section>`).join('')}</div>
  <div class="packet-proof"><p>Exact restricted-grammar derivation</p><strong>${LABELS[result.state]}</strong><ul><li>${esc(proofText(row,result,true))}</li><li>${esc(proofText(row,result,false))}</li></ul><p class="caption">Conflict retains both signs. An absent derivation means neither is proven by this grammar; it does not establish universal falsity.</p></div>
  ${motionMarkup(row,result,d.included)}<h3>Compare the saved model</h3><p class="caption">Scores are support proxies for the positive claim and its explicit negation, with strict threshold &gt;0.5. A low positive score is not refutation.</p>
  <div class="packet-table-scroll" role="region" tabindex="0" aria-label="Saved model scores, scroll horizontally"><table class="results-table"><caption>${full ? 'Registered full packet in the selected order' : 'Edited subset has no saved joined inference'}</caption><thead><tr><th scope="col">Method</th><th scope="col">Positive support</th><th scope="col">Negative-claim support</th><th scope="col">Proxy state</th></tr></thead><tbody>${rows}</tbody></table></div>
  <details><summary>Exact saved calls and primary order-maximum summary</summary><p>Full packet oracle: ${LABELS[row.gold]}. Registered fragment proxy: ${PROXY_LABELS[row.methods.fragment.state]}. Registered joined maximum across both orders: ${PROXY_LABELS[row.methods.joined.state]}. The experiment uses this maximum; the table above shows one selected order.</p>${['fragment','joined'].map(m => `<h4>${m === 'joined' ? 'Joined A+B / B+A' : 'Fragment A / B'}</h4>${['positive','negative'].map(p => `<p>${p === 'positive' ? 'Positive claim' : 'Explicit negative claim'}: ${esc(row[p + '_claim'])}</p><ol>${row.methods[m].channels[p].keys.map((key,i) => `<li>${pct(row.methods[m].channels[p].scores[i])} · call SHA256 <code>${key}</code></li>`).join('')}</ol>`).join('')}`).join('')}</details>
  <p class="packet-model-note">${full ? 'Saved inference only. The model did not recover any held-out conflict case in this diagnostic.' : 'You changed the evidence. The exact proof above uses your subset; full-packet model results do not apply to it.'}</p>`;
  $('packet-order').value = d.order;
  $('packet-disposition').value = d.disposition;
  $('packet-note').value = d.note;
  $('packet-remove').disabled = !reviews[selected];
  $('packet-undo').hidden = !undo;
  $('packet-save-status').textContent = reviews[selected] ? 'A saved review exists for this packet. Export includes your current edits.' : 'No saved review for this packet. Edits are kept in this session as you switch cases.';
  storageStatus(); step = 0; setStep(0); stop(); observer.observe($('packet-case').querySelector('.packet-motion'));
}
function setStep(value) {
  step = value;
  document.querySelectorAll('[data-packet-step]').forEach(b => b.setAttribute('aria-pressed', String(Number(b.dataset.packetStep) === value)));
  if ($('packet-step-text')) $('packet-step-text').textContent = ['1. Read the included literal facts. Missing blocks contribute no premises.', current()?.mode === 'bridge' ? '2. Apply only a rule whose positive antecedent has been derived. Keep negative conclusions separate.' : '2. Read the explicit target facts with their signs. Direct cases need no bridging rule.', '3. Inspect the positive and negative target proofs above; retain a conflict when both exist.'][value];
  const marker = document.querySelector('.packet-motion .proof-marker');
  if (marker) marker.style.transform = `translateX(${[0, 272, 552][value]}px)`;
}
function stop() {
  playing = false; animation?.cancel(); animation = null;
  if ($('packet-play')) {
    $('packet-play').disabled = reduced.matches || globallyPaused;
    $('packet-play').textContent = reduced.matches ? 'Reduced motion: use steps' : globallyPaused ? 'Motion paused globally: use steps' : step === 2 ? 'Replay explanation' : step ? 'Resume explanation' : 'Play explanation';
  }
}
async function play() {
  if (playing) {
    playing = false;
    animation?.pause();
    $('packet-play').textContent = 'Resume explanation';
    return;
  }
  if (reduced.matches || globallyPaused || !visible || document.hidden) return;
  if (animation?.playState === 'paused') {
    playing = true;
    animation.play();
    $('packet-play').textContent = 'Pause explanation';
    return;
  }
  if (getComputedStyle(document.querySelector('.packet-motion svg')).display === 'none') { $('packet-step-text').textContent = 'Use the numbered steps at this screen size.'; return; }
  if (step === 2) setStep(0);
  playing = true; $('packet-play').textContent = 'Pause explanation';
  while (playing && step < 2) {
    const marker = document.querySelector('.packet-motion .proof-marker');
    animation = marker.animate([{ transform:`translateX(${[0, 272, 552][step]}px)` }, { transform:`translateX(${[0, 272, 552][step + 1]}px)` }], { duration:2300, easing:'ease-in-out' });
    try { await animation.finished; } catch { return; }
    if (!playing) return;
    setStep(step + 1);
  }
  stop();
}
function download(kind) {
  const row = current(); if (!row) return;
  const packet = exportPacket(data,row,draft(),reviews);
  const blob = new Blob([kind === 'json' ? JSON.stringify(packet,null,2) + '\n' : packetMarkdown(packet)], { type:kind === 'json' ? 'application/json' : 'text/markdown' });
  const a = document.createElement('a'), url = URL.createObjectURL(blob);
  a.href = url; a.download = row.id + '-personal-review.' + (kind === 'json' ? 'json' : 'md'); a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  $('packet-save-status').textContent = 'Export prepared from your current evidence selection and note.';
}
async function load() {
  if (loading || data) return;
  loading = true; $('packet-status').textContent = 'Loading saved evidence packets…'; $('packet-app').setAttribute('aria-busy','true'); $('packet-retry').hidden = true;
  try {
    const response = await fetch('./packets.json', { cache:'no-cache' });
    if (!response.ok) throw new Error('The evidence file could not be loaded.');
    data = validateData(await response.json());
    try { reviews = parseReviews(localStorage.getItem(KEY),data); }
    catch { storageWritable = false; storageMessage = 'Stored reviews are unavailable or use another format. Existing stored data was left untouched. You can review and export in this session.'; }
    $('packet-status').textContent = '192 authored packets loaded. No model runs in this browser.';
    $('packet-controls').hidden = false; showList();
  } catch {
    data = undefined; $('packet-controls').hidden = true;
    $('packet-status').textContent = 'Saved evidence is unavailable or malformed. Review controls are disabled. Retry loading the unchanged file.';
    $('packet-retry').hidden = false;
  } finally { loading = false; $('packet-app').setAttribute('aria-busy','false'); }
}
document.addEventListener('toggle', e => { if (e.target.id === 'packet-depth') { if (e.target.open) load(); else stop(); } }, true);
document.addEventListener('change', e => {
  if (!data || !e.target.closest('#packet-app') || $('ui-content').isContentEditable) return;
  if (['packet-mode','packet-split','packet-filter'].includes(e.target.id)) showList();
  if (e.target.id === 'packet-select') { selected = e.target.value; showCase(); }
  if (e.target.id === 'packet-order') { draft().order = e.target.value; showCase(); $('packet-order').focus(); }
  if (e.target.matches('[data-packet-block]')) { const index = Number(e.target.dataset.packetBlock); draft().included[index] = e.target.checked; showCase(); document.querySelector(`[data-packet-block="${index}"]`)?.focus(); }
  if (e.target.id === 'packet-disposition') draft().disposition = e.target.value;
});
document.addEventListener('input', e => {
  if (!data || $('ui-content').isContentEditable) return;
  if (e.target.id === 'packet-search') showList();
  if (e.target.id === 'packet-note') draft().note = e.target.value;
});
document.addEventListener('submit', e => {
  if (e.target.id !== 'packet-review') return;
  e.preventDefault(); if ($('ui-content').isContentEditable) return; const row = current(); if (!row) return;
  const d = draft(); if (d.note.length > 2000) return;
  reviews[row.id] = { id:row.id, ...d, included:[...d.included], saved_utc:new Date().toISOString() };
  const saved = persist(); $('packet-remove').disabled = false;
  $('packet-save-status').textContent = saved ? 'Review saved locally for this exact packet.' : 'Review kept in this session. Export a copy to preserve it.';
  $('packet-count').textContent = `${filtered().length} matching packets · ${Object.keys(reviews).length} saved review${Object.keys(reviews).length === 1 ? '' : 's'}`;
});
document.addEventListener('click', e => {
  if (e.target.closest('#packet-retry')) load();
  if (!data || !e.target.closest('#packet-app') || $('ui-content').isContentEditable) return;
  const id = e.target.closest('button')?.id;
  if (id === 'packet-reset') { $('packet-search').value = ''; $('packet-mode').value = 'all'; $('packet-split').value = 'test'; $('packet-filter').value = 'all'; showList(); $('packet-search').focus(); }
  if (id === 'packet-remove' && reviews[selected]) { undo = reviews[selected]; delete reviews[selected]; persist(); showList(); $('packet-save-status').textContent = 'Saved review removed. Undo remains available; your current draft is retained.'; }
  if (id === 'packet-undo' && undo) { reviews[undo.id] = undo; undo = null; persist(); showList(); $('packet-save-status').textContent = 'Removed review restored.'; }
  if (id === 'packet-json') download('json'); if (id === 'packet-markdown') download('md');
  if (id === 'packet-play') play();
  const stage = e.target.closest('[data-packet-step]'); if (stage) { stop(); setStep(Number(stage.dataset.packetStep)); stop(); }
});
document.addEventListener('ui-motion-paused', e => { globallyPaused = e.detail; if (globallyPaused) stop(); });
document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); });
reduced.addEventListener('change', () => { stop(); });
document.addEventListener('ui-content-restored', () => { if (data) { $('packet-app').setAttribute('aria-busy','false'); $('packet-controls').hidden = false; showList(); } else if ($('packet-depth')?.open) load(); });
if ($('packet-depth')?.open) load();
