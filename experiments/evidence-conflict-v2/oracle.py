"""Parse restricted text and derive signed facts independently of declared labels."""
import itertools
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def parse(blocks):
    facts, rules = set(), set()
    for block in blocks:
        for sentence in block.split('.'):
            sentence = sentence.strip()
            if not sentence:
                continue
            fact = re.fullmatch(r'([A-Z][a-z]+) is (not )?a ([a-z]+)', sentence)
            if fact:
                facts.add((fact[1], fact[3], fact[2] is None))
                continue
            rule = re.fullmatch(r'(Every|No) ([a-z]+) is a ([a-z]+)', sentence)
            if not rule:
                raise ValueError(f'Outside restricted grammar: {sentence}')
            rules.add((rule[2], rule[3], rule[1] == 'Every'))
    return facts, rules


def derive(blocks):
    facts, rules = parse(blocks)
    proofs = {f: {'kind': 'fact', 'premises': []} for f in facts}
    while True:
        new = {}
        for subject, predicate, positive in sorted(proofs):
            if not positive:
                continue
            for source, target, sign in sorted(rules):
                conclusion = (subject, target, sign)
                if source == predicate and conclusion not in proofs:
                    new[conclusion] = {'kind': 'rule', 'premises': [[subject, source, True]],
                                       'rule': [source, target, sign]}
        if not new:
            return proofs
        proofs.update(new)


def state(blocks, subject, target):
    facts = derive(blocks)
    positive = (subject, target, True) in facts
    negative = (subject, target, False) in facts
    return {(True, False): 'supported-only', (False, True): 'refuted-only',
            (True, True): 'both', (False, False): 'neither'}[positive, negative]


def verify(rows):
    assert len(rows) == 192 and len({r['id'] for r in rows}) == 192
    dev = {r['family'] for r in rows if r['split'] == 'dev'}
    test = {r['family'] for r in rows if r['split'] == 'test'}
    assert len(dev) == 8 and len(test) == 16 and not dev & test
    assert Counter(r['split'] for r in rows) == {'dev': 64, 'test': 128}
    for split, mode in itertools.product(['dev', 'test'], ['direct', 'bridge']):
        counts = Counter(r['gold'] for r in rows if r['split'] == split and r['mode'] == mode)
        assert len(counts) == 4 and len(set(counts.values())) == 1
    for r in rows:
        assert state(r['blocks'], r['subject'], r['target']) == r['gold'], r['id']
        for mask in range(4):
            subset = [b for i, b in enumerate(r['blocks']) if mask & (1 << i)]
            closure = derive(subset)
            assert ('Robin', r['target'], True) not in closure
            assert ('Robin', r['target'], False) not in closure
            if r['mode'] == 'bridge' and mask != 3:
                assert state(subset, r['subject'], r['target']) == 'neither'
        assert (r['subject'], 'unrelated', True) not in derive(r['blocks'])
    return {'cases': len(rows), 'dev_families': len(dev), 'test_families': len(test),
            'subset_checks': 4 * len(rows), 'labels_independently_parsed': True}


if __name__ == '__main__':
    print(json.dumps(verify(json.loads((HERE / 'cases.json').read_text())), indent=2))
