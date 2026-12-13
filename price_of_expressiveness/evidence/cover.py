"""Construct and verify a deterministic radius-one downward cover."""
from heapq import heapify, heappop, heappush


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit
        mask ^= bit


def radius_one(width):
    """Greedy set cover with ties broken by the numerical centre."""
    count = 1 << width
    full = count - 1
    covering = [-1] * count
    covering[0] = 0  # No write serves an empty intersection.
    gains = [mask.bit_count() + 1 - (mask.bit_count() <= 1)
             for mask in range(count)]
    heap = [(-gains[mask], mask) for mask in range(1, count)]
    heapify(heap)
    centres = []
    left = count - 1
    while left:
        score, centre = heappop(heap)
        if -score != gains[centre]:
            continue
        assert score < 0
        centres.append(centre)
        for target in (centre, *(centre ^ bit for bit in bits(centre))):
            if covering[target] != -1:
                continue
            covering[target] = centre
            left -= 1
            for other in (target, *(target | bit for bit in bits(full ^ target))):
                gains[other] -= 1
                if gains[other] and other:
                    heappush(heap, (-gains[other], other))
    assert len(centres) == len(set(centres))
    assert all(target & centre == target and (centre ^ target).bit_count() <= 1
               for target, centre in enumerate(covering))
    degree = [sum(bool(centre & (1 << i)) for centre in centres)
              for i in range(width)]
    return centres, covering, degree


if __name__ == '__main__':
    centres, _, degree = radius_one(16)
    print(f'width 16: {len(centres)} addresses, {max(degree)} checks per endpoint')
