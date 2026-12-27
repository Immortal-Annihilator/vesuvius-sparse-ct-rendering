#!/usr/bin/env python3
"""Offline exact two-case progress reproduction using unchanged v10 component APIs.
No download, source authorization, surface selection or scientific reading. Use only independently
lawfully retained original material and actual receipts. Trusted local code/filesystem required.
"""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import inspect
import json
import os
import shutil
import stat
import sys
import tempfile
import types

# Byte identities from exact previously verified private v10 unified archive.
MODULES = {
    'sparse_plane_sampler': ('generic-sparse-plane-sampler/sparse_plane_sampler.py', 'f23dc13f4c15b869e06b396e8e0326f0a73df1822dbe78bba383702c1e7e655f'),
    'strict_generic_plane': ('generic-sparse-plane-sampler/strict_generic_plane.py', 'ebecd64e04d3a03a461da4d0c2d8a7313b111fe21380f236ba038549a914d76f'),
    'demo_fixed_P0191_plan': ('generic-sparse-plane-sampler/demo_fixed_P0191_plan.py', '14a3ecf1d4074df6fbc47e4207f5cec4308e7c638d9126163e222db13f4edde0'),
    'historical_native': ('historical-native-donor-planner/historical_native.py', '9880953071e2266a246449ecf1f72ba484eed0859e5850410901f850f2fa2bba'),
    'strict_cli': ('historical-native-donor-planner/strict_cli.py', 'c9ca66edac648e1051a2a415b4dc2c168cc0fbf3b8f9491852e6ef24befcdd7c'),
    'guarded_compiled_adapter': ('guarded-compiled-renderer/guarded_compiled_adapter.py', 'd440f0968f0928882594c19971ccc00a4816c484a25aa3afddada903b447151e'),
    'strict_guarded_compiled_plane': ('guarded-compiled-renderer/strict_guarded_compiled_plane.py', '4f9d45aa07a1c53af15c365d0001a1eb0384fe25f36ef4d4f410bab402e16ecd'),
}
DEMO = ('generic-sparse-plane-sampler/DEMO-EXPECTED-P0191-PUBLIC-SOURCE-PLAN.json', 'b27b40a2a6c698ae2cf7deaf024be4aea10bbf5009036029375d551ab01f0e8e')
PINNED_EXT = '3f57f0e91a8ce250f379f8538f47510ec0b26032350a183d44f604bb7571f5b6'
PINNED_LIB = '72cc150553540243a0c7fc936c74a24260722efb11b067896136203cddf0c933'
PINNED_ZARR_READER = 'da31f4736501254502e1130b2515dc9857bf73867f08f5cf91dd976d817be993'
P211 = {'descriptor': 'c754c949661243c8e60a4b3212d924882908f480c8249d8f9557eb83c84856c4',
        'x': 'f0e5b5ddffa853112e730f43b02693cff69f7abbef12b16068786735fd774a6d',
        'y': '258708247c94bec01c4563e66e14f9689421e6ce1ee51f6d50c566267a188d4e',
        'z': 'f8dc5b4c3a7e54bc27945d002bc3f7a617ee6be76ff960bde1653da2550b42ca',
        'meta': '226a79efac5de59e45f21eba9488d70d98ca58881c05a6e64a6f7a104468ac20',
        'provenance': 'e2810f05bb7ea33e6b83915489ad8cbddccd231aaa808e6450d89e0349e9ec8a'}
P211_PREFIX = 'https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/PHerc0211/volumes/20250821151803-9.362um-1.2m-113keV-masked.zarr/0/'
P211_BODY = 'ed4a1af8dd5379ff19c4e3d9339fb87ee52a8a841af0d292efeb2861e11b3d83'
P211_ETAG = '"ff83dd904bbcfe362b5a545c307d03e0"'
P211_RECEIPT = 'fa13c3d5a949cc9ab2c91cbbdf6e06d06e107eaeb3dfc0612860b96fc6a28799'
P191_RECEIPTS = {
    (19, 3, 6): 'aebc5d1f5b692ee3323da0d70dba57910a9ceb7ace7daa2d40f23789e7b909ae',
    (19, 3, 7): 'fdbbb9ec1099dd4a272f6bb7d3303296f32a6952c27aacbb4147d769643bcab8',
    (19, 3, 8): 'b78f54f9679077e5caa18b0b50854fdf0b9dd26a55354566a4463596e70c0dbb',
    (19, 4, 6): '360199305de0755f17062403d7ee829a31caa22941f66f6aa9a41837e2db2291',
    (19, 4, 7): '355c3beefb7e86b6c00cfe4b3e595ea475a4f311c24e76b7b87fca24559c770c',
    (19, 4, 8): 'fa9552c3a1ccea4178fa783488f033aee866e1e998e22876cf62f984dbbf4992',
    (19, 4, 9): '4dbd5d163c011714e5b237cdbdd328865edb979f5dbd142d09f52e1e445cdb69',
    (19, 5, 7): 'd2019185c73f91923ab109c41e29e53c0f5d88e7681a179a9063befef2fb6d28',
    (19, 5, 8): 'b0ba169c00ba9b1a193212ca53ade74ff96dbc77a0430bb294d81c61d5c408bf',
    (19, 5, 9): '910e24ad53c6e576f3644d96a1a0aa17242e309a91e377a4860091b9ea1477ba',
}
P211_Q = '6135cad5c221fa36b674a55161d899a1a8e7bc1b59fd4d9f0c8a2cceeccb2372'
P211_Q_F64 = 'ba754dd4b3069e266fc223945ac0812d20158a4969217fb6ab8a6cd88d69f29a'
EXPECTED = {
    'p0191': {'samples': 2827825, 'planned_bytes': 11583488, 'full_bytes': 20971520,
              'source_kind': 'verified_actual_full_original_cache', 'carrier_bytes': 20971520,
              'raw': '6adae4e2e43af7103e384cd8002dd2508f71cbc151c551cbf302c40dcbb87032',
              'mask': '32a3ce9b80a4e502cca3514ea9d21f2b00e05806493deb10e117a791f64dc485'},
    'p0211': {'samples': 114688, 'planned_bytes': 1179648, 'full_bytes': 2097152,
              'source_kind': 'actual_exact_h206_ranges', 'carrier_bytes': 1179648,
              'raw': '8057d4d3cc5a76036f0d7da6e560b27d14c4caf33c5e0bae81ad17fe17688cf8',
              'mask': '1e743e21bd2d13ee6285d1f56a039de15dc6753c54712fd31741f0e74471a885',
              'historical_u8': '14a964d460abc6706ce2a565272e2e687976685cd3e1c1ab583ee1b80cad4f72'},
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def H(b):
    return hashlib.sha256(b).hexdigest()


def abs_path(p):
    return Path(os.path.abspath(p))  # deliberately does not resolve a symlink leaf


def stable_bytes(path, cap):
    p = Path(path)
    s = p.lstat()
    sig = lambda q: (q.st_dev, q.st_ino, q.st_mode, q.st_size, q.st_mtime_ns, q.st_ctime_ns)
    need(stat.S_ISREG(s.st_mode) and 0 < s.st_size <= cap, f'not a regular bounded file: {p.name}')
    fd = os.open(p, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0))
    with os.fdopen(fd, 'rb') as f:
        need(sig(os.fstat(f.fileno())) == sig(s), f'file replaced before open: {p.name}')
        b = f.read(cap + 1)
        need(len(b) == s.st_size and sig(os.fstat(f.fileno())) == sig(s) == sig(p.lstat()), f'file changed: {p.name}')
    return b, sig(s)


def jbytes(v):
    return (json.dumps(v, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def write(path, data):
    with Path(path).open('xb') as f:
        f.write(jbytes(data))
        f.flush()
        os.fsync(f.fileno())


def file_hash(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def ref(path, expected, cap):
    p = abs_path(path)
    b, sig = stable_bytes(p, cap)
    need(H(b) == expected, f'exact fixed input SHA mismatch: {p.name}')
    return {'path': str(p), 'sha256': expected}, (p, sig, expected, cap)


def load_components(root, engine, load_code=True):
    root = abs_path(root)
    all_bytes = {}
    for key, (name, sha) in MODULES.items():
        p = root / name
        b, _ = stable_bytes(p, 1024**2)
        need(H(b) == sha, f'v10 immutable component SHA mismatch: {name}')
        all_bytes[key] = (p, b)
    db, _ = stable_bytes(root / DEMO[0], 1024**2)
    need(H(db) == DEMO[1], 'v10 P0191 fixed public expected plan SHA mismatch')
    if load_code:
        for key, (p, b) in all_bytes.items():
            if key in ('guarded_compiled_adapter', 'strict_guarded_compiled_plane') and engine == 'numpy':
                continue
            need(key not in sys.modules, f'component unexpectedly already imported: {key}')
            m = types.ModuleType(key)
            m.__file__ = str(p)
            sys.modules[key] = m
            exec(compile(b, str(p), 'exec'), m.__dict__)  # no stale component pycache
    return root, json.loads(db)


def runtime(engine):
    need(sys.version_info >= (3, 11) and sys.byteorder == 'little', 'requires Python >=3.11 and little-endian runtime')
    import numpy as np
    import PIL
    output = {'python': sys.version.split()[0], 'numpy': np.__version__, 'pillow': PIL.__version__,
              'engine': engine, 'byteorder': sys.byteorder}
    if engine != 'numpy':
        import vc_reader
        import vc_reader._reader as extension
        from vc_reader.reader import open_zarr, ZarrReader
        need(vc_reader.__version__ == '0.1.0', 'native vc_reader version must be 0.1.0; no silent substitution')
        need(tuple(inspect.signature(open_zarr).parameters) == ('location', 'kwargs')
             and tuple(inspect.signature(ZarrReader.read_points).parameters) == ('self', 'points')
             and tuple(inspect.signature(ZarrReader.sample).parameters) == ('self', 'points', 'order', 'dtype', 'coordinate_origin')
             and tuple(inspect.signature(ZarrReader.close).parameters) == ('self',), 'native API signature differs from tested ABI')
        need(inspect.signature(ZarrReader.sample).parameters['order'].default == 1, 'native order ABI differs')
        # Fingerprint actual Python binding/extension; portable same-version builds are allowed ONLY
        # to attempt reproduction and must independently match exact measured outputs.
        zarr_py = Path(inspect.getsourcefile(ZarrReader))
        ext = Path(extension.__file__)
        need(ext.suffix in ('.so', '.pyd'), 'native compiled extension missing')
        extsha = file_hash(ext)
        pysha = file_hash(zarr_py)
        lib = Path(vc_reader.__file__).parent.parent / 'lib/libvc_reader_native.so'
        libsha = file_hash(lib) if lib.is_file() else None
        output.update({'vc_reader_version': vc_reader.__version__, 'vc_reader_extension_sha256': extsha,
                       'vc_reader_zarr_binding_sha256': pysha, 'adjacent_native_library_sha256': libsha,
                       'matches_tested_extension_and_adjacent_native_library_and_binding':
                           extsha == PINNED_EXT and libsha == PINNED_LIB and pysha == PINNED_ZARR_READER,
                       'tested_upstream_revision': '78180bea4f664f1013445639daded9939ec523f7',
                       'native_abi_requires_float64_interpolation_then_explicit_float32_and_literal_u8_all8': True,
                       'native_dependency_closure_not_independently_authenticated_by_this_check': True})
    return output


def source_refs(case, a, demo):
    keys = {'axis': demo['axis']['sha256'], 'descriptor': demo['native_descriptor']['sha256']} if case == 'p0191' else P211
    rr = {}
    checks = []
    need(set(a) == set(keys), 'missing or unexpected fixed geometry input')
    for k, h in keys.items():
        r, c = ref(a[k], h, 128 * 1024**2 if k in ('x', 'y', 'z') else 8 * 1024**2)
        rr[k] = r
        checks.append(c)
    return rr, checks


def make_batches_and_request(case, rr, demo, root, d, create):
    import numpy as np
    import strict_generic_plane as sg
    import demo_fixed_P0191_plan as p191
    if case == 'p0191':
        batches = p191.factory(Path(rr['axis']['path']))
        scan, level, pitch, prefix = p191.SCAN, 2, 37.448, p191.PREFIX
        declaration = ('Existing fixed actual P0191 radial engineering example: native axis SHA ' + rr['axis']['sha256'] +
            ', angles 285deg + tangent/1792 native; radius1792 + signed normal -128..128 native step4; '
            'Z9760..10208 step4 and tangent -768..768 step4; actual stored-center conversion (native ZYX -1.5)/4. '
            'Fixed raw field not a verified writing face or new text.')
        limit = {'max_batch_points': 100000, 'max_total_samples': 3000000, 'max_source_bytes': 12000000, 'max_parts': 16}
    else:
        import strict_cli as hw
        hc = hw.load_core(root / MODULES['historical_native'][0])
        histreq = {'schema': hw.SCHEMA_REQUEST,
            'native': {'descriptor': rr['descriptor'], 'uri_prefix': P211_PREFIX, 'scan_id': '20250821151803', 'voxel_um': 9.362},
            'geometry': {'format': 'tifxyz', 'xyz': {k: rr[k] for k in ('x', 'y', 'z')}, 'meta': rr['meta'],
                         'provenance': rr['provenance'], 'mask': {'kind': 'absent_verified'}, 'invalid_knots': 'negative_or_nonfinite'},
            'crop': {'yxhw': [768, 3008, 64, 64], 'depth': 28, 'flip': True, 'tile': 64},
            'limits': {'max_output_bytes': 1048576, 'max_partial_bytes': 18874368, 'max_parts': 32}}
        hp = d / 'historical-request.json'
        if create:
            write(hp, histreq)
        else:
            need(stable_bytes(hp, sg.MAX_JSON)[0] == jbytes(histreq), 'historical fixed request changed')
        plan, xyz, scale, _ = hw.prepare(hp, hc)
        need(plan['ranges'] == [{'bytes': 1179648, 'key': [65, 31, 24], 'local_Z_inclusive': [42, 113],
                                 'range_inclusive': [688128, 1867775]}] and plan['output_shape_zyx'] == [28, 64, 64], 'historical fixed exact plane plan differs')
        hplan = d / 'historical-plan.json'
        if create:
            with hplan.open('xb') as f:
                f.write(hw.canonical(plan))
        else:
            need(stable_bytes(hplan, sg.MAX_JSON)[0] == hw.canonical(plan), 'historical immutable plan differs')
        points, normals = hc.historical_camera(xyz, scale, *plan['crop_yxhw'])
        hw.validate_camera(points, normals, 64, 64)
        q = hc.true_depth_coordinates(points, normals, 28, True)
        need(q.shape == (28, 64, 64, 3) and q.dtype == np.float32 and H(q.tobytes()) == P211_Q and
             H(np.asarray(q, dtype='<f8').tobytes()) == P211_Q_F64, 'historical half-center/nearest-normal/flip effective stored q ABI differs')
        q.flags.writeable = False
        def batches():
            yield q
        scan, level, pitch, prefix = '20250821151803', 0, 9.362, P211_PREFIX
        declaration = ('Exact historical native float32 stored ZYX coordinate SHA ' + P211_Q +
            '; immutable prior tifxyz half-center, nearest-knot normals, 28-depth flip=true, fixed crop 768,3008,64,64. '
            'Explicit verified absent authored mask and same native coframe. Generic f64 trilinear then f32 is separate from historical u8 truncation.')
        limit = {'max_batch_points': 120000, 'max_total_samples': 114688, 'max_source_bytes': 1179648, 'max_parts': 1}
    prov = {'scan_id': scan, 'level': level, 'stored_voxel_um': pitch, 'coordinate_order': 'ZYX',
            'coordinate_units': 'stored_voxel_center_index', 'geometry_declaration': declaration}
    request = {'schema': sg.SCHEMA_REQUEST, 'native': {'descriptor': rr['descriptor'], 'uri_prefix': prefix,
                'scan_id': scan, 'level': level, 'stored_voxel_um': pitch},
                'coordinate_provenance': {'path': 'coframe.json', 'sha256': H(jbytes(prov))}, 'limits': limit}
    for p, obj in ((d / 'coframe.json', prov), (d / 'request.json', request)):
        if create:
            write(p, obj)
        else:
            need(stable_bytes(p, sg.MAX_JSON)[0] == jbytes(obj), 'fixed request/coframe bytes changed')
    return batches


def check_plan(case, plan, demo):
    exp = EXPECTED[case]
    need((plan['total_samples'], plan['exact_partial_bytes'], plan['logical_full_same_keys_bytes']) ==
         (exp['samples'], exp['planned_bytes'], exp['full_bytes']), 'fixed plan dimensions/bytes differ')
    got = sorted((tuple(v['key']), *v['range_inclusive']) for v in plan['ranges'])
    expected = (sorted((tuple(v['key']), v['local_z_halfopen'][0] * 16384, v['local_z_halfopen'][1] * 16384 - 1)
                      for v in demo['exact_local_derived_plan_parts']) if case == 'p0191' else [((65, 31, 24), 688128, 1867775)])
    need(got == expected, 'exact fixed interval set differs')
    if case == 'p0211':
        need(len(plan['coordinate_batches']) == 1 and plan['coordinate_batches'][0]['canonical_f64_le_sha256'] == P211_Q_F64, 'historical effective coordinate SHA differs')


def new_dest(p):
    p = abs_path(p)
    need(p.parent.is_dir() and not p.exists() and not p.is_symlink(), 'new destination with an existing parent required')
    return p


def plan_case(case, a, root, demo, out):
    import strict_generic_plane as sg
    rr, checks = source_refs(case, a, demo)
    out = new_dest(out)
    with tempfile.TemporaryDirectory(prefix='.offline-plan-private-', dir=out.parent) as tmp:
        d = Path(tmp) / 'complete'
        d.mkdir(mode=0o700)
        batches = make_batches_and_request(case, rr, demo, root, d, True)
        plan, ph = sg.write_plan(d / 'request.json', batches, d / 'plan.json', root / MODULES['sparse_plane_sampler'][0])
        check_plan(case, plan, demo)
        sg.check_again(checks)
        write(d / 'FIXED-CASE.json', {'schema': 'offline-fixed-source-case-v1', 'case': case, 'input_refs': rr, 'generic_plan_sha256': ph})
        need(not out.exists() and not out.is_symlink(), 'destination appeared during plan')
        d.rename(out)
    return {'case': case, 'plan_sha256': ph, 'samples': plan['total_samples'],
            'planned_logical_plane_bytes': plan['exact_partial_bytes'], 'full_same_key_logical_bytes': plan['logical_full_same_keys_bytes'],
            'no_new_transport': True, 'no_source_authorization': True}


def exact_inventory(case, inv, ph, demo):
    import strict_generic_plane as sg
    jb, sig = stable_bytes(inv, sg.MAX_JSON)
    data = sg.strict_json(jb, 'inventory')
    sg.fields(data, ('schema', 'plan_sha256', 'source_kind', 'rows'), 'inventory')
    need(data['schema'] == sg.SCHEMA_INVENTORY and data['plan_sha256'] == ph and data['source_kind'] == EXPECTED[case]['source_kind'], 'fixed exact inventory plan or source mode mismatch')
    expected = ({tuple(map(int, x['key'].split('/')[-3:])): (x['sha256'], x['etag'], [0, 2097151])
                for x in demo['source_originals']} if case == 'p0191' else {(65, 31, 24): (P211_BODY, P211_ETAG, [688128, 1867775])})
    need(type(data['rows']) is list and len(data['rows']) == len(expected), 'missing/extra genuine original source rows')
    seen = set()
    source_checks = []
    for row in data['rows']:
        sg.fields(row, ('key', 'range_inclusive', 'body', 'receipt'), 'inventory row')
        k = tuple(sg.vec(row['key'], 3, 'source key'))
        need(k in expected and k not in seen, 'extra/duplicate fixed source key')
        seen.add(k)
        bh, et, bounds = expected[k]
        need(row['range_inclusive'] == bounds and row['body']['sha256'] == bh, 'fixed source body SHA/range differs')
        bp, bb, bs, body_sha = sg.verify(row['body'], inv.parent, sg.FULL, 'original body')
        rp, rb, rs, rh = sg.verify(row['receipt'], inv.parent, sg.MAX_JSON, 'actual receipt')
        source_checks.extend([(bp, bs, body_sha, sg.FULL), (rp, rs, rh, sg.MAX_JSON)])
        receipt = sg.strict_json(rb, 'actual receipt')
        need(receipt.get('etag') == et and receipt.get('sha256') == bh, 'fixed source ETag/body SHA differs')
        need(rh == (P211_RECEIPT if case == 'p0211' else P191_RECEIPTS[k]),
             'fixed reproduction requires the original actual retained receipt SHA (not a fabricated/split/reissued receipt)')
        # Strict wrapper separately verifies each body and complete genuine receipt fields/URL/ETag/range.
    return data, (inv, sig, H(jb), sg.MAX_JSON), source_checks


def raw_checks(out, result, case, engine):
    import numpy as np
    expected = EXPECTED[case]
    if engine == 'compiled':
        raw_file, mask_file = 'raw_f32.npy', 'all8_positive_bool.npy'
        need(result['schema'] == 'strict-guarded-compiled-plane-complete-v1' and result['upstream_float64_then_float32'] is True, 'compiled completion ABI mismatch')
        n, rh, mh = result['samples'], result['raw_f32_sha256'], result['all8_positive_bool_sha256']
        need(file_hash(out / raw_file) == result['raw_npy_sha256'] and file_hash(out / mask_file) == result['mask_npy_sha256'], 'compiled persisted array SHA mismatch')
    else:
        raw_file, mask_file = result['raw_file'], result['all8_positive_file']
        need(result['schema'] == 'generic-plane-render-complete-v1', 'NumPy completion ABI mismatch')
        n, rh, mh = result['actual_samples'], result['raw_float32_le_payload_sha256'], result['positive_payload_sha256']
        need(file_hash(out / raw_file) == result['raw_npy_sha256'] and file_hash(out / mask_file) == result['positive_npy_sha256'], 'NumPy persisted array SHA mismatch')
    need((n, rh, mh) == (expected['samples'], expected['raw'], expected['mask']), 'fixed actual measured output digest differs')
    need(result['source_kind'] == expected['source_kind'] and result['exact_planned_plane_bytes'] == expected['planned_bytes']
         and result['actual_source_carrier_bytes_verified'] == expected['carrier_bytes'], 'actual local source counters differ')
    raw = np.load(out / raw_file, mmap_mode='r', allow_pickle=False)
    mask = np.load(out / mask_file, mmap_mode='r', allow_pickle=False)
    need(raw.shape == mask.shape == (n,) and raw.dtype == np.dtype('<f4') and mask.dtype == np.dtype(bool), 'output shape/dtype mismatch')
    rh2, mh2 = hashlib.sha256(), hashlib.sha256()
    uh = hashlib.sha256()
    for i in range(0, n, 65536):
        v, m = raw[i:i + 65536], mask[i:i + 65536]
        need(np.isfinite(v).all() and np.all((v >= 0) & (v <= 255)), 'actual output values outside ABI')
        rh2.update(v.tobytes()); mh2.update(m.tobytes())
        if case == 'p0211':
            uh.update(v.astype(np.uint8).tobytes())
    need((rh2.hexdigest(), mh2.hexdigest()) == (rh, mh), 'independent materialized payload check differs')
    if case == 'p0211':
        need(uh.hexdigest() == expected['historical_u8'], 'historical uint8 truncation differs')
    return {'samples': n, 'raw_payload_sha256': rh, 'all8_positive_payload_sha256': mh,
            'historical_u8_after_explicit_truncation_sha256': uh.hexdigest() if case == 'p0211' else None,
            'complete_sha256': file_hash(out / 'COMPLETE.json'), 'actual_original_carrier_bytes_verified': expected['carrier_bytes'],
            'fixed_plan_logical_plane_bytes': expected['planned_bytes']}


def reproduce(root, demo, engine, runtime_info, plan_dir, inv, out):
    import strict_generic_plane as sg
    import numpy as np
    d, inv, out = abs_path(plan_dir), abs_path(inv), new_dest(out)
    mb, ms = stable_bytes(d / 'FIXED-CASE.json', sg.MAX_JSON)
    m = sg.strict_json(mb, 'fixed case')
    sg.fields(m, ('schema', 'case', 'input_refs', 'generic_plan_sha256'), 'fixed case')
    case = m['case']
    need(m['schema'] == 'offline-fixed-source-case-v1' and case in EXPECTED, 'unknown fixed reproduction case')
    rr, checks = source_refs(case, {k: r['path'] for k, r in m['input_refs'].items()}, demo)
    need(rr == m['input_refs'], 'fixed input refs changed')
    batches = make_batches_and_request(case, rr, demo, root, d, False)
    core = root / MODULES['sparse_plane_sampler'][0]
    plan, reqchecks = sg.plan_from_batches(d / 'request.json', batches, sg.load_core(core))
    check_plan(case, plan, demo)
    pb, ps = stable_bytes(d / 'plan.json', sg.MAX_JSON)
    ph = H(pb)
    need(pb == sg.canon(plan) and ph == m['generic_plan_sha256'], 'fixed generic plan exact bytes/hash changed')
    data, invcheck, source_checks = exact_inventory(case, inv, ph, demo)
    # Conservative complete output+both stage buffers. Actual source is never copied out;
    # locally derived interval carriers are scoped inside one private temp directory.
    n = EXPECTED[case]['samples']
    need(shutil.disk_usage(out.parent).free >= 16*n + 3*plan['exact_partial_bytes'] + 8*1024**2, 'insufficient private workspace reserve')
    with tempfile.TemporaryDirectory(prefix='.offline-reproduce-private-', dir=out.parent) as tmp:
        stage = Path(tmp) / 'complete'
        stage.mkdir(mode=0o700)
        results = {}
        for mode in ('numpy', 'compiled') if engine == 'both' else (engine,):
            if mode == 'compiled':
                from strict_guarded_compiled_plane import render
            else:
                render = sg.render
            target = stage / mode
            result = render(d / 'request.json', batches, d / 'plan.json', inv, target, core)
            results[mode] = raw_checks(target, result, case, mode)
        if case == 'p0211':
            # Invoke the unchanged separate historical strict render as a third, genuinely exact
            # old ABI cross-check; inventory references same actual H206 receipt, not new receipt.
            import strict_cli as hw
            row = data['rows'][0]
            hplan = d / 'historical-plan.json'
            hrecs = {k: {'path': str(abs_path(sg.local_path(row[k]['path'], inv.parent))), 'sha256': row[k]['sha256']} for k in ('body', 'receipt')}
            hinv = Path(tmp) / 'historical-inventory-local-references.json'
            write(hinv, {'schema': hw.SCHEMA_INVENTORY, 'plan_sha256': file_hash(hplan), 'source_kind': 'actual_h206_exact_partial', 'records': [hrecs]})
            target = stage / 'historical'
            hr = hw.render_only(d / 'historical-request.json', hplan, hinv, target, root / MODULES['historical_native'][0])
            arr = np.load(target / 'render.npy', mmap_mode='r', allow_pickle=False)
            need(hr['schema'] == 'historical-native-render-terminal-v1' and hr['actual_exact_address_plane_set_matches_plan'] is True and hr['actual_exact_donor_planes'] == 72 and hr['actual_literal_source_carrier_bytes_verified'] == 1179648 and hr['output_sha256'] == file_hash(target / 'render.npy') and arr.dtype == np.uint8 and arr.shape == (28, 64, 64) and H(arr.tobytes()) == EXPECTED[case]['historical_u8'], 'separate historical actual u8 render differs')
            results['historical'] = {'samples': arr.size, 'literal_u8_payload_sha256': H(arr.tobytes()), 'complete_sha256': file_hash(target / 'COMPLETE.json')}
            # Retain exactly the portable historical inventory index in the final output (no carriers).
            # The historical completion binds its bytes; refs are explicit external local files only.
            shutil.copyfile(hinv, stage / 'historical-inventory.json')
            del arr
        # Re-read original geometry and all exact plan inputs, including historical source geometry.
        # The strict sampler/compiled wrapper each independently rechecked all source body/receipt paths.
        sg.check_again(checks + reqchecks + source_checks + [invcheck, (d / 'plan.json', ps, ph, sg.MAX_JSON), (d / 'FIXED-CASE.json', ms, H(mb), sg.MAX_JSON)])
        last_batches = make_batches_and_request(case, rr, demo, root, d, False)
        final_plan, _ = sg.plan_from_batches(d / 'request.json', last_batches, sg.load_core(core))
        need(sg.canon(final_plan) == pb and runtime(engine) == runtime_info, 'final geometry or runtime fingerprint changed')
        load_components(root, engine, False)  # all exact original component bytes rechecked after actual output
        expected = EXPECTED[case]
        # Verify no extra output/source carriers escaped component temp directories.
        expected_files = {'numpy': {'COMPLETE.json', 'raw_float32_flat.npy', 'all8_positive_flat.npy'},
                          'compiled': {'COMPLETE.json', 'raw_f32.npy', 'all8_positive_bool.npy'},
                          'historical': {'COMPLETE.json', 'render.npy'}}
        for mode in results:
            need({p.name for p in (stage / mode).iterdir()} == expected_files[mode] and
                 all(p.is_file() and not p.is_symlink() for p in (stage / mode).iterdir()), 'unexpected output or temporary carrier escaped')
        done = {'schema': 'offline-two-case-source-reproduction-complete-v1', 'utc': dt.datetime.now(dt.timezone.utc).isoformat(),
                'case': case, 'runtime': runtime_info, 'plan_sha256': ph, 'inventory_sha256': invcheck[2],
                'immutable_components': {name: h for name, h in MODULES.values()}, 'results': results,
                'actual_input_carrier_bytes_verified': expected['carrier_bytes'], 'logical_planned_plane_bytes': expected['planned_bytes'],
                'logical_full_same_key_bytes': expected['full_bytes'], 'source_kind': expected['source_kind'],
                'local_full_cache_derivatives_are_not_network_receipts': True, 'no_new_network_or_speed_measurement': True,
                'no_source_authority_or_scientific_reading_claim': True, 'no_temporary_source_carriers_in_final_output': True}
        write(stage / 'REPRODUCTION-COMPLETE.json', done)
        need(not out.exists() and not out.is_symlink(), 'destination appeared during reproduction')
        stage.rename(out)
    return done


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--components', type=Path, required=True, help='extracted v10 contributions directory')
    sub = p.add_subparsers(dest='command', required=True)
    for cmd in ('check', 'reproduce'):
        x = sub.add_parser(cmd)
        x.add_argument('--engine', choices=('numpy', 'compiled', 'both'), default='both')
        if cmd == 'reproduce':
            x.add_argument('--plan-directory', type=Path, required=True)
            x.add_argument('--inventory', type=Path, required=True)
            x.add_argument('--out', type=Path, required=True)
    x = sub.add_parser('plan')
    x.add_argument('--case', choices=tuple(EXPECTED), required=True)
    x.add_argument('--descriptor', type=Path, required=True)
    x.add_argument('--axis', type=Path)
    for k in ('x', 'y', 'z', 'meta', 'provenance'):
        x.add_argument('--' + k, type=Path)
    x.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    engine = 'numpy' if a.command == 'plan' else a.engine
    try:
        need(not sys.flags.optimize, 'do not execute the reproduction with Python -O; exact original modules may use asserts')
        sys.dont_write_bytecode = True
        run = runtime(engine)
        root, demo = load_components(a.components, engine)
        if a.command == 'check':
            result = {'status': 'environment_and_immutable_component_identity_checked_only', 'runtime': run,
                      'component_sha256': {name: h for name, h in MODULES.values()}, 'no_data_or_transport_checked': True}
        elif a.command == 'plan':
            v = {k: getattr(a, k) for k in ('descriptor', 'axis', 'x', 'y', 'z', 'meta', 'provenance') if getattr(a, k) is not None}
            result = plan_case(a.case, v, root, demo, a.out)
        else:
            result = reproduce(root, demo, engine, run, a.plan_directory, a.inventory, a.out)
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0
    except Exception as e:
        print(f'OFFLINE REPRODUCTION STOPPED: {type(e).__name__}: {e}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
