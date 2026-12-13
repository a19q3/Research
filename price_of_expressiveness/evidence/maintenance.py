"""Exhaustive tests of exact row discovery under single-incidence edits."""

from functools import lru_cache
from itertools import product


@lru_cache(maxsize=None)
def optimal_tree(states: tuple[int, ...], width: int):
    """Identify one of the bit strings using a minimum worst-case depth tree."""
    if len(states) == 1:
        return 0, states[0]
    choices = []
    for j in range(width):
        low = tuple(x for x in states if not (x >> j) & 1)
        high = tuple(x for x in states if (x >> j) & 1)
        if low and high:
            dl, left = optimal_tree(low, width)
            dr, right = optimal_tree(high, width)
            choices.append((1 + max(dl, dr), (j, left, right)))
    return min(choices, key=lambda item: item[0])


def read(tree, state):
    probes = set()
    while isinstance(tree, tuple):
        key, left, right = tree
        probes.add(key)
        tree = right if (state >> key) & 1 else left
    return tree, probes


def check_refresh():
    # One free row, three rules. A public all-ones row keeps support fixed.
    # Every map of these eight rows into a single bit, including constants.
    states = tuple(range(8))
    cases = tight = 0
    for encoding in range(256):
        def advice(row):
            return (encoding >> row) & 1
        trees = {b: optimal_tree(tuple(x for x in states if advice(x) == b), 3)
                 for b in set(map(advice, states))}
        k = max(depth for depth, _ in trees.values())
        assert 1 + k >= 3
        for x in states:
            decoded, keys = read(trees[advice(x)][1], x)
            assert decoded == x and len(keys) <= k
            changed = 0
            for j in range(3):
                y = x ^ (1 << j)
                refreshed = advice(x) != advice(y)
                assert j in keys or refreshed
                assert read(trees[advice(y)][1], y)[0] == y
                changed += int(refreshed)
                cases += 1
            assert changed >= 3 - len(keys) >= 3 - k
            tight += (k == 2 and changed == 1)
    assert cases == 6144 and tight > 0
    return cases


def check_frontier():
    # All subsets of at most two cached entries for one free four-bit row.
    # Each period uses Q lookups and 16 edits. A changed cache costs one unit.
    frequency = (1, 3, 5, 7)
    costs = {}
    cases = 0
    for mask in range(16):
        if mask.bit_count() > 2:
            continue
        probes = 4 - mask.bit_count()
        changes = sum(f for j, f in enumerate(frequency) if mask >> j & 1)
        for x in range(16):
            cached = x & mask
            assert cached | (x & ~mask) == x
            for j in range(4):
                y = x ^ (1 << j)
                after = cached ^ ((1 << j) & mask)
                assert after == y & mask
                assert (cached != after) == bool(mask >> j & 1)
                assert after | (y & ~mask) == y
                cases += 1
        costs[mask] = (probes, changes)
    minima = {}
    for queries in (2, 4):
        ranked = sorted((queries * k + r, cache) for cache, (k, r) in costs.items())
        assert ranked[0][0] < ranked[1][0]
        minima[queries] = ranked[0]
    assert cases == 704 and minima == {2: (7, 1), 4: (12, 3)}
    return {"layout_state_edit_triples": cases, "optimal_cost_mask": minima}


def check_ownership():
    # One resource, three principals, and a persistent policy bit.
    # An active rule forbids transfers to principal 2. It survives replacement.
    total = accepted = 0
    for owner, signer, recipient, active in product(range(3), range(3), range(3), (False, True)):
        legal = signer == owner and recipient != owner and not (active and recipient == 2)
        expected = (recipient if legal else owner, active)
        for packed in (False, True):
            # Inline policy versus a separately referenced rule for this resource.
            live = {0: (owner, active if packed else None)}
            references = {} if packed else {2: active}
            held, policy = live[0]
            test_rule = policy if packed else references[2]
            ok = signer == held and recipient != held and (not test_rule or recipient != 2)
            if ok:
                del live[0]
                live[1] = (recipient, policy)
            current, attached = live[int(ok)]
            assert (current, attached if packed else references[2]) == expected
            assert ok == legal and len(live) == 1
        total += 1
        accepted += int(legal)
    assert (total, accepted) == (54, 10)
    return {"paired_cases": total, "accepted": accepted}
