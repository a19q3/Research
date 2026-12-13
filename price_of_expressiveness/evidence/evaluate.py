#!/usr/bin/env python3
"""Exhaustive finite checks and operation counts for the paper's models."""

import json
from dataclasses import dataclass, replace
from itertools import combinations, product

from maintenance import check_refresh, check_frontier, check_ownership
from paired import check_runtime
from versions import check_version_bounds


def rank_columns(columns, n):
    base = (1 << n) - 1
    rank = 0
    for column in columns:
        rank = rank * base + column - 1
    return rank


def unrank_columns(rank, n, m):
    base = (1 << n) - 1
    columns = []
    for _ in range(m):
        rank, digit = divmod(rank, base)
        columns.append(digit + 1)
    if rank:
        raise ValueError("Binding rank outside the support fibre")
    return tuple(reversed(columns))


def check_recovery():
    checked = 0
    for n, m in product(range(1, 5), range(4)):
        cardinality = ((1 << n) - 1) ** m
        codes = set()
        for columns in product(range(1, 1 << n), repeat=m):
            rank = rank_columns(columns, n)
            assert unrank_columns(rank, n, m) == columns
            codes.add(rank)
        assert codes == set(range(cardinality))
        checked += cardinality
    return checked


def discover_row(probe, advice, width, validators):
    row = advice
    for key in range(width, validators):
        row |= int(probe(key)) << key
    return row


def check_discovery():
    # The public all-ones row is constant and omitted from the free row tuple.
    free_rows, validators = 3, 4
    checked = 0
    for rows in product(range(1 << validators), repeat=free_rows):
        for stored_width in range(validators + 1):
            prefix_mask = (1 << stored_width) - 1
            advice = tuple(row & prefix_mask for row in rows)
            for row_id, row in enumerate(rows):
                probes = 0

                def probe(key):
                    nonlocal probes
                    probes += 1
                    return (row >> key) & 1

                recovered = discover_row(probe, advice[row_id], stored_width, validators)
                assert recovered == row
                assert free_rows * stored_width + free_rows * probes == free_rows * validators
                checked += 1
    return checked


@dataclass(frozen=True)
class State:
    values: tuple[int, int]
    columns: tuple[int, int]
    edge: bool


@dataclass(frozen=True)
class Manifest:
    values: tuple[int, int]
    support: tuple[int, ...]
    rank: int
    edge: bool

    @classmethod
    def encode(cls, state):
        support = tuple(index for index, mask in enumerate(state.columns) if mask)
        rank = rank_columns((state.columns[index] for index in support), len(state.values))
        return cls(state.values, support, rank, state.edge)

    def entries(self):
        columns = unrank_columns(self.rank, len(self.values), len(self.support))
        return tuple(zip(self.support, columns, strict=True))


def propose(state, action):
    operation, resource, argument, authorised = action
    if operation == "write":
        values = list(state.values)
        values[resource] = argument
        return replace(state, values=tuple(values)), (resource,)
    if not authorised:
        return None
    if operation == "settle":
        return replace(state, values=argument), (0, 1)
    if operation in ("attach", "detach"):
        columns = list(state.columns)
        mask = 1 << resource
        attached = bool(columns[argument] & mask)
        if attached == (operation == "attach"):
            return None
        columns[argument] ^= mask
        return replace(state, columns=tuple(columns)), (resource,)
    active = operation == "install"
    if state.edge == active:
        return None
    return replace(state, edge=active), (0, 1)


def native_plan(before, after, resources):
    plan = {
        (resource, rule)
        for resource in resources
        for rule in range(len(before.columns))
        if (before.columns[rule] | after.columns[rule]) & (1 << resource)
    }
    if before.edge or after.edge:
        plan.add((None, 2))
    return plan


def dispatcher_plan(before, after, resources):
    plan = set()
    for snapshot in (before, after):
        for rule_id, mask in snapshot.entries():
            for resource_id in resources:
                if (mask >> resource_id) & 1:
                    plan.add((resource_id, rule_id))
        if snapshot.edge:
            plan.add((None, 2))
    return plan


def admits(values, plan):
    for resource, rule in plan:
        if rule == 2 and sum(values) > 1:
            return False
        if rule == 0 and values[resource] > 1:
            return False
        if rule == 1 and values[resource] % 2:
            return False
    return True


def dispatch(before, after, resources, supplied):
    expected = dispatcher_plan(before, after, resources)
    return supplied == expected and admits(after.values, expected)


def check_dispatch():
    # A write represents an otherwise authorised application action. Changing
    # bindings or relations is an independent, authority-checked operation.
    actions = [("write", r, value, True) for r, value in product(range(2), range(3))]
    actions += list(product(("attach", "detach"), range(2), range(2), (False, True)))
    actions += list(product(("install", "retire"), (None,), (None,), (False, True)))
    actions += list(product(("settle",), (None,), product(range(3), repeat=2), (False, True)))
    checked = accepted = omission_checks = 0
    for values, columns, edge in product(product(range(3), repeat=2),
                                         product(range(4), repeat=2), (False, True)):
        before = State(values, columns, edge)
        if not admits(values, native_plan(before, before, (0, 1))):
            continue
        initial = Manifest.encode(before)
        for action in actions:
            proposed = propose(before, action)
            checked += 1
            if proposed is None:
                continue
            after, resources = proposed
            successor = Manifest.encode(after)
            native = native_plan(before, after, resources)
            virtual = dispatcher_plan(initial, successor, resources)
            assert native == virtual
            outcome = admits(after.values, native)
            assert dispatch(initial, successor, resources, virtual) == outcome
            accepted += int(outcome)
            if outcome:
                for obligation in native:
                    assert not dispatch(initial, successor, resources, native - {obligation})
                    omission_checks += 1
    return {"action_state_pairs": checked, "accepted": accepted, "omissions": omission_checks}


def count_compatible_spends(outputs):
    # Each proposal consumes its resource's original outpoint and creates a
    # fresh output. The snapshot is shared across all pairs.
    live = frozenset(outputs)
    compatible = 0
    for first, second in combinations(outputs, 2):
        first_successor = (live - {first}) | {"fresh"}
        compatible += int(second in first_successor)
    return compatible


def check_quotas():
    independent = {(x, y) for x, y in product(range(2), repeat=2)}
    quota = {(x, y) for x, y in independent if x + y <= 1}
    assert (1, 0) in quota and (0, 1) in quota and (1, 1) not in quota
    assert quota != set(product({x for x, _ in quota}, {y for _, y in quota}))


def check_update_visibility():
    cases = 0
    for endpoints in range(1, 13):
        for fanout in range(1, endpoints + 1):
            addresses = tuple(endpoint // fanout for endpoint in range(endpoints))
            before = {address: False for address in addresses}
            after = {address: True for address in addresses}
            writes = {address for address in before if before[address] != after[address]}
            assert len(writes) == (endpoints + fanout - 1) // fanout
            assert all(before[address] != after[address] for address in addresses)
            assert all(addresses.count(address) <= fanout for address in writes)
            cases += 1
    return cases


def check_certificate_scope():
    cases = 0
    for scopes in (2, 8, 32):
        initial = (0,) * scopes
        for edited, prepared in product(range(scopes), repeat=2):
            successor = tuple(version + int(index == edited)
                              for index, version in enumerate(initial))
            global_current = initial == successor
            local_current = initial[prepared] == successor[prepared]
            assert not global_current
            assert local_current == (edited != prepared)
            cases += 1
    return cases


def check_join_guard():
    domain = range(3)
    cases = 0
    for row_masks in product(range(8), repeat=3):
        incidence = {(x, y) for x, y in product(domain, repeat=2) if row_masks[x] & (1 << y)}
        for selection, active in product(range(8), repeat=2):
            selected = {x for x in domain if selection & (1 << x)}
            activated = {y for y in domain if active & (1 << y)}
            explicit = any(x in selected and y in activated for x, y in incidence)
            indexed = any(row_masks[x] & active for x in selected)
            assert explicit == indexed
            cases += 1
    return cases


def operation_counts():
    for validators in (8, 32, 128):
        columns = tuple(1 + (2 if index == 0 else 0) for index in range(validators))
        index = tuple(tuple(key for key, mask in enumerate(columns) if mask & (1 << row))
                      for row in range(4))
        row_id = 1
        row = index[row_id]
        assert row == (0,)
        for stored_width in (0, validators // 2, validators):
            probes = 0

            def probe(key):
                nonlocal probes
                probes += 1
                return bool(columns[key] & (1 << row_id))

            advice = sum(1 << key for key in row if key < stored_width)
            discovered = discover_row(probe, advice, stored_width, validators)
            assert tuple(key for key in range(validators) if discovered & (1 << key)) == row
            yield {
                "validators": validators,
                "row_degree": len(row),
                "advice_bits": 3 * stored_width,
                "point_probes": probes,
                "indexed_items": 1 + len(row),
            }


def main():
    if not __debug__:
        raise SystemExit("The finite checks require Python assertions. Run without -O.")
    check_quotas()
    pair_counts = []
    for resources in (2, 8, 32):
        split = count_compatible_spends(tuple(range(resources)))
        packed = count_compatible_spends((0,) * resources)
        assert split == resources * (resources - 1) // 2 and packed == 0
        pair_counts.append({"resources": resources, "split": split, "packed": packed})
    print(json.dumps({
        "binding_matrices": check_recovery(),
        "row_queries": check_discovery(),
        "advice_state_edit_triples": check_refresh(),
        "weighted_layouts": check_frontier(),
        "ownership": check_ownership(),
        "dispatch": check_dispatch(),
        "update_visibility_layouts": check_update_visibility(),
        "certificate_scope_cases": check_certificate_scope(),
        "versions": check_version_bounds(),
        "runtime": check_runtime(),
        "dynamic_guard_snapshots": check_join_guard(),
        "discovery_counts": list(operation_counts()),
        "independent_spend_pairs": pair_counts,
    }, indent=2))


if __name__ == "__main__":
    main()
