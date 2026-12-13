"""Deterministic certificate replay for one-shot installs and revisions.

Requires OpenSSL with Ed25519 support. All derived keys are test keys.
The root is assumed to come from an authenticated commit snapshot.
"""
import argparse
import hashlib
import json
import random
import subprocess
import tempfile
from pathlib import Path

from cover import bits, radius_one


def digest(value):
    return hashlib.sha256(value).digest()


def encode(value):
    return value.to_bytes(8, 'big')


def merkle(rows):
    leaves = [digest(b'L' + encode(i) + row) for i, row in enumerate(rows)]
    levels = [leaves]
    while len(levels[-1]) > 1:
        children = levels[-1]
        levels.append([digest(b'N' + a + b) for a, b in zip(children[::2], children[1::2])])
    return levels


def witness(tree, rows, i):
    return rows[i] + b''.join(level[(i >> depth) ^ 1]
                              for depth, level in enumerate(tree[:-1]))


def verify_witness(root, data, i, depth):
    if len(data) != 8 + 32 * depth:
        return False
    node = digest(b'L' + encode(i) + data[:8])
    for start in range(8, len(data), 32):
        sibling = data[start:start + 32]
        node = digest(b'N' + (sibling + node if i & 1 else node + sibling))
        i >>= 1
    return node == root


class SigningFixture:
    """Invoke the installed Ed25519 implementation on disposable fixtures."""
    def __init__(self, directory):
        self.key = directory / 'key.der'
        self.pub = directory / 'pub.der'
        self.msg = directory / 'message'
        self.sig = directory / 'signature'
        self.count = 0

    def openssl(self, *args):
        return subprocess.run(['openssl', *map(str, args)], capture_output=True, check=True).stdout

    def use_key(self, owner):
        seed = digest(b'paper experiment only' + encode(owner))
        self.key.write_bytes(bytes.fromhex('302e020100300506032b657004220420') + seed)
        self.pub.write_bytes(self.openssl('pkey', '-inform', 'DER', '-in', self.key,
                                          '-pubout', '-outform', 'DER'))

    def sign(self, payload):
        self.count += 1
        self.msg.write_bytes(payload)
        return self.openssl('pkeyutl', '-sign', '-rawin', '-inkey', self.key,
                            '-keyform', 'DER', '-in', self.msg)

    def verify(self, payload, signature):
        self.msg.write_bytes(payload)
        self.sig.write_bytes(signature)
        result = subprocess.run(['openssl', 'pkeyutl', '-verify', '-rawin', '-pubin',
                                 '-inkey', self.pub, '-keyform', 'DER', '-in', self.msg,
                                 '-sigfile', self.sig], capture_output=True)
        return result.returncode == 0


def intents(n, signer):
    result = []
    for i in range(n):
        signer.use_key(i)
        # Unique input consumed and unique output created, both part of the intent.
        intent = b'paper transfer v1' + encode(n) + encode(i) + encode(i + n)
        signed = signer.sign(intent)
        assert len(signed) == 64 and signer.verify(intent, signed)
        result.append((intent, signed))
    return result


def dyadic_cover(width, scope, start=0):
    universe = ((1 << width) - 1) << start
    target = scope & universe
    if not target:
        return []
    if target == universe:
        return [universe]
    half = width // 2
    return dyadic_cover(half, scope, start) + dyadic_cover(half, scope, start + half)


def mask(indices):
    return sum(1 << i for i in indices)


def workload(n):
    rng = random.Random(20261213 + n)
    return {
        'point': 1 << (n // 2 - 1),
        'cluster': (1 << (n // 8)) - 1,
        'striped': mask(range(0, n, 2)),
        'uniform': mask(rng.sample(range(n), n // 8)),
        'all': (1 << n) - 1,
    }


def plans(n):
    full = (1 << n) - 1
    groups = [((1 << (n // 4)) - 1) << start for start in range(0, n, n // 4)]
    layouts = {
        'global': (1, 1, lambda scope: [full] if scope else []),
        'endpoint': (n, 1, lambda scope: list(bits(scope))),
        'four_groups': (4, 1, lambda scope: [g for g in groups if g & scope]),
        'hierarchy': (2 * n - 1, n.bit_length(), lambda scope: dyadic_cover(n, scope)),
    }
    if n == 64:
        centres, cover, degrees = radius_one(16)
        def select(scope, table=cover):
            return [item << start for start in (0, 16, 32, 48)
                    if (item := table[(scope >> start) & 0xffff])]
        layouts['radius_one_per_block'] = (len(centres) * 4, max(degrees), select)
    return layouts


def equality_replay(n, scope, writes, addresses, checks):
    stale = 0
    for readers in writes:
        stale |= readers
    assert stale & scope == scope
    return {
        'writes': len(writes), 'false_invalidations': (stale ^ scope).bit_count(),
        'bound_resignatures': stale.bit_count(), 'address_bytes': 8 * addresses,
        'max_equality_checks': checks,
    }


def refresh_replay(n, scope, signed_intents, signer, binding_samples):
    # The single possible rule per row is either absent (0) or at revision 1 or 2.
    history = [[encode(0)] * n] + [
        [encode(revision if (scope >> i) & 1 else 0) for i in range(n)]
        for revision in (1, 2)]
    trees = [merkle(rows) for rows in history]
    depth = n.bit_length() - 1
    proofs = [[witness(tree, rows, i) for i in range(n)]
              for tree, rows in zip(trees, history)]
    for revision in (1, 2):
        root = trees[revision][-1][0]
        old = proofs[revision - 1]
        new = proofs[revision]
        assert all(not verify_witness(root, p, i, depth) for i, p in enumerate(old))
        assert all(verify_witness(root, p, i, depth) for i, p in enumerate(new))
        assert all(not verify_witness(root, bytes([p[0] ^ 1]) + p[1:], i, depth)
                   for i, p in enumerate(new))
        # Verify representative signatures with the updated, separately authenticated evidence.
        for i in binding_samples:
            intent, signature = signed_intents[i]
            signer.use_key(i)
            assert signer.verify(intent, signature)
            bound = signer.sign(intent + old[i])
            assert signer.verify(intent + old[i], bound)
            assert not signer.verify(intent + new[i], bound)
    changed_leaves = scope.bit_count()
    dirty = {i for i in range(n) if (scope >> i) & 1}
    dirty_nodes = len(dirty)
    for _ in range(depth):
        dirty = {i // 2 for i in dirty}
        dirty_nodes += len(dirty)
    return {
        'sampled_bound_signatures_per_edit': len(binding_samples),
        'intent_only_resignatures': 0,
        'refreshed_witnesses': n, 'fresh_witness_bytes': n * (8 + 32 * depth),
        'hashes_per_verification': depth + 1, 'changed_row_versions': changed_leaves,
        'dirty_tree_nodes': dirty_nodes, 'snapshot_root_bytes': 32,
        'server_materialised_bytes': 8 * n + 32 * (2 * n - 1),
    }


def run_experiment(directory):
    signer = SigningFixture(directory)
    out = {}
    for n in (64, 128, 256):
        signed = intents(n, signer)
        layouts = plans(n)
        cases = {}
        for name, scope in workload(n).items():
            first_changed = next(i for i in range(n) if (scope >> i) & 1)
            first_unchanged = next((i for i in range(n) if not (scope >> i) & 1), first_changed)
            equality = {key: equality_replay(n, scope, select(scope), a, p)
                        for key, (a, p, select) in layouts.items()}
            assert all(row['false_invalidations'] == 0 for key, row in equality.items()
                       if key in {'endpoint', 'hierarchy'})
            if n == 64:
                assert equality['radius_one_per_block']['false_invalidations'] <= 4
                assert equality['radius_one_per_block']['writes'] <= 4
            cases[name] = {
                'affected': scope.bit_count(), 'equality': equality,
                'refresh': refresh_replay(n, scope, signed, signer,
                                          sorted({first_unchanged, first_changed})),
            }
        out[n] = cases
    return {
        'signing_toolchain': signer.openssl('version').decode().strip().split(' (Library:')[0],
        'signatures_created': signer.count, 'edits_per_trial': 2, 'cases': out,
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='certification-replay-') as folder:
        print(json.dumps(run_experiment(Path(folder)), indent=2))
