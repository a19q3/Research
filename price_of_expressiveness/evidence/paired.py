"""Paired accounting from the two archived VM fixture reports."""
import json
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent


def accepted_pairs():
    cases = json.loads((HERE / 'fungible-conformance.json').read_text())['cases']
    pairs = {}
    for row in cases:
        if not row['accepted']:
            continue
        # At higher requested widths issuance still instantiates just one group.
        if row['requested_width'] != row['groups']:
            assert row['case'] == 'issue' and row['groups'] == 1
            continue
        key = row['case'], row['groups']
        assert key not in pairs
        pairs[key] = row['ckb_inline_cycles'], row['ckb_shared_cycles']
    assert len(cases) == 78 and sum(c['accepted'] for c in cases) == 45
    assert len(pairs) == 41
    return pairs


def paired_deltas():
    return {k: shared - inline for k, (inline, shared) in accepted_pairs().items()}


def threshold(deltas, groups):
    attach, split = deltas['attach', groups], deltas['split', groups]
    assert split < 0 < attach
    return Fraction(attach, attach - split)


def check_runtime():
    deltas = paired_deltas()
    vec = json.loads((HERE / 'fungible-vector-conformance.json').read_text())
    mismatches = [r for r in vec if r['native_accepted'] != r['ckb_accepted']]
    assert len(vec) == 13 and len(mismatches) == 2
    assert all(r['zero_component'] and r['native_accepted'] for r in mismatches)
    by_width = {}
    for width in (1, 2, 4, 8, 16):
        group = {name: diff for (name, g), diff in deltas.items() if g == width}
        by_width[width] = {'cases': len(group), 'shared_cheaper': sum(d < 0 for d in group.values()),
                           'attach': group['attach'], 'split': group['split']}
        if group['split'] < 0:
            by_width[width]['break_even_split_share'] = str(threshold(deltas, width))
    return {'paired_by_actual_groups': by_width,
            'dual_asset_disagreements': [r['case'] for r in mismatches]}
