"""Finite checks for equality certificates. Only the figure renderer needs Matplotlib."""
from math import comb


def partition_sizes(n, g):
    a, t = divmod(n, g)
    return (a + 1,) * t + (a,) * (g - t)


def spurious_total(sizes):
    """Unrelated invalidations summed over one point edit at each endpoint."""
    return sum(s * (s - 1) for s in sizes)


def partitions(n, largest):
    if n == 0:
        yield ()
    for first in range(min(n, largest), 0, -1):
        for rest in partitions(n - first, first):
            yield (first,) + rest


def check_partitions():
    count = 0
    for n in range(1, 13):
        for sizes in partitions(n, n):
            count += 1
            pin = [group for group, size in enumerate(sizes) for _ in range(size)]
            stale = sum(pin[i] == pin[j] for i in range(n) for j in range(n) if i != j)
            assert stale == spurious_total(sizes)
            g = len(sizes)
            low = spurious_total(partition_sizes(n, g))
            high = spurious_total((n - g + 1,) + (1,) * (g - 1))
            assert low <= stale <= high
            assert (stale == low) == (max(sizes) - min(sizes) <= 1)
    return count


def sum_choose(n, k):
    return sum(comb(n, i) for i in range(min(n, k) + 1))


def min_pins(n, u, h=0):
    """Necessary pins per endpoint from counting write sets and reader incidences.

    Use the count over all scopes, and the best count on any constant-size layer.
    M is the smallest number of distinct nonempty reader sets passing both tests.
    """
    assert 1 <= u <= n and 0 <= h <= n

    def ceil_div(a, b):
        return (a + b - 1) // b

    target = ceil_div(1 << n, sum_choose(n, h))
    for k in range(1, n + 1):
        # The empty write set cannot serve a nonempty target.
        target = max(target, 1 + ceil_div(comb(n, k), comb(min(n, k + h), k)))
    lo, hi = 0, (1 << n) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if sum_choose(mid, u) >= target:
            hi = mid
        else:
            lo = mid + 1
    remaining = lo
    incidences = 0
    for d in range(1, n + 1):
        take = min(remaining, comb(n, d))
        incidences += d * take
        remaining -= take
        if not remaining:
            break
    return ceil_div(incidences, n)


def block_pins(n, u):
    return 1 << ((n + u - 1) // u - 1)


def check_version_bounds():
    # An address is represented by a bitmask of all its readers.
    checks = 0
    for n in range(1, 11):
        full = (1 << n) - 1
        for u in range(1, n + 1):
            groups = []
            offset = 0
            for size in partition_sizes(n, u):
                groups.append(((1 << size) - 1) << offset)
                offset += size
            addresses = {a for a in range(1, full + 1) if any(a & g == a for g in groups)}
            reads = [{a for a in addresses if a & (1 << i)} for i in range(n)]
            assert max(map(len, reads)) == block_pins(n, u)
            assert min_pins(n, u) <= block_pins(n, u)
            for target in range(full + 1):
                writes = {target & g for g in groups} - {0}
                assert writes <= addresses and len(writes) <= u
                stale = sum(1 << i for i, pins in enumerate(reads) if pins & writes)
                assert stale == target
                checks += 1
    # Enumerate every distinct-reader family on at most four endpoints, including
    # overlapping covers, and charge the least possible excess under each budget.
    families = 0
    for n in range(1, 5):
        full = (1 << n) - 1
        bounds = {(u, h): min_pins(n, u, h) for u in range(1, n + 1) for h in range(n + 1)}
        for mask in range(1 << full):
            family = [a for a in range(1, full + 1) if mask & (1 << (a - 1))]
            families += 1
            pins = max(sum((a >> i) & 1 for a in family) for i in range(n))
            unions = {0}
            for u in range(1, n + 1):
                unions |= {a | b for a in family for b in unions}
                if full not in unions:
                    continue
                h = max(min((t ^ s).bit_count() for t in unions if s & t == s)
                        for s in range(full + 1))
                assert pins >= bounds[u, h]
    return {'partition_profiles': check_partitions(), 'block_scope_cases': checks,
            'reader_families': families,
            'bounds_64': {u: {'lower': min_pins(64, u), 'lower_h4': min_pins(64, u, 4),
                              'upper': block_pins(64, u)} for u in (1, 2, 4, 8, 16, 32, 64)}}
