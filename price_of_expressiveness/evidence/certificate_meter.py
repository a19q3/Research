"""Meter a resolved equality-check kernel under the CKB standalone debugger."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile


def hex_bytes(data):
    return '0x' + data.hex()


def word(value):
    return value.to_bytes(8, 'little')


def pointer(value):
    return {'tx_hash': hex_bytes(value.to_bytes(32, 'big')), 'index': '0x0'}


def fixture(program, width, stale):
    # Script resolution uses the data hash with the standard CKB personalisation.
    script = {'code_hash': hex_bytes(hashlib.blake2b(
                  program, digest_size=32, person=b'ckb-default-hash').digest()),
              'hash_type': 'data2', 'args': '0x'}
    cell = {'capacity': '0x174876e800', 'lock': script, 'type': None}
    input_ = {'since': '0x0', 'previous_output': pointer(width + 3)}
    payloads = [program] + [word(2 if stale and i == width - 1 else 1)
                           for i in range(width)]
    dep = [{'out_point': pointer(i + 1), 'dep_type': 'code'}
           for i, _ in enumerate(payloads)]
    return {
        'mock_info': {'inputs': [{'input': input_, 'output': cell,
                                  'data': hex_bytes(word(width) + word(1) * width)}],
                      'cell_deps': [{'cell_dep': d, 'output': cell, 'data': hex_bytes(v)}
                                    for d, v in zip(dep, payloads)], 'header_deps': []},
        'tx': {'version': '0x0', 'cell_deps': dep, 'header_deps': [], 'inputs': [input_],
               'outputs': [cell], 'outputs_data': ['0x'], 'witnesses': ['0x']},
    }


def measure(debugger, compiler, directory):
    binary = directory / 'compare.elf'
    source = Path(__file__).with_name('certificate-meter.c')
    subprocess.run([compiler, '--target=riscv64-unknown-elf', '-march=rv64imc',
                    '-mabi=lp64', '-O2', '-nostdlib', '-fuse-ld=lld',
                    '-Wl,--entry=_start', '-o', binary, source], check=True)
    program = binary.read_bytes()
    path = directory / 'tx.json'
    records = {}
    for width in (1, 7, 8, 9, 5910):
        results = {}
        for old in (False, True):
            path.write_text(json.dumps(fixture(program, width, old)))
            r = subprocess.run([debugger, '--mode', 'fast', '--tx-file', path,
                                '--script', 'input.0.lock'],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            if 'OverMaxDepExpansionLimit' in r.stdout:
                if width != 5910:
                    raise RuntimeError(r.stdout)
                results['resolution'] = 'OverMaxDepExpansionLimit'
                break
            verdict = re.search(r'Run result:\s*(-?\d+)', r.stdout)
            cycles = re.search(r'All cycles:\s*(\d+)', r.stdout)
            if not verdict or not cycles or int(verdict[1]) != int(old):
                raise RuntimeError(r.stdout)
            results['last_stale' if old else 'current'] = int(cycles[1])
        records[width] = results
    return {'debugger': subprocess.check_output([debugger, '--version'], text=True).strip(),
            'compiler': subprocess.check_output([compiler, '--version'], text=True).splitlines()[0],
            'binary_sha256': hashlib.sha256(program).hexdigest(), 'cycles': records}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--debugger', default='ckb-debugger')
    parser.add_argument('--compiler', default='clang')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='ckb-certificate-meter-') as folder:
        print(json.dumps(measure(args.debugger, args.compiler, Path(folder)), indent=2))
