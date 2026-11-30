import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { derivePacket, parseReviews, exportPacket, packetMarkdown, selectedReplay } from './packet-model.mjs';
const cases = JSON.parse(readFileSync(new URL('../experiments/evidence-conflict-v2/cases.json', import.meta.url)));
const data = { rows: cases, cohort_sha256: 'a'.repeat(64), analysis_sha256: 'b'.repeat(64), registration_sha256: 'c'.repeat(64) };

test('all authored labels and all bridge premise removals follow literal evidence', () => {
  for (const row of cases) {
    assert.equal(derivePacket(row).state, row.gold);
    for (const included of [[false, false], [true, false], [false, true]]) {
      if (row.mode === 'bridge') assert.equal(derivePacket(row, included).state, 'neither');
    }
  }
});
test('conflict keeps signs separate and never explodes into an unrelated fact', () => {
  const row = { subject: 'Iris', target: 'cyclist', blocks: ['Iris is a chemist.', 'Every chemist is a cyclist. No chemist is a cyclist.'] };
  assert.equal(derivePacket(row).state, 'both');
  assert(!derivePacket(row).facts.some(f => f.fact[1] === 'painter'));
  assert.throws(() => derivePacket({ ...row, blocks: ['Perhaps Iris cycles.', ''] }));
});
test('stale, malformed and duplicate saved reviews are rejected', () => {
  const review = { id: cases[0].id, disposition: 'conflict', note: '<literal note>', included: [true, true], order: 'ab', saved_utc: '2026-11-30T00:00:00Z' };
  const value = { schema: 2, cohort_sha256: data.cohort_sha256, reviews: [review] };
  assert.equal(parseReviews(JSON.stringify(value), data)[review.id].note, '<literal note>');
  assert.throws(() => parseReviews(JSON.stringify({ ...value, cohort_sha256: 'stale' }), data));
  assert.throws(() => parseReviews(JSON.stringify({ ...value, reviews: [review, review] }), data));
  assert.throws(() => parseReviews('{bad', data));
});
test('subset exports distinguish exact local proof from unscored joined context', () => {
  const channels = { positive:{ keys:['p0','p1'],scores:[.1,.9] }, negative:{ keys:['n0','n1'],scores:[.8,.2] } };
  const row = { ...cases[0], methods: { fragment: { state: 'neither', channels }, joined: { state: 'both', channels } } };
  const packet = exportPacket(data, row, { included: [true, false], order: 'ba', disposition: 'other', note: 'Observed\n```\ntext' }, {});
  assert.match(packet.model_scope, /no saved joined/);
  assert.equal(packet.case.gold, row.gold);
  assert.match(packetMarkdown(packet), /Cohort SHA256: a{64}/);
  assert.match(packetMarkdown(packet), /Observed\n` ` `\ntext/);
});

test('subset replay uses only matching registered fragment calls', () => {
  const channels = { positive:{ keys:['pA','pB'],scores:[.1,.9] }, negative:{ keys:['nA','nB'],scores:[.8,.2] } };
  const row = { methods:{ fragment:{channels}, joined:{channels} } };
  assert.equal(selectedReplay(row,[true,false],'ab').fragment.state,'refuted-only');
  assert.equal(selectedReplay(row,[false,true],'ab').fragment.state,'supported-only');
  assert.equal(selectedReplay(row,[true,false],'ab').joined,null);
  assert.equal(selectedReplay(row,[true,true],'ba').joined.state,'supported-only');
  assert.deepEqual(selectedReplay(row,[false,false],'ab'),{fragment:null,joined:null});
});
