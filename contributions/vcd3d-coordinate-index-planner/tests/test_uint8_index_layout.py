"""Offline generated-schema regression for the verified VCD3D index helper.
No network, source data, scanner coordinates, compressed bodies, or CT values.
Run from any working directory using unoptimized Python with NumPy installed.
"""
from pathlib import Path
import copy
import hashlib
import importlib.util
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest

MODULE = Path(__file__).resolve().parents[1] / 'verified_vcd3d_resume' / 'index_layout.py'
SPEC = importlib.util.spec_from_file_location('regression_index_layout', MODULE)
PARSER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PARSER)


def descriptor():
    return {
        'zarr_format': 3, 'node_type': 'array', 'data_type': 'uint8',
        'shape': [257, 258, 259], 'fill_value': 0,
        'chunk_key_encoding': {'name': 'default', 'configuration': {'separator': '/'}},
        'chunk_grid': {'name': 'regular', 'configuration': {'chunk_shape': [128, 128, 128]}},
        'codecs': [{'name': 'sharding_indexed', 'configuration': {
            'chunk_shape': [64, 64, 64], 'index_location': 'end',
            'codecs': [{'name': 'bytes'}, {'name': 'vc-delta3d', 'configuration': {'predictor': 'fast', 'quant': 1}}],
            'index_codecs': [{'name': 'bytes', 'configuration': {'endian': 'little'}}, {'name': 'crc32c'}],
        }}], 'attributes': {}, 'storage_transformers': [],
    }


class IndexLayoutTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'generated-schema.json'

    def tearDown(self):
        self.tmp.cleanup()

    def write_descriptor(self, data):
        raw = (json.dumps(data, sort_keys=True) + '\n').encode()
        self.path.write_bytes(raw)
        return hashlib.sha256(raw).hexdigest()

    def test_uint8_endian_optional(self):
        forms = (
            {'name': 'bytes'},
            {'name': 'bytes', 'configuration': {}},
            {'name': 'bytes', 'configuration': {'endian': 'little'}},
            {'name': 'bytes', 'configuration': {'endian': 'big'}},
        )
        for form in forms:
            with self.subTest(form=form):
                d = descriptor()
                d['codecs'][0]['configuration']['codecs'][0] = form
                sha = self.write_descriptor(d)
                self.assertEqual(PARSER.layout(self.path, sha), {
                    'exact_descriptor_sha256': sha, 'array_shape': (257, 258, 259),
                    'outer_grid_shape': (128, 128, 128), 'inner_cube_shape': (64, 64, 64),
                    'index_grid_shape': (2, 2, 2), 'index_bytes': 132,
                })

    def test_malformed_and_unsupported_metadata_still_rejected(self):
        cases = (
            ('invalid inner endian', lambda d, c: c['codecs'].__setitem__(0, {'name': 'bytes', 'configuration': {'endian': 'invalid'}})),
            ('unknown inner config', lambda d, c: c['codecs'].__setitem__(0, {'name': 'bytes', 'configuration': {'endian': 'little', 'extra': True}})),
            ('null inner config', lambda d, c: c['codecs'].__setitem__(0, {'name': 'bytes', 'configuration': None})),
            ('multi-byte dtype', lambda d, c: d.__setitem__('data_type', 'uint16')),
            ('multi-byte explicit endian', lambda d, c: (d.__setitem__('data_type', 'uint16'), c['codecs'].__setitem__(0, {'name': 'bytes', 'configuration': {'endian': 'little'}}))),
            ('bare index bytes', lambda d, c: c['index_codecs'].__setitem__(0, {'name': 'bytes'})),
            ('empty index bytes config', lambda d, c: c['index_codecs'].__setitem__(0, {'name': 'bytes', 'configuration': {}})),
            ('big endian index', lambda d, c: c['index_codecs'].__setitem__(0, {'name': 'bytes', 'configuration': {'endian': 'big'}})),
            ('missing index CRC', lambda d, c: c['index_codecs'].pop()),
            ('index at start', lambda d, c: c.__setitem__('index_location', 'start')),
            ('different quant', lambda d, c: c['codecs'][1]['configuration'].__setitem__('quant', 2)),
            ('unsupported inner shape', lambda d, c: c.__setitem__('chunk_shape', [64, 32, 64])),
            ('unsupported outer shape', lambda d, c: d['chunk_grid']['configuration'].__setitem__('chunk_shape', [128, 129, 128])),
        )
        for name, change in cases:
            with self.subTest(name=name):
                d = descriptor()
                change(d, d['codecs'][0]['configuration'])
                sha = self.write_descriptor(d)
                with self.assertRaises((AssertionError, ValueError, TypeError, KeyError)):
                    PARSER.layout(self.path, sha)

    def test_literal_sha_crc_and_range_integrity(self):
        sha = self.write_descriptor(descriptor())
        with self.assertRaises(AssertionError):
            PARSER.layout(self.path, '0' * 64)
        layout = PARSER.layout(self.path, sha)
        # Only generated serialized index metadata, no actual payload bytes.
        sentinel = (1 << 64) - 1
        pairs = struct.pack('<QQQQ', 0, 4, 4, 5) + struct.pack('<QQ', sentinel, sentinel) * 6
        crc = PARSER.crc32c(pairs)
        self.assertNotEqual(crc, 0)
        total = layout['index_bytes'] + 9
        wanted = [{'index_zyx': [0, 0, 0]}, {'index_zyx': [0, 0, 1]}]
        entries, groups, actual_crc = PARSER.parse_actual_tail(pairs + struct.pack('<I', crc), total, layout, wanted)
        self.assertEqual([x['range'] for x in entries], [[0, 3], [4, 8]])
        self.assertEqual([x['range'] for x in groups], [[0, 8]])
        self.assertEqual(actual_crc, f'{crc:08x}')
        with self.assertRaises(AssertionError):
            PARSER.parse_actual_tail(pairs + struct.pack('<I', 0), total, layout, wanted)
        overlap = struct.pack('<QQQQ', 0, 4, 3, 5) + struct.pack('<QQ', sentinel, sentinel) * 6
        with self.assertRaises(AssertionError):
            PARSER.parse_actual_tail(overlap + struct.pack('<I', PARSER.crc32c(overlap)), total, layout, wanted)
        with self.assertRaises(AssertionError):
            PARSER.parse_actual_tail(pairs + struct.pack('<I', crc), total, layout, [{'index_zyx': [0, 1, 0]}])

    def test_optimized_python_rejects_import(self):
        code = ('import importlib.util,sys\n'
                's=importlib.util.spec_from_file_location("index_check",sys.argv[1])\n'
                'm=importlib.util.module_from_spec(s);s.loader.exec_module(m)\n')
        for flag in ('-O', '-OO'):
            with self.subTest(flag=flag):
                r = subprocess.run([sys.executable, flag, '-B', '-c', code, str(MODULE)],
                                   env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
                                   capture_output=True, text=True, timeout=30, check=False)
                self.assertNotEqual(r.returncode, 0)
                self.assertIn('integrity requires Python assertions enabled', r.stderr)
                self.assertEqual(r.stdout, '')


if __name__ == '__main__':
    unittest.main()
