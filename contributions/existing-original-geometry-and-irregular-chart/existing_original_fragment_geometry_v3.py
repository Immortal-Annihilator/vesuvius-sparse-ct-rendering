"""Geometry-only selection for already-authorized uncompressed scanner originals.

No network, no scanner values, no score or model inputs. The caller must separately
establish lawful source custody, exact layout, source/geometry roles, and prior scopes.
Covered storage does not establish papyrus, a writing face, or ink. Coordinates are
native XYZ; array shape and chunk indices are stored ZYX. The native voxel-center
convention is (native + .5) / 2**level - .5. No crossing missing source or geometry.
"""
from dataclasses import dataclass
from itertools import product
import numpy as np
from scipy.ndimage import label

CORNERS = np.asarray(list(product((0, 1), repeat = 3)), dtype = np.int64)


def _literal_int(value, name, minimum = None):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)):
        raise TypeError(f'{name} must be a literal integer')
    value = int(value)
    if minimum is not None and value < minimum:
        raise ValueError(f'{name} below minimum')
    if value > np.iinfo(np.int64).max or value < np.iinfo(np.int64).min:
        raise ValueError(f'{name} outside int64')
    return value


def _int_array(value, name, shape = None):
    # np.asarray([True, 1]) would silently cast bool to integer, so check the
    # actual values first for non-array metadata. ndarray dtype must be literal.
    if isinstance(value, np.ndarray):
        a = value
        if a.dtype.kind not in 'iu':
            raise TypeError(f'{name} must contain literal integers')
        if a.dtype.kind == 'u' and a.size and int(np.max(a)) > np.iinfo(np.int64).max:
            raise ValueError(f'{name} outside int64')
        a = a.astype(np.int64, copy = False)
    else:
        raw = np.asarray(value, dtype = object)
        a = np.asarray([_literal_int(v, name) for v in raw.flat], dtype = np.int64).reshape(raw.shape)
    if shape is not None and a.shape != shape:
        raise ValueError(f'{name} wrong shape')
    return a


def _real_array(value, name):
    if not isinstance(value, np.ndarray):
        raw = np.asarray(value, dtype = object)
        if any(isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, float, np.integer, np.floating)) for v in raw.flat):
            raise TypeError(f'{name} must contain literal real numbers')
    a = np.asarray(value)
    if a.dtype.kind not in 'iuf':
        raise TypeError(f'{name} must contain real numerical coordinates')
    return a.astype(np.float64, copy = False)


def _shape_zyx(value):
    a = _int_array(value, 'shape_zyx', (3,))
    if np.any(a <= 0) or int(a[0]) * int(a[1]) * int(a[2]) > np.iinfo(np.int64).max:
        raise ValueError('invalid shape or voxel-ID overflow')
    return a


def _positive_real(value, name):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, float, np.integer, np.floating)):
        raise TypeError(f'{name} must be real')
    if not np.isfinite(value) or value <= 0:
        raise ValueError(f'{name} must be finite and positive')
    return float(value)


def _unit_geometry(q, n, active = None):
    # Native offset schedule assumes physical unit normal length, not an arbitrary
    # displacement vector. Unknown/inactive geometry remains explicit holes.
    if q.ndim < 1 or q.shape != n.shape or q.shape[-1] != 3:
        raise ValueError('incompatible geometry shape')
    if active is not None:
        q = q[active]; n = n[active]
    if not np.isfinite(q).all() or not np.isfinite(n).all():
        raise ValueError('nonfinite active camera geometry')
    if np.any(np.abs(np.linalg.norm(n, axis = -1) - 1.) > 1e-8):
        raise ValueError('active camera normals must be unit vectors')


def _strict_active_cell_vertices(p, mask):
    if not mask.any():
        return
    a, b = p.shape[:2]
    v = np.zeros((a, b), bool)
    v[:-1, :-1] |= mask; v[:-1, 1:] |= mask
    v[1:, :-1] |= mask; v[1:, 1:] |= mask
    c = p[v]
    if not np.isfinite(c).all() or np.any(c < 0) or np.any(~(c > 0).any(-1)):
        raise ValueError('invalid active component vertex')


@dataclass(frozen = True)
class PlaneInterval:
    """One previously authenticated stored interval; not authentication itself."""
    zyx: tuple[int, int, int]
    start: int
    stop: int

    def __post_init__(self):
        v = _int_array(self.zyx, 'zyx', (3,))
        start = _literal_int(self.start, 'start', 0)
        stop = _literal_int(self.stop, 'stop', 1)
        if np.any(v < 0) or start >= stop:
            raise ValueError('invalid stored interval')
        object.__setattr__(self, 'zyx', tuple(map(int, v)))
        object.__setattr__(self, 'start', start)
        object.__setattr__(self, 'stop', stop)

    @classmethod
    def from_inclusive_byte_range(cls, zyx, begin, end, chunk = 128):
        chunk = _literal_int(chunk, 'chunk', 1)
        begin = _literal_int(begin, 'begin', 0)
        end = _literal_int(end, 'end', 0)
        key = _int_array(zyx, 'zyx', (3,))
        plane_bytes = chunk * chunk
        if not (0 <= begin <= end < chunk ** 3 and begin % plane_bytes == 0
                and (end + 1) % plane_bytes == 0):
            raise ValueError('only exact whole-Z-plane uint8 intervals supported')
        return cls(tuple(map(int, key)), begin // plane_bytes, (end + 1) // plane_bytes)


class PlaneCoverage:
    """Exact union of covered stored planes; no body or role access performed."""
    def __init__(self, shape_zyx, intervals, chunk = 128):
        self.shape = _shape_zyx(shape_zyx)
        self.chunk = _literal_int(chunk, 'chunk', 1)
        self.chunk_shape = (self.shape - 1) // self.chunk + 1
        if int(self.chunk_shape[0]) * int(self.chunk_shape[1]) * int(self.chunk_shape[2]) * self.chunk > np.iinfo(np.int64).max:
            raise ValueError('stored plane-ID overflow')
        covered = set()
        for r in intervals:
            if not isinstance(r, PlaneInterval):
                raise TypeError('PlaneInterval required')
            z, y, x = r.zyx
            if not (0 <= z < self.chunk_shape[0] and 0 <= y < self.chunk_shape[1]
                    and 0 <= x < self.chunk_shape[2] and 0 <= r.start < r.stop <= self.chunk):
                raise ValueError('interval outside exact stored chunk layout')
            base = ((z * self.chunk_shape[1] + y) * self.chunk_shape[2] + x) * self.chunk
            covered.update(range(base + r.start, base + r.stop))
        self.ids = np.asarray(sorted(covered), dtype = np.int64)

    def stored_plane_ids(self, zyx):
        p = _int_array(zyx, 'stored_zyx')
        if p.ndim < 1 or p.shape[-1] != 3:
            raise ValueError('stored_zyx must end in three coordinates')
        if np.any((p < 0) | (p >= self.shape)):
            raise ValueError('stored coordinate outside logical shape')
        a = p // self.chunk
        return ((a[..., 0] * self.chunk_shape[1] + a[..., 1]) * self.chunk_shape[2]
                + a[..., 2]) * self.chunk + p[..., 0] % self.chunk

    def has(self, zyx):
        p = _int_array(zyx, 'stored_zyx')
        if p.ndim < 1 or p.shape[-1] != 3:
            raise ValueError('stored_zyx must end in three coordinates')
        within = ((p >= 0) & (p < self.shape)).all(-1)
        if not len(self.ids):
            return np.zeros(within.shape, bool)
        i = self.stored_plane_ids(p[within])
        j = np.searchsorted(self.ids, i)
        result = np.zeros(within.shape, bool)
        result[within] = (j < len(self.ids)) & (self.ids[np.minimum(j, len(self.ids) - 1)] == i)
        return result


def native_centered_stored_zyx(q_xyz, n_xyz, offset_native, level):
    q = _real_array(q_xyz, 'native XYZ')
    n = _real_array(n_xyz, 'normal XYZ')
    level = _literal_int(level, 'level', 0)
    if level > 62 or not isinstance(offset_native, (int, float, np.integer, np.floating)) or isinstance(offset_native, (bool, np.bool_)) or not np.isfinite(offset_native):
        raise ValueError('invalid level/offset')
    _unit_geometry(q, n)
    with np.errstate(over = 'ignore', invalid = 'ignore'):
        f = ((q + offset_native * n)[..., ::-1] + 0.5) / (2 ** int(level)) - 0.5
    if not np.isfinite(f).all():
        raise ValueError('nonfinite native-to-stored coordinates')
    return f


def all_depth_coverage(q_xyz, normals_xyz, valid, depths_native, level, coverage):
    """Return [depth, site] actual all-eight addressability, including zero-weight taps.

    Invalid geometry is never snapped or filled. Unknown coverage is not an empty voxel.
    Caller chooses physically fixed depth offsets before examining any CT values.
    """
    q = _real_array(q_xyz, 'native XYZ')
    n = _real_array(normals_xyz, 'normal XYZ')
    mask = np.asarray(valid)
    if mask.dtype.kind != 'b':
        raise TypeError('valid mask must be literal bool')
    if q.ndim < 1 or q.shape != n.shape or q.shape[:-1] != mask.shape or q.shape[-1] != 3:
        raise ValueError('incompatible geometry mask')
    _unit_geometry(q, n, mask)
    k = np.flatnonzero(mask.ravel())
    q = q.reshape(-1, 3)[k]; n = n.reshape(-1, 3)[k]
    depths = _real_array(depths_native, 'depth offsets')
    if depths.ndim != 1 or not len(depths) or not np.isfinite(depths).all():
        raise ValueError('finite nonempty depth schedule required')
    out = np.zeros((len(depths), mask.size), bool)
    if not isinstance(coverage, PlaneCoverage):
        raise TypeError('validated PlaneCoverage required')
    for i, d in enumerate(depths):
        f = native_centered_stored_zyx(q, n, d, level)
        within = ((f >= 0) & (f < coverage.shape - 1)).all(-1)
        coords = np.floor(f[within]).astype(np.int64)
        good = np.ones(len(coords), bool)
        for corner in CORNERS:
            good &= coverage.has(coords + corner)
        out[i, k[within]] = good
    return out.reshape((len(depths), *mask.shape))


def chart_regular_knots(xyz, pitch_mm, edge_range_mm = (0.05, 0.75), max_abs_uv_cos = 0.65):
    """Local geometric normals; no arbitrary normal across holes/boundary."""
    a = _real_array(xyz, 'chart XYZ')
    pitch_mm = _positive_real(pitch_mm, 'pitch_mm')
    if a.ndim != 3 or a.shape[-1] != 3 or min(a.shape[:2]) < 3:
        raise ValueError('invalid chart')
    valid = np.isfinite(a).all(-1) & (a >= 0).all(-1) & (np.sum(a * a, axis = -1) > 0)
    n = np.zeros_like(a); regular = np.zeros(valid.shape, bool)
    du = a[1:-1, 2:] - a[1:-1, :-2]; dv = a[2:, 1:-1] - a[:-2, 1:-1]
    u = du / np.maximum(np.linalg.norm(du, axis = -1, keepdims = True), 1e-12)
    v = dv / np.maximum(np.linalg.norm(dv, axis = -1, keepdims = True), 1e-12)
    cross = np.cross(u, v)
    n[1:-1, 1:-1] = cross / np.maximum(np.linalg.norm(cross, axis = -1, keepdims = True), 1e-12)
    inner = (valid[1:-1, 1:-1] & valid[1:-1, 2:] & valid[1:-1, :-2]
             & valid[2:, 1:-1] & valid[:-2, 1:-1])
    for neighbor in (a[1:-1, :-2], a[1:-1, 2:], a[:-2, 1:-1], a[2:, 1:-1]):
        e = np.linalg.norm(a[1:-1, 1:-1] - neighbor, axis = -1) * pitch_mm
        inner &= (e >= edge_range_mm[0]) & (e <= edge_range_mm[1])
    inner &= (np.abs(np.sum(u * v, -1)) <= max_abs_uv_cos) & (np.linalg.norm(cross, axis = -1) > .25)
    regular[1:-1, 1:-1] = inner
    return valid, regular, n


def complete_regular_cells(xyz, all_depth_addressed_knots, pitch_mm,
                           native_edge_range = (8., 42.), min_normal_dot = .9, max_abs_uv_cos = .65):
    """Two diagonal triangle orientations, adjacent normal consistency, measured corners only."""
    q = _real_array(xyz, 'chart XYZ')
    a0 = np.asarray(all_depth_addressed_knots)
    pitch_mm = _positive_real(pitch_mm, 'pitch_mm')
    if a0.dtype.kind != 'b' or q.ndim != 3 or q.shape[-1] != 3 or q.shape[:2] != a0.shape:
        raise ValueError('invalid chart/coverage')
    c = np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, :-1], q[1:, 1:]], -2)
    v = a0[:-1, :-1] & a0[:-1, 1:] & a0[1:, :-1] & a0[1:, 1:]
    _strict_active_cell_vertices(q, v)
    a, b, d, e = np.moveaxis(c, -2, 0)
    norm = lambda x: np.linalg.norm(x, axis = -1)
    length = np.stack([norm(x) for x in (b - a, e - d, d - a, e - b)])
    tri = np.stack([np.cross(b - a, d - a), np.cross(e - d, e - b),
                    np.cross(b - a, e - a), np.cross(e - a, d - a)])
    magnitude = norm(tri)
    area = (magnitude[0] + magnitude[1]) * .5 * pitch_mm ** 2
    tri /= np.maximum(magnitude, 1e-12)[..., None]
    mutual = np.ones(v.shape, float)
    for i in range(4):
        for j in range(i + 1, 4):
            mutual = np.minimum(mutual, (tri[i] * tri[j]).sum(-1))
    uv = np.abs(((b - a) * (d - a)).sum(-1)) / np.maximum(norm(b - a) * norm(d - a), 1e-12)
    regular = (v & np.isfinite(c).all((-1, -2)) & (length.min(0) >= native_edge_range[0])
               & (length.max(0) <= native_edge_range[1]) & (magnitude.min(0) > 1e-6)
               & (mutual >= min_normal_dot) & (uv <= max_abs_uv_cos))
    n = tri.sum(0); n /= np.maximum(norm(n), 1e-12)[..., None]
    bad = np.zeros_like(regular)
    for axis in (0, 1):
        t = [slice(None)] * 2; s = t.copy(); t[axis] = slice(None, -1); s[axis] = slice(1, None)
        t = tuple(t); s = tuple(s)
        flag = ((n[t] * n[s]).sum(-1) < min_normal_dot) & regular[t] & regular[s]
        bad[t] |= flag; bad[s] |= flag
    return regular & ~bad, np.where(np.isfinite(area), area, 0.)


def largest_connected_component(regular_cells, area_mm2):
    """Fixed largest four-neighbor area component; never rerank a source failure."""
    mask = np.asarray(regular_cells); area = _real_array(area_mm2, 'area_mm2')
    if mask.dtype.kind != 'b' or mask.ndim != 2 or mask.shape != area.shape or not np.isfinite(area).all() or np.any(area < 0) or np.any(area[mask] <= 0):
        raise ValueError('invalid cell area')
    lab, count = label(mask)
    weights = np.bincount(lab.ravel(), weights = area.ravel(), minlength = count + 1)
    weights[0] = 0.; i = int(np.argmax(weights))
    chosen = lab == i if count else np.zeros_like(mask)
    return chosen, int(count), float(weights[i])


def true_complete_fragment_witness(xyz, cell_mask, pitch_mm, min_chords_mm = (2.5, 2.0),
                                   min_cell_hw = (6, 7)):
    """Count complete true endpoint rectangle witnesses; does not define a render crop."""
    q = _real_array(xyz, 'chart XYZ'); m = np.asarray(cell_mask)
    pitch_mm = _positive_real(pitch_mm, 'pitch_mm')
    if m.dtype.kind != 'b' or m.ndim != 2 or q.shape != (m.shape[0] + 1, m.shape[1] + 1, 3):
        raise ValueError('invalid fixed component geometry')
    min_cell_hw = tuple(_int_array(min_cell_hw, 'minimum cell size', (2,)))
    if min(min_cell_hw) <= 0:
        raise ValueError('minimum cell size must be positive')
    chords = _real_array(min_chords_mm, 'minimum physical chords')
    if chords.shape != (2,) or not np.isfinite(chords).all() or np.any(chords <= 0):
        raise ValueError('invalid minimum physical chords')
    _strict_active_cell_vertices(q, m)
    if not m.any():
        return 0, None
    n = 0; best = None
    for tr in (False, True):
        g = q.transpose(1, 0, 2) if tr else q; a = m.T if tr else m
        pos = np.argwhere(a); y0, x0 = pos.min(0); y1, x1 = pos.max(0) + 1
        a = a[y0:y1, x0:x1]; g = g[y0:y1 + 1, x0:x1 + 1]
        hmax, wmax = a.shape
        integral = np.pad(np.cumsum(np.cumsum(a.astype(np.int64),axis = 0),axis = 1), ((1, 0), (1, 0)))
        for h in range(min_cell_hw[0], hmax + 1):
            for w in range(min_cell_hw[1], wmax + 1):
                local = integral[h:, w:] - integral[:-h, w:] - integral[h:, :-w] + integral[:-h, :-w]
                for y, x in zip(*np.where(local == h * w)):
                    p = g[y:y + h + 1, x:x + w + 1]
                    width = float(np.linalg.norm(p[:, -1] - p[:, 0], axis = -1).min() * pitch_mm)
                    height = float(np.linalg.norm(p[-1] - p[0], axis = -1).min() * pitch_mm)
                    if not np.isfinite(width) or not np.isfinite(height):
                        raise ValueError('nonfinite actual chord')
                    if width < chords[0] or height < chords[1]:
                        continue
                    n += 1
                    if best is None or h * w > best['cell_area']:
                        best = {'witness_only_transposed': tr, 'witness_YXHW': [int(y + y0), int(x + x0), h, w],
                                'true_min_chords_mm': [width, height], 'cell_area': h * w}
    return n, best


def dense_component_camera(xyz, fixed_cell_mask, subcells = 5):
    """Entire frozen component, no surface crop around marks; holes explicit in UV."""
    p = _real_array(xyz, 'chart XYZ'); m = np.asarray(fixed_cell_mask)
    subcells = _literal_int(subcells, 'subcells', 1)
    if m.dtype.kind != 'b' or m.ndim != 2 or p.shape != (m.shape[0] + 1, m.shape[1] + 1, 3) or not m.any():
        raise ValueError('invalid component')
    _strict_active_cell_vertices(p, m)
    ids = np.argwhere(m); y0, x0 = ids.min(0); y1, x1 = ids.max(0) + 1
    ix, iy = ids.T; a = p[ix, iy]; b = p[ix, iy + 1]; c = p[ix + 1, iy]; d = p[ix + 1, iy + 1]
    q = []; n = []; out = []
    for iu, iv in product(range(subcells), repeat = 2):
        u = (iu + .5) / subcells; v = (iv + .5) / subcells
        qq = (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v
        dx = (b - a) * (1 - v) + (d - c) * v; dy = (c - a) * (1 - u) + (d - b) * u
        nn = np.cross(dx, dy); length = np.linalg.norm(nn, axis = -1)
        if np.any(length <= 0) or not np.isfinite(qq).all() or not np.isfinite(nn).all():
            raise ValueError('degenerate/invalid fixed component geometry')
        q.append(qq); n.append(nn / length[:, None])
        out.append(np.column_stack([(ix - y0) * subcells + iv, (iy - x0) * subcells + iu]))
    canvas = (int((y1 - y0) * subcells), int((x1 - x0) * subcells))
    return np.concatenate(q), np.concatenate(n), np.concatenate(out), canvas


def exact_voxel_donor_union(q_xyz, n_xyz, depths_native, level, shape_zyx, coverage = None,
                           all_eight = True):
    """Unique integer native-grid voxel IDs over one fixed camera; no intensity reads.

    If coverage is supplied, use only genuine all-eight addressed camera samples.
    No coverage filter means a necessary planned footprint (including unaddressed).
    Nonzero-weight mode is useful only for faithfully reproducing old actual readers
    whose interpolation explicitly did not touch zero-weight donor coordinates.
    """
    q = _real_array(q_xyz, 'native XYZ')
    n = _real_array(n_xyz, 'normal XYZ')
    _unit_geometry(q, n)
    q = q.reshape(-1, 3); n = n.reshape(-1, 3)
    shape = _shape_zyx(shape_zyx)
    if coverage is not None and (not isinstance(coverage, PlaneCoverage) or not np.array_equal(coverage.shape, shape)):
        raise ValueError('coverage shape mismatch')
    depths = _real_array(depths_native, 'depth offsets')
    if depths.ndim != 1 or not len(depths) or not np.isfinite(depths).all():
        raise ValueError('finite nonempty depth schedule required')
    if not isinstance(all_eight, (bool, np.bool_)):
        raise TypeError('all_eight must be literal boolean')
    hits = []
    for d in depths:
        f = native_centered_stored_zyx(q, n, d, level)
        inside = ((f >= 0) & (f < shape - 1)).all(-1)
        f = f[inside]; low = np.floor(f).astype(np.int64); frac = f - low
        valid = ((low >= 0) & (low + 1 < shape)).all(-1)
        if coverage is not None:
            for c in CORNERS:
                valid &= coverage.has(low + c)
        low = low[valid]; frac = frac[valid]
        block = []
        for c in CORNERS:
            zz = low + c
            if not all_eight:
                zz = zz[np.prod(np.where(c, frac, 1 - frac), axis = -1) > 0]
            block.append((zz[:, 0] * shape[1] + zz[:, 1]) * shape[2] + zz[:, 2])
        hits.append(np.unique(np.concatenate(block)))
    return np.unique(np.concatenate(hits)) if hits else np.empty(0, np.int64)


def donor_exposure_overlap(old_ids, new_ids):
    """Exact voxel overlap, not physical identity, training/role or scientific independence."""
    old = np.unique(_int_array(old_ids, 'old voxel IDs')); new = np.unique(_int_array(new_ids, 'new voxel IDs'))
    if np.any(old < 0) or np.any(new < 0):
        raise ValueError('negative voxel ID')
    both = np.intersect1d(old, new, assume_unique = True)
    return {'old_union_count': len(old), 'new_union_count': len(new), 'shared_union_count': len(both),
            'shared_new_fraction': float(len(both) / len(new)) if len(new) else None}
