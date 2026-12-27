#!/usr/bin/env python3
"""Offline CLI for already authenticated stored-level ZYX camera batches and actual original receipts.
No network, source discovery, geometry inference, authorization or missing-data fill.
"""
import argparse
import hashlib
import io
import math
import inspect
import tempfile
import types
import json
from pathlib import Path
import sys
import numpy as np


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--components', type=Path, required=True)
    p.add_argument('--request', type=Path, required=True)
    p.add_argument('--batches', type=Path, required=True, help='JSON manifest: schema + ordered array path/SHA refs')
    sub = p.add_subparsers(dest='operation', required=True)
    pp = sub.add_parser('plan'); pp.add_argument('--plan', type=Path, required=True)
    rp = sub.add_parser('render'); rp.add_argument('--plan', type=Path, required=True); rp.add_argument('--inventory', type=Path, required=True); rp.add_argument('--out', type=Path, required=True);rp.add_argument('--engine', choices=('numpy', 'compiled'), default='numpy')
    a = p.parse_args()
    if not __debug__ or sys.byteorder != "little":
        raise ValueError("requires ordinary little-endian Python, not -O")
    root = a.components.resolve()
    pinned = {
        "generic-sparse-plane-sampler/sparse_plane_sampler.py": "f23dc13f4c15b869e06b396e8e0326f0a73df1822dbe78bba383702c1e7e655f",
        "generic-sparse-plane-sampler/strict_generic_plane.py": "ebecd64e04d3a03a461da4d0c2d8a7313b111fe21380f236ba038549a914d76f",
    }
    if a.operation == "render" and a.engine == "compiled":
        pinned.update({
            "guarded-compiled-renderer/guarded_compiled_adapter.py": "d440f0968f0928882594c19971ccc00a4816c484a25aa3afddada903b447151e",
            "guarded-compiled-renderer/strict_guarded_compiled_plane.py": "4f9d45aa07a1c53af15c365d0001a1eb0384fe25f36ef4d4f410bab402e16ecd",
        })
    trusted = {}
    def read_components():
        data = {}
        for fname, expected in pinned.items():
            fp = root / fname
            if fp.is_symlink() or not fp.is_file() or fp.stat().st_size > 65536:
                raise ValueError(f'pinned component unavailable: {fname}')
            content = fp.read_bytes()
            if hashlib.sha256(content).hexdigest() != expected:
                raise ValueError(f'pinned component identity differs: {fname}')
            data[fname] = content
        return data
    trusted = read_components()
    # Never normal-import the checked component via directory search or pycache.
    for fname, content in trusted.items():
        name = Path(fname).stem
        if name in sys.modules:
            raise ValueError(f'component unexpectedly already imported: {name}')
        mod = types.ModuleType(name)
        mod.__file__ = str(root / fname)
        sys.modules[name] = mod
        exec(compile(content, mod.__file__, 'exec'), mod.__dict__)
    sg = sys.modules['strict_generic_plane']
    core = root / 'generic-sparse-plane-sampler' / 'sparse_plane_sampler.py'
    manifest_bytes, manifest_sig = sg.read_stable(a.batches, sg.MAX_JSON)
    manifest = sg.fields(sg.strict_json(manifest_bytes, 'batch manifest'), ('schema', 'arrays'), 'batch manifest')
    sg.need(manifest['schema'] == 'stored-zyx-npy-batches-v1', 'unsupported batch manifest')
    refs = manifest['arrays']
    sg.need(type(refs) is list and 0 < len(refs) <= sg.MAX_BATCHES, 'invalid batch count')
    cap = sg.MAX_BATCH_POINTS * 3 * 8 + 65536
    # Hash-bound serialized arrays; no arbitrary Python code as the caller's batch factory.
    checked = []
    for ref in refs:
        sg.fields(ref, ('path', 'sha256'), 'coordinate array')
        path = sg.local_path(ref['path'], a.batches.parent)
        checked.append((path, sg.digest(ref['sha256'], 'coordinate array')))
    def factory():
        sg.need(sg.read_stable(a.batches, sg.MAX_JSON) == (manifest_bytes, manifest_sig), 'batch manifest changed')
        for path, digest in checked:
            raw, _ = sg.read_stable(path, cap)
            sg.need(sg.HB(raw) == digest, 'coordinate NPY SHA mismatch')
            gg = io.BytesIO(raw)
            ver = np.lib.format.read_magic(gg)
            sg.need(ver in ((1, 0), (2, 0)), 'only plain NPY v1/v2 supported')
            header = np.lib.format.read_array_header_1_0 if ver == (1, 0) else np.lib.format.read_array_header_2_0
            shape, _, dtype = header(gg, max_header_size=10000)
            sg.need(len(shape) >= 2 and shape[-1] == 3 and all(type(x) is int and x > 0 for x in shape) and dtype.kind == 'f' and dtype.itemsize in (4, 8), 'invalid coordinate NPY header')
            sg.need(math.prod(shape) // 3 <= sg.MAX_BATCH_POINTS and math.prod(shape) * dtype.itemsize == len(raw) - gg.tell(), 'NPY shape / payload mismatch or oversize')
            gg.seek(0)
            array = np.load(gg, allow_pickle=False)
            sg.need(type(array) is np.ndarray and gg.tell() == len(raw), 'exact plain single NPY required')
            # strict API independently checks dtype, shape, finite values and every donor.
            yield array
    provenance = {
        'batch_manifest_sha256': sg.HB(manifest_bytes),
        'ordered_npy_sha256': [h for _, h in checked],
        'checked_component_sha256': pinned,
        'no_external_transport_or_authority_claim': True,
    }
    if a.operation == 'plan':
        sg.need(a.plan.parent.is_dir() and not a.plan.exists() and not a.plan.is_symlink(), 'plan destination must be new')
        with tempfile.TemporaryDirectory(prefix='.generic-cli-plan-', dir=a.plan.parent) as temp:
            stage = Path(temp) / 'plan.json'
            plan, digest = sg.write_plan(a.request, factory, stage, core)
            sg.need(read_components() == trusted, 'component changed before publication')
            sg.need(sg.read_stable(a.batches, sg.MAX_JSON) == (manifest_bytes, manifest_sig), 'batch manifest changed')
            with a.plan.open('xb') as f:
                f.write(stage.read_bytes())
        result = {'plan_sha256': digest, 'samples': plan['total_samples'], 'exact_partial_bytes': plan['exact_partial_bytes'], 'whole_same_keys_logical_bytes': plan['logical_full_same_keys_bytes'], 'no_network': True, 'cli_input_provenance': provenance}
    else:
        if a.engine == 'compiled':
            import vc_reader
            import vc_reader._reader as extension
            from vc_reader.reader import open_zarr, ZarrReader
            sg.need(vc_reader.__version__ == '0.1.0', 'compiled vc_reader 0.1.0 expected')
            sg.need(tuple(inspect.signature(open_zarr).parameters) == ('location', 'kwargs') and tuple(inspect.signature(ZarrReader.read_points).parameters) == ('self','points') and tuple(inspect.signature(ZarrReader.sample).parameters) == ('self','points','order','dtype','coordinate_origin') and tuple(inspect.signature(ZarrReader.close).parameters) == ('self',), 'native API signature differs from tested ABI')
            provenance['native_extension_sha256'] = hashlib.sha256(Path(extension.__file__).read_bytes()).hexdigest()
            provenance['native_binding_sha256'] = hashlib.sha256(Path(inspect.getsourcefile(ZarrReader)).read_bytes()).hexdigest()
            provenance['native_version'] = vc_reader.__version__
            engine = sys.modules['strict_guarded_compiled_plane']
        else:
            engine = sg
        provenance['engine'] = a.engine
        sg.need(a.out.parent.is_dir() and not a.out.exists() and not a.out.is_symlink(), 'output destination must be new')
        with tempfile.TemporaryDirectory(prefix='.generic-cli-render-', dir=a.out.parent) as temp:
            stage = Path(temp) / 'result'
            result = engine.render(a.request, factory, a.plan, a.inventory, stage, core)
            sg.need(read_components() == trusted, 'component changed before publication')
            sg.need(sg.read_stable(a.batches, sg.MAX_JSON) == (manifest_bytes, manifest_sig), 'batch manifest changed')
            with (stage / 'CLI-INPUT-COMPONENTS.json').open('xb') as f:
                f.write(sg.canon(provenance))
            sg.need(not a.out.exists() and not a.out.is_symlink(), 'output destination appeared concurrently')
            stage.rename(a.out)
        result['cli_input_provenance'] = provenance

    print(json.dumps(result, indent=2, allow_nan=False))

if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, TypeError, ImportError) as exc:
        print(f'FAILED: {exc}', file=sys.stderr)
        sys.exit(2)
