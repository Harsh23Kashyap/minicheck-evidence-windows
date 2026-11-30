import json
import pytest
from pathlib import Path
from oracle import derive, state, verify
from fixtures import generate, calls

HERE = Path(__file__).resolve().parent


def test_signed_closure_keeps_conflict_without_explosion():
    blocks = ['Iris is a chemist. Every chemist is a cyclist. No chemist is a cyclist.',
              'Every cyclist is a visitor.']
    assert state(blocks, 'Iris', 'cyclist') == 'both'
    assert state(blocks, 'Iris', 'visitor') == 'supported-only'
    assert state(blocks, 'Iris', 'painter') == 'neither'
    assert state(['Iris is not a chemist. Every chemist is a cyclist.'], 'Iris', 'cyclist') == 'neither'


def test_cycles_and_absent_premises_terminate():
    blocks = ['Every chemist is a cyclist. Every cyclist is a chemist.']
    assert derive(blocks) == {}
    assert len(derive(blocks + ['Iris is a chemist.'])) == 2


def test_unrecognized_text_is_rejected():
    with pytest.raises(ValueError):
        derive(['Iris might be a cyclist.'])


def test_cohort_is_exactly_reproducible_and_labels_are_parsed():
    rows = json.loads((HERE / 'cases.json').read_text())
    assert rows == generate()
    assert len(calls(rows)) == 1200
    assert verify(rows)['subset_checks'] == 768
    rows[0]['gold'] = 'wrong-label'
    with pytest.raises(AssertionError):
        verify(rows)
