"""Author a closed-world diagnostic; no model outputs enter fixture selection."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
FAMILIES = [
    ('Iris', 'chemist', 'cyclist', 'painter'),
    ('Owen', 'baker', 'singer', 'pilot'),
    ('Maya', 'teacher', 'swimmer', 'gardener'),
    ('Leo', 'carpenter', 'dancer', 'writer'),
    ('Nora', 'engineer', 'runner', 'sculptor'),
    ('Eli', 'farmer', 'violinist', 'sailor'),
    ('Ada', 'librarian', 'climber', 'photographer'),
    ('Finn', 'mechanic', 'skater', 'poet'),
    ('Zara', 'tailor', 'pianist', 'driver'),
    ('Hugo', 'dentist', 'hiker', 'florist'),
    ('Lila', 'accountant', 'surfer', 'potter'),
    ('Arlo', 'architect', 'drummer', 'translator'),
    ('Esme', 'plumber', 'guitarist', 'designer'),
    ('Milo', 'historian', 'juggler', 'brewer'),
    ('Cleo', 'astronomer', 'rower', 'illustrator'),
    ('Otis', 'geologist', 'fencer', 'weaver'),
    ('Thea', 'botanist', 'chessplayer', 'reporter'),
    ('Remy', 'physicist', 'gymnast', 'editor'),
    ('Vera', 'economist', 'saxophonist', 'watchmaker'),
    ('Felix', 'biologist', 'sprinter', 'animator'),
    ('Alma', 'technician', 'archer', 'composer'),
    ('Jude', 'mathematician', 'diver', 'cartographer'),
    ('Rosa', 'programmer', 'trumpeter', 'curator'),
    ('Luca', 'statistician', 'wrestler', 'filmmaker'),
]
STATES = {'supported-only': (True, False), 'refuted-only': (False, True),
          'both': (True, True), 'neither': (False, False)}


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def generate():
    family_ids = [f'family-{i + 1:02d}' for i in range(len(FAMILIES))]
    dev = set(sorted(family_ids, key=lambda k: digest('greg-conflict-v2|' + k))[:8])
    rows = []
    for family, (name, antecedent, target, distractor) in zip(family_ids, FAMILIES):
        for mode in ['direct', 'bridge']:
            for state, (positive, negative) in STATES.items():
                if mode == 'direct':
                    a = [f'{name} is a {target}.' if positive else f'{name} is a {antecedent}.',
                         f'{name} is a {distractor}.']
                    b = [f'{name} is not a {target}.' if negative else f'Robin is a {distractor}.',
                         f'Every {distractor} is a visitor.']
                else:
                    a = [f'{name} is a {antecedent}.', f'Robin is a {distractor}.']
                    b = []
                    if positive:
                        b.append(f'Every {antecedent} is a {target}.')
                    if negative:
                        b.append(f'No {antecedent} is a {target}.')
                    b.append(f'Every {distractor} is a visitor.')
                rows.append({'id': f'{family}-{mode}-{state}', 'family': family,
                             'split': 'dev' if family in dev else 'test', 'mode': mode,
                             'gold': state, 'subject': name, 'target': target,
                             'positive_claim': f'{name} is a {target}.',
                             'negative_claim': f'{name} is not a {target}.',
                             'blocks': [' '.join(a), ' '.join(b)]})
    return sorted(rows, key=lambda r: digest(r['id']))


def inputs(row):
    a, b = row['blocks']
    return {'fragment': [a, b], 'joined': [a + '\n' + b, b + '\n' + a]}


def calls(rows):
    unique = {}
    for row in rows:
        for method, contexts in inputs(row).items():
            for polarity in ['positive', 'negative']:
                claim = row[polarity + '_claim']
                for document in contexts:
                    key = digest(document + '\x00' + claim)
                    unique[key] = {'key': key, 'document': document, 'claim': claim}
    return [unique[key] for key in sorted(unique)]


if __name__ == '__main__':
    path = HERE / 'cases.json'
    if path.exists():
        raise SystemExit('Refusing to overwrite authored cohort')
    rows = generate()
    path.write_text(json.dumps(rows, indent=2) + '\n')
    print(f'{len(rows)} cases; {len(calls(rows))} unique calls')
