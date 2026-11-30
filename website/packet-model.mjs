export const STATES = ['supported-only', 'refuted-only', 'both', 'neither'];
export const LABELS = { 'supported-only': 'Support only', 'refuted-only': 'Explicit negative support only', both: 'Support and conflict', neither: 'Neither derived' };
export const PROXY_LABELS = { 'supported-only':'Positive channel only', 'refuted-only':'Negative channel only', both:'Both channels above threshold', neither:'Neither channel above threshold' };

export function derivePacket(row, included = [true, true]) {
  const facts = new Map(), rules = [];
  row.blocks.forEach((block, blockIndex) => {
    if (!included[blockIndex]) return;
    for (const text of block.split('.').map(s => s.trim()).filter(Boolean)) {
      let m = /^([A-Z][a-z]+) is (not )?a ([a-z]+)$/.exec(text);
      if (m) {
        const fact = [m[1], m[3], !m[2]], key = JSON.stringify(fact);
        facts.set(key, { fact, sentence: text + '.', block: blockIndex, premises: [] });
      } else {
        m = /^(Every|No) ([a-z]+) is a ([a-z]+)$/.exec(text);
        if (!m) throw new Error('Evidence is outside the restricted grammar.');
        rules.push({ source: m[2], target: m[3], positive: m[1] === 'Every', sentence: text + '.', block: blockIndex });
      }
    }
  });
  let changed = true;
  while (changed) {
    changed = false;
    for (const premise of [...facts.values()]) {
      if (!premise.fact[2]) continue;
      for (const rule of rules) {
        if (premise.fact[1] !== rule.source) continue;
        const fact = [premise.fact[0], rule.target, rule.positive], key = JSON.stringify(fact);
        if (facts.has(key)) continue;
        facts.set(key, { fact, sentence: rule.sentence, block: rule.block, premises: [JSON.stringify(premise.fact)] });
        changed = true;
      }
    }
  }
  const positive = facts.get(JSON.stringify([row.subject, row.target, true]));
  const negative = facts.get(JSON.stringify([row.subject, row.target, false]));
  const state = positive ? negative ? 'both' : 'supported-only' : negative ? 'refuted-only' : 'neither';
  return { state, positive: positive || null, negative: negative || null, facts: [...facts.values()] };
}

export function validateData(data) {
  if (data?.schema !== 2 || !/^[a-f0-9]{64}$/.test(data.cohort_sha256 || '') || data.rows?.length !== 192) throw new Error('The saved evidence packet is incomplete.');
  const ids = new Set();
  for (const row of data.rows) {
    if (typeof row.id !== 'string' || ids.has(row.id) || row.blocks?.length !== 2 || !row.blocks.every(b => typeof b === 'string') || !STATES.includes(row.gold)) throw new Error('Invalid evidence case.');
    ids.add(row.id);
    if (derivePacket(row).state !== row.gold) throw new Error('Evidence and gold state disagree.');
    for (const method of ['fragment', 'joined']) {
      if (!STATES.includes(row.methods?.[method]?.state)) throw new Error('Missing saved model state.');
      for (const polarity of ['positive', 'negative']) {
        const c = row.methods[method].channels?.[polarity];
        if (c?.scores?.length !== 2 || c.keys?.length !== 2 || !c.scores.every(v => Number.isFinite(v) && v >= 0 && v <= 1) || c.max !== Math.max(...c.scores)) throw new Error('Invalid saved scores.');
      }
    }
  }
  return data;
}

export function parseReviews(text, data) {
  if (!text) return Object.create(null);
  const saved = JSON.parse(text);
  if (saved?.schema !== 2 || saved.cohort_sha256 !== data.cohort_sha256 || !Array.isArray(saved.reviews) || saved.reviews.length > 192) throw new Error('Stored reviews use another cohort or format.');
  const ids = new Set(data.rows.map(r => r.id)), result = Object.create(null);
  for (const r of saved.reviews) {
    if (!ids.has(r.id) || result[r.id] || !['accept', 'conflict', 'insufficient', 'other'].includes(r.disposition) || typeof r.note !== 'string' || r.note.length > 2000 || r.included?.length !== 2 || !r.included.every(v => typeof v === 'boolean') || !['ab', 'ba'].includes(r.order) || typeof r.saved_utc !== 'string' || !Number.isFinite(Date.parse(r.saved_utc))) throw new Error('Stored review is malformed.');
    result[r.id] = r;
  }
  return result;
}

export function selectedReplay(row, included, order) {
  const result = {};
  for (const method of ['fragment', 'joined']) {
    const indexes = method === 'fragment' ? [0, 1].filter(i => included[i]) : included.every(Boolean) ? [order === 'ba' ? 1 : 0] : [];
    if (!indexes.length) { result[method] = null; continue; }
    const channels = {};
    for (const polarity of ['positive', 'negative']) {
      const original = row.methods[method].channels[polarity];
      channels[polarity] = { keys:indexes.map(i => original.keys[i]), scores:indexes.map(i => original.scores[i]), max:Math.max(...indexes.map(i => original.scores[i])) };
    }
    const positive = channels.positive.max > .5, negative = channels.negative.max > .5;
    result[method] = { channels, state:positive ? negative ? 'both' : 'supported-only' : negative ? 'refuted-only' : 'neither' };
  }
  return result;
}

export function exportPacket(data, row, draft, reviews) {
  const proof = derivePacket(row, draft.included);
  return { schema: 2, kind: 'personal-evidence-review', cohort_sha256: data.cohort_sha256,
    analysis_sha256: data.analysis_sha256, registration_sha256: data.registration_sha256,
    case: row, selected: { included: draft.included, order: draft.order }, proof,
    selected_saved_replay: selectedReplay(row, draft.included, draft.order),
    model_scope: draft.included.every(Boolean) ? 'Saved registered full-packet inference; no browser model run.' : 'Edited subset: no saved joined model inference for this context. Registered per-block calls are separate.',
    personal_review: { disposition: draft.disposition, note: draft.note, saved: Boolean(reviews[row.id]) },
    limits: 'Authored restricted grammar. A negative-claim score is a proxy. Personal review changes no experimental label. Human utility unmeasured.' };
}

export function packetMarkdown(packet) {
  const r = packet.case;
  const note = packet.personal_review.note.replace(/\r/g, '');
  return [`# Personal evidence review: ${r.id}`, '', `Claim: ${r.positive_claim}`, `Exact restricted proof: ${LABELS[packet.proof.state]}`, '',
    ...[...(packet.selected.order === 'ba' ? [1, 0] : [0, 1])].map(i => `Block ${i ? 'B' : 'A'} (${packet.selected.included[i] ? 'included' : 'excluded'}): ${r.blocks[i]}`), '',
    `Saved fragment proxy: ${PROXY_LABELS[r.methods.fragment.state]}`, `Saved full joined maximum proxy: ${PROXY_LABELS[r.methods.joined.state]}`, packet.model_scope, '',
    `Personal disposition: ${packet.personal_review.disposition}`, 'Personal note (verbatim):', '```text', note.replace(/```/g, '` ` `'), '```', '',
    `Cohort SHA256: ${packet.cohort_sha256}`, `Analysis SHA256: ${packet.analysis_sha256}`, `Registration SHA256: ${packet.registration_sha256}`, '', packet.limits, ''].join('\n');
}
