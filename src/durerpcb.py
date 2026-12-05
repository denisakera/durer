"""Turn Durer's etching into printed-circuit copper.

The scan's ink becomes front copper. Cuts (erased seams) split the single connected
etching into islands (nets). Pads, front traces (with clearance halos) and back traces
connect components. Everything is verified electrically before export.
Coordinates everywhere are full-image pixels of DP815897.jpg (x right, y down).
"""
import os, math, json, zipfile
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root
SRC = os.path.join(ROOT, 'DP815897.jpg')
PX_MM = 321.0 / 3574          # mm per pixel (plate width 321 mm over 3574 px)
MM_PX = 1.0 / PX_MM
CROP = (100, 95, 3700, 2545)  # board outline in image px (x0, y0, x1, y1)
INK_T = 125                   # grey threshold: below = ink = copper (matches the print's tonal weight)

KERF = 0.45       # mm, width of a cut seam
HALO = 0.4        # mm, clearance erased around foreign pads / front traces
TOP_W = 0.5       # mm, front trace width
BOT_W = 0.45      # mm, back trace width
BOT_CLR = 0.3     # mm, back clearance
MIN_SPACING = 0.3 # mm, verified on the front

def mm(v): return v * MM_PX
def px_i(v_mm): return max(1, int(round(v_mm * MM_PX)))

FOOTPRINTS = {
    # kind: (pins [(name, x_mm, y_mm)], pad_dia, drill, body)  body: ('rect', w, h) | ('circle', r) | ('rect', w, h, dx, dy)
    'TO92':  ([('1', -2.54, 0), ('2', 0, 0), ('3', 2.54, 0)], 1.6, 0.8, ('circle', 2.6, 0, -1.0)),
    'AXIAL': ([('1', -5.08, 0), ('2', 5.08, 0)], 1.8, 0.9, ('rect', 6.4, 2.5)),
    'LED5':  ([('A', -1.27, 0), ('K', 1.27, 0)], 1.8, 0.9, ('circle', 2.6, 0, 0)),
    'CAP':   ([('1', -1.27, 0), ('2', 1.27, 0)], 1.6, 0.8, ('rect', 4.6, 2.6)),
    'ECAP':  ([('+', -1.27, 0), ('-', 1.27, 0)], 1.6, 0.8, ('circle', 2.6, 0, 0)),
    'WIRE2': ([('1', -2.54, 0), ('2', 2.54, 0)], 1.9, 1.1, ('rect', 7.5, 3.0)),
    'VIA':   ([('1', 0, 0)], 1.5, 0.7, None),
    'WIRE2W': ([('1', -3.81, 0), ('2', 3.81, 0)], 1.9, 1.1, ('rect', 10.0, 3.0)),
    'TACT':  ([('1', -3.25, -2.25), ('2', 3.25, -2.25), ('3', -3.25, 2.25), ('4', 3.25, 2.25)], 1.6, 1.0, ('rect', 6.2, 6.2)),
}
def dip(n):
    pins = []; half = n // 2
    for k in range(half):
        pins.append((str(k + 1), -(half - 1) * 1.27 + 2.54 * k, 3.81))
    for k in range(half):
        pins.append((str(half + k + 1), (half - 1) * 1.27 - 2.54 * k, -3.81))
    return (pins, 1.6, 0.8, ('rect', half * 2.54 + 1.0, 6.6))
FOOTPRINTS['DIP8'] = dip(8); FOOTPRINTS['DIP16'] = dip(16); FOOTPRINTS['DIP14'] = dip(14)
# 0.56" 7-segment, 10 pins, pin 1 bottom-left, rows 15.24 apart
_seg = [(str(k + 1), -5.08 + 2.54 * k, 7.62) for k in range(5)] + [(str(6 + k), 5.08 - 2.54 * k, -7.62) for k in range(5)]
FOOTPRINTS['SEG7'] = (_seg, 1.6, 0.8, ('rect', 12.7, 19.0))

class Net:
    def __init__(self, name, nid):
        self.name, self.id, self.seeds, self.label = name, nid, [], None

class Pad:
    __slots__ = ('ref', 'pin', 'net', 'x', 'y', 'dia', 'drill', 'merge', 'stitch')
    def __init__(self, ref, pin, net, x, y, dia, drill):
        self.ref, self.pin, self.net, self.x, self.y, self.dia, self.drill = ref, pin, net, x, y, dia, drill
        self.merge, self.stitch = None, None

class Part:
    def __init__(self, ref, kind, value, x, y, rot, pins):
        self.ref, self.kind, self.value, self.x, self.y, self.rot, self.pins = ref, kind, value, x, y, rot, pins
        self.pads = []
    def local_to_px(self, lx, ly):
        a = math.radians(self.rot)
        rx = lx * math.cos(a) - ly * math.sin(a); ry = lx * math.sin(a) + ly * math.cos(a)
        return self.x + rx * MM_PX, self.y + ry * MM_PX

class Board:
    def __init__(self, name, title, outdir):
        self.name, self.title, self.outdir = name, title, outdir
        os.makedirs(outdir, exist_ok=True)
        self.nets, self.pads, self.parts = {}, [], []
        self.cut_polys, self.top_traces, self.bot_traces = [], [], []
        self.notes = []
        self.gray = np.array(Image.open(SRC).convert('L'))
        self.H, self.W = self.gray.shape
        self.ink0 = self._base_ink()
        self.cutmask = np.zeros_like(self.ink0, np.uint8)
    # ---------- base ----------
    def _base_ink(self):
        cache = os.path.join(ROOT, 'src', '_ink_cache.npy')
        if os.path.exists(cache): return np.load(cache)
        ink = (self.gray < INK_T).astype(np.uint8)
        ink = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
        n, lab, stats, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
        small = np.zeros(n, bool); small[1:] = stats[1:, cv2.CC_STAT_AREA] < 12
        ink[small[lab]] = 0
        # nothing outside the board outline
        m = np.zeros_like(ink); m[CROP[1]:CROP[3], CROP[0]:CROP[2]] = 1; ink &= m
        ink = ink.astype(bool); np.save(cache, ink); return ink
    # ---------- design primitives ----------
    def net(self, name):
        if name not in self.nets: self.nets[name] = Net(name, len(self.nets) + 1)
        return self.nets[name]
    def seed(self, name, xy): self.net(name).seeds.append(xy)
    def cut(self, pts, closed=False, kerf=KERF):
        self.cut_polys.append((np.array(pts, np.int32), closed, kerf))
    def island(self, name, poly, seeds, kerf=KERF):
        self.cut(poly, closed=True, kerf=kerf)
        for s in seeds: self.seed(name, s)
    def part(self, ref, kind, value, xy, rot, pins, pad_dia=None, drill=None):
        fp = FOOTPRINTS[kind]; p = Part(ref, kind, value, xy[0], xy[1], rot, pins)
        for (pn, lx, ly) in fp[0]:
            if pn not in pins: raise KeyError(f'{ref} pin {pn} has no net')
            x, y = p.local_to_px(lx, ly)
            pad = Pad(ref, pn, self.net(pins[pn]), x, y, pad_dia or fp[1], drill or fp[2])
            p.pads.append(pad); self.pads.append(pad)
        self.parts.append(p); return p
    def pad_of(self, ref, pin):
        for p in self.pads:
            if p.ref == ref and p.pin == str(pin): return p
        raise KeyError((ref, pin))
    def P(self, ref, pin):
        p = self.pad_of(ref, pin); return (p.x, p.y)
    def trace(self, net, pts, width=TOP_W, halo=True):
        pts = [self._pt(q) for q in pts]
        self.top_traces.append((self.net(net), pts, width, halo))
    def route(self, net, a, b, via=None, width=BOT_W):
        """Back-layer connection a->b; via = list of waypoints to force, else auto."""
        self.bot_traces.append((self.net(net), self._pt(a), self._pt(b), [self._pt(v) for v in (via or [])], width))
    def _pt(self, q):
        if isinstance(q, tuple) and len(q) == 2 and isinstance(q[0], str): return self.P(*q)
        return (float(q[0]), float(q[1]))
    # ---------- build ----------
    def build(self):
        H, W = self.H, self.W
        top = self.ink0.copy()
        # 1 cuts
        for pts, closed, kerf in self.cut_polys:
            cv2.polylines(self.cutmask, [pts.reshape(-1, 1, 2)], closed, 1, thickness=px_i(kerf), lineType=cv2.LINE_8)
        top &= ~self.cutmask.astype(bool)
        # 1b halo-less traces (stitches, buses) are part of the ink: drawn before labeling and before any halo,
        #    so a foreign halo may cut them but they can never short to a foreign pad
        pre = np.zeros((H, W), np.uint8)
        for net, pts, width, h in self.top_traces:
            if not h: cv2.polylines(pre, [np.array(pts, np.int32).reshape(-1, 1, 2)], False, 1, thickness=px_i(width))
        top |= pre.astype(bool)
        # 2 label islands and resolve seeds
        lab, n = ndimage.label(top, structure=np.ones((3, 3)))
        self.lab_cut = lab
        for net in self.nets.values():
            labs = set()
            for (x, y) in net.seeds:
                l = self._nearest_label(lab, x, y, 3.0)
                labs.add(l)
            if len(labs) > 1: self.notes.append(f'WARNING net {net.name}: seeds fall on {len(labs)} different islands {labs}')
            net.label = min(labs) if labs else None
        seen = {}
        for net in self.nets.values():
            if net.label is None: continue
            if net.label in seen: self.notes.append(f'ERROR nets {seen[net.label]} and {net.name} share island label {net.label}')
            seen[net.label] = net.name
        # 3 merge decision: a pad merges (no halo) when its own island's ink lies under it
        for pad in self.pads:
            net = pad.net
            if net.label is None: pad.merge = False; continue
            under = self._under(lab, pad)
            foreign = {n.label for n in self.nets.values() if n.label is not None and n.label != net.label}
            if net.label in under: pad.merge = True
            elif under & foreign: pad.merge = False   # on another net's island: halo, needs a back route
            else:
                # on a stray stroke or white paper: merge if the island is reachable by a stitch (checked again after halos)
                tgt = self._nearest_pixel(lab, net.label, pad.x, pad.y, 6.0)
                pad.merge = tgt is not None and self._stitch_ok(lab, net.label, (pad.x, pad.y), tgt)
            if not pad.merge: self.notes.append(f'note: pad {pad.ref}.{pad.pin} ({net.name}) sits on another island: halo + back route')
        # 4 halos
        halo = np.zeros((H, W), np.uint8)
        for pad in self.pads:
            if not pad.merge: cv2.circle(halo, (int(round(pad.x)), int(round(pad.y))), int(round((pad.dia / 2 + HALO) * MM_PX)), 1, -1)
        for net, pts, width, h in self.top_traces:
            if h: cv2.polylines(halo, [np.array(pts, np.int32).reshape(-1, 1, 2)], False, 1, thickness=px_i(width + 2 * HALO))
        self.halomask = halo
        top &= ~halo.astype(bool)
        # 4b after the halos, check every merge pad still touches its island; if a halo isolated its stroke, stitch it
        lab, n = ndimage.label(top, structure=np.ones((3, 3)))
        for net in self.nets.values():
            if not net.seeds: continue
            labs = [self._nearest_label(lab, x, y, 3.0) for (x, y) in net.seeds]
            net.label = min(labs)
        for pad in self.pads:
            if not pad.merge: continue
            if pad.net.label in self._under(lab, pad): continue
            tgt = self._nearest_pixel(lab, pad.net.label, pad.x, pad.y, 6.0)
            if tgt is not None and self._stitch_ok(lab, pad.net.label, (pad.x, pad.y), tgt): pad.stitch = tgt
            else: self.notes.append(f'WARNING pad {pad.ref}.{pad.pin} ({pad.net.name}) isolated by halos and no safe stitch found')
        # 5 front copper additions
        tt = np.zeros((H, W), np.uint8)
        for net, pts, width, h in self.top_traces:
            if h: cv2.polylines(tt, [np.array(pts, np.int32).reshape(-1, 1, 2)], False, 1, thickness=px_i(width))
        for pad in self.pads:
            if pad.stitch is not None:
                cv2.line(tt, (int(round(pad.x)), int(round(pad.y))), (int(pad.stitch[0]), int(pad.stitch[1])), 1, thickness=px_i(TOP_W))
        padmask = np.zeros((H, W), np.uint8)
        for pad in self.pads:
            cv2.circle(padmask, (int(round(pad.x)), int(round(pad.y))), int(round(pad.dia / 2 * MM_PX)), 1, -1)
        self.toptrace_mask = tt | pre
        top |= tt.astype(bool); top |= padmask.astype(bool)
        self.top = top; self.padmask = padmask
        # 6 back copper
        bot = np.zeros((H, W), np.uint8); owner = np.zeros((H, W), np.int16)
        for pad in self.pads:
            c = (int(round(pad.x)), int(round(pad.y))); r = int(round(pad.dia / 2 * MM_PX))
            cv2.circle(bot, c, r, 1, -1); cv2.circle(owner, c, r, pad.net.id, -1)
        self.bot_paths = []
        for net, a, b, via, width in self.bot_traces:
            path = self._route(owner, net, a, b, via, width)
            cv2.polylines(bot, [np.array(path, np.int32).reshape(-1, 1, 2)], False, 1, thickness=px_i(width))
            cv2.polylines(owner, [np.array(path, np.int32).reshape(-1, 1, 2)], False, net.id, thickness=px_i(width))
            self.bot_paths.append((net, path, width))
        self.bot = bot.astype(bool); self.bot_owner = owner
        # 7 verify
        self.verify()
    def _nearest_label(self, lab, x, y, rad_mm):
        r = int(rad_mm * MM_PX); H, W = lab.shape
        y0, y1 = max(0, int(y) - r), min(H, int(y) + r + 1); x0, x1 = max(0, int(x) - r), min(W, int(x) + r + 1)
        win = lab[y0:y1, x0:x1]
        if not win.any(): raise ValueError(f'no ink within {rad_mm} mm of seed {(x, y)}')
        yy, xx = np.nonzero(win); d = (yy + y0 - y) ** 2 + (xx + x0 - x) ** 2; k = np.argmin(d)
        return int(win[yy[k], xx[k]])
    def _under(self, lab, pad):
        r = int(pad.dia / 2 * MM_PX); H, W = lab.shape
        y0, y1 = max(0, int(pad.y) - r), min(H, int(pad.y) + r + 1); x0, x1 = max(0, int(pad.x) - r), min(W, int(pad.x) + r + 1)
        yy, xx = np.mgrid[y0:y1, x0:x1]; disc = (yy - pad.y) ** 2 + (xx - pad.x) ** 2 <= r * r
        return set(np.unique(lab[y0:y1, x0:x1][disc])) - {0}
    def _stitch_ok(self, lab, label, a, b):
        x0 = int(min(a[0], b[0])) - 8; y0 = int(min(a[1], b[1])) - 8; x1 = int(max(a[0], b[0])) + 9; y1 = int(max(a[1], b[1])) + 9
        m = np.zeros((y1 - y0, x1 - x0), np.uint8)
        cv2.line(m, (int(a[0]) - x0, int(a[1]) - y0), (int(b[0]) - x0, int(b[1]) - y0), 1, thickness=px_i(TOP_W))
        if (self.cutmask[y0:y1, x0:x1][m == 1]).any(): return False
        under = lab[y0:y1, x0:x1][m == 1]
        foreign = np.array(sorted({n.label for n in self.nets.values() if n.label is not None and n.label != label}), dtype=lab.dtype)
        return not np.isin(under, foreign).any()
    def _nearest_pixel(self, lab, label, x, y, rad_mm):
        r = int(rad_mm * MM_PX); H, W = lab.shape
        y0, y1 = max(0, int(y) - r), min(H, int(y) + r + 1); x0, x1 = max(0, int(x) - r), min(W, int(x) + r + 1)
        win = lab[y0:y1, x0:x1] == label
        if not win.any(): return None
        yy, xx = np.nonzero(win); d = (yy + y0 - y) ** 2 + (xx + x0 - x) ** 2; k = np.argmin(d)
        return (xx[k] + x0, yy[k] + y0)
    # ---------- back router ----------
    def _route(self, owner, net, a, b, via, width):
        if via:
            path = [a] + via + [b]
            if not self._clear(owner, net, path, width): self.notes.append(f'WARNING forced back route {net.name} {a}->{b} collides')
            return path
        (x1, y1), (x2, y2) = a, b
        cands = [[a, b], [a, (x2, y1), b], [a, (x1, y2), b]]
        for f in (0.5, 0.3, 0.7, 0.2, 0.8, 0.4, 0.6, 0.1, 0.9, 0.15, 0.85):
            xm = x1 + (x2 - x1) * f; ym = y1 + (y2 - y1) * f
            cands.append([a, (xm, y1), (xm, y2), b]); cands.append([a, (x1, ym), (x2, ym), b])
        for d in (2, 3, 4, 6, 8, 12, 16, 24, 32, 48):
            dp = mm(d)
            for s in (-1, 1):
                cands.append([a, (x1, y1 + s * dp), (x2, y1 + s * dp), b]); cands.append([a, (x1, y2 + s * dp), (x2, y2 + s * dp), b])
                cands.append([a, (x1 + s * dp, y1), (x1 + s * dp, y2), b]); cands.append([a, (x2 + s * dp, y1), (x2 + s * dp, y2), b])
                cands.append([a, (x1, y1 + s * dp), (x2 + s * dp, y1 + s * dp), (x2 + s * dp, y2), b])
                cands.append([a, (x1 + s * dp, y1), (x1 + s * dp, y2 + s * dp), (x2, y2 + s * dp), b])
        for path in cands:
            if self._clear(owner, net, path, width): return path
        self.notes.append(f'WARNING no clean back route for {net.name} {a}->{b}; drawn straight')
        return [a, b]
    def _clear(self, owner, net, path, width):
        pts = np.array(path, np.int32)
        x0, y0 = pts.min(0) - 30; x1, y1 = pts.max(0) + 30
        x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(self.W, x1), min(self.H, y1)
        m = np.zeros((y1 - y0, x1 - x0), np.uint8)
        cv2.polylines(m, [(pts - (x0, y0)).reshape(-1, 1, 2)], False, 1, thickness=px_i(width + 2 * BOT_CLR))
        own = owner[y0:y1, x0:x1]
        bad = (m == 1) & (own != 0) & (own != net.id)
        return not bad.any()
    # ---------- verification ----------
    def verify(self):
        labT, nT = ndimage.label(self.top, structure=np.ones((3, 3)))
        labB, nB = ndimage.label(self.bot, structure=np.ones((3, 3)))
        self.labT, self.labB = labT, labB
        parent = {}
        def find(u):
            while parent.setdefault(u, u) != u: parent[u] = parent[parent[u]]; u = parent[u]
            return u
        def union(u, v): parent[find(u)] = find(v)
        node_nets = {}
        for pad in self.pads:
            t = ('T', int(labT[int(round(pad.y)), int(round(pad.x))])); bnode = ('B', int(labB[int(round(pad.y)), int(round(pad.x))]))
            union(t, bnode); node_nets.setdefault(t, set()).add(pad.net.name)
        for net in self.nets.values():
            for (x, y) in net.seeds:
                t = ('T', self._nearest_label(labT, x, y, 3.0)); node_nets.setdefault(t, set()).add(net.name)
        groups = {}
        for node, ns in node_nets.items(): groups.setdefault(find(node), set()).update(ns)
        net_groups = {}
        for g, ns in groups.items():
            for nname in ns: net_groups.setdefault(nname, set()).add(g)
        ok = True; rep = []
        for nname, gs in sorted(net_groups.items()):
            if len(gs) > 1:
                ok = False; rep.append(f'OPEN  net {nname} is split into {len(gs)} groups')
                for g in gs:
                    members = [f'{p.ref}.{p.pin}' for p in self.pads if find(('T', int(labT[int(round(p.y)), int(round(p.x))]))) == g and p.net.name == nname]
                    seeds = [str(xy) for xy in self.nets[nname].seeds if find(('T', self._nearest_label(labT, xy[0], xy[1], 3.0))) == g]
                    rep.append(f'        group {g}: ' + ', '.join(members[:12]) + (' + seeds ' + ' '.join(seeds) if seeds else ''))
        for g, ns in groups.items():
            if len(ns) > 1: ok = False; rep.append(f'SHORT group {g} carries nets {sorted(ns)}')
        # net map on front copper for spacing check
        topnet = np.zeros(nT + 1, np.int16)
        for node, ns in node_nets.items():
            if node[0] == 'T' and len(ns) == 1: topnet[node[1]] = self.nets[next(iter(ns))].id
        # propagate through groups: every T label in a group gets the group's net
        for node in list(parent):
            if node[0] == 'T':
                g = find(node); ns = groups.get(g, set())
                if len(ns) == 1: topnet[node[1]] = self.nets[next(iter(ns))].id
        self.topnet = topnet[labT]
        k = int(round(MIN_SPACING * MM_PX)); ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1))
        viol = []
        for net in self.nets.values():
            m = (self.topnet == net.id).astype(np.uint8)
            if not m.any(): continue
            d = cv2.dilate(m, ker).astype(bool)
            other = (self.topnet != 0) & (self.topnet != net.id) & d
            if other.any():
                ys, xs = np.nonzero(other); viol.append((net.name, len(ys), int(xs.mean()), int(ys.mean())))
        if viol:
            ok = False
            for v in viol: rep.append(f'SPACING net {v[0]} within {MIN_SPACING} mm of another net: {v[1]} px near ({v[2]},{v[3]})')
        # strays
        assigned = set(np.unique(labT[self.topnet > 0]))
        sizes = ndimage.sum(self.top, labT, range(1, nT + 1))
        stray = [(int(s), i + 1) for i, s in enumerate(sizes) if (i + 1) not in assigned]
        stray.sort(reverse=True)
        big_stray = [s for s in stray if s[0] > mm(1) ** 2 * 3]
        rep.append(f'islands: {nT} front labels, {len(stray)} unassigned fragments, {len(big_stray)} larger than 3 mm^2, largest {stray[0][0] * PX_MM ** 2:.1f} mm^2' if stray else 'no stray fragments')
        objs = ndimage.find_objects(labT)
        for area, li in stray[:6]:
            sl = objs[li - 1]; rep.append(f'   stray {area * PX_MM ** 2:.1f} mm^2 at x {sl[1].start}-{sl[1].stop} y {sl[0].start}-{sl[0].stop}')
        # thin copper
        t8 = self.top.astype(np.uint8)
        opened = cv2.morphologyEx(t8, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))  # removes lines at most 2 px (0.18 mm) wide
        thin = (t8 == 1) & (opened == 0)
        rep.append(f'front copper {self.top[CROP[1]:CROP[3], CROP[0]:CROP[2]].mean() * 100:.1f}% of board; copper in lines <= 0.18 mm wide: {thin.sum() / max(1, self.top.sum()) * 100:.1f}% of copper')
        for nname in sorted(self.nets):
            rep.append(f'net {nname:8s} pads {sum(1 for p in self.pads if p.net.name == nname):2d} groups {len(net_groups.get(nname, []))}')
        # component bodies must not overlap (physical check, bodies rasterised at 1 px)
        bodies = np.zeros((self.H, self.W), np.int16); overl = []
        for i, p in enumerate(self.parts, 1):
            fp = FOOTPRINTS[p.kind]; body = fp[3]; m = np.zeros((self.H, self.W), np.uint8)
            if body is None: continue
            if body[0] == 'rect':
                w, h = body[1], body[2]; pts = np.array([p.local_to_px(*c) for c in [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]], np.int32)
                cv2.fillPoly(m, [pts.reshape(-1, 1, 2)], 1)
            else:
                x, y = p.local_to_px(body[2], body[3]); cv2.circle(m, (int(x), int(y)), int(body[1] * MM_PX), 1, -1)
            hit = np.unique(bodies[m == 1]); hit = hit[hit > 0]
            for j in hit: overl.append(f'{self.parts[j - 1].ref} and {p.ref}')
            bodies[m == 1] = i
        for o in overl: ok = False; rep.append(f'BODY OVERLAP {o}')
        self.verified_ok = ok; self.report = rep
        with open(os.path.join(self.outdir, f'{self.name}_verify.txt'), 'w', encoding='utf-8') as f:
            f.write('\n'.join(['OK' if ok else 'FAILED'] + rep + self.notes))
        return ok
    # ---------- rendering ----------
    def _paper(self):
        return np.full((self.H, self.W, 3), (243, 238, 226), np.uint8)
    def render_copper(self, path, scale=1.0):
        img = self._paper(); img[self.top] = (28, 22, 18)
        self._drills(img)
        self._save(img, path, scale)
    def _drills(self, img):
        for pad in self.pads:
            cv2.circle(img, (int(round(pad.x)), int(round(pad.y))), int(round(pad.drill / 2 * MM_PX)), (243, 238, 226), -1)
    def _save(self, img, path, scale):
        im = Image.fromarray(img).crop(CROP)
        if scale != 1.0: im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
        im.save(path)
    def _footprints(self, draw, color, width=3, label=True, font=None):
        for p in self.parts:
            fp = FOOTPRINTS[p.kind]; body = fp[3]
            if body:
                if body[0] == 'rect':
                    w, h = body[1], body[2]; corners = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
                    pts = [p.local_to_px(*c) for c in corners]; draw.line(pts + [pts[0]], fill=color, width=width)
                    if p.kind.startswith('DIP') or p.kind == 'SEG7':  # pin-1 notch marker at bottom-left
                        x, y = p.local_to_px(-w / 2 + 1.0, h / 2 - 1.0); draw.ellipse([x - 5, y - 5, x + 5, y + 5], fill=color)
                else:
                    r, dx, dy = body[1], body[2], body[3]; x, y = p.local_to_px(dx, dy); R = r * MM_PX
                    draw.ellipse([x - R, y - R, x + R, y + R], outline=color, width=width)
                    if p.kind == 'TO92':  # flat face toward -y (top), pins below
                        x0, y0 = p.local_to_px(-r, dy - r * 0.3); x1, y1 = p.local_to_px(r, dy - r * 0.3)
                        draw.line([(x0, y0), (x1, y1)], fill=color, width=width)
            if label:
                tx, ty = p.x + mm(1.2), p.y - mm(4.5)
                draw.text((tx, ty), f'{p.ref} {p.value}', fill=color, font=font)
    def render_assembly(self, path, scale=1.0):
        img = self._paper(); img[self.top] = (60, 52, 46); self._drills(img)
        im = Image.fromarray(img); d = ImageDraw.Draw(im); font = ImageFont.truetype('arial.ttf', 26)
        for pad in self.pads:
            R = pad.dia / 2 * MM_PX; d.ellipse([pad.x - R, pad.y - R, pad.x + R, pad.y + R], outline=(200, 30, 30), width=2)
        self._footprints(d, (200, 30, 30), font=font)
        im = im.crop(CROP)
        if scale != 1.0: im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
        im.save(path)
    def render_overlay(self, path, scale=1.0):
        rgb = np.array(Image.open(SRC).convert('RGB'))
        rgb = (rgb * 0.55 + 255 * 0.45).astype(np.uint8)  # faded original
        rgb[self.cutmask.astype(bool)] = (220, 20, 20)
        rgb[self.halomask.astype(bool) & ~self.top] = (255, 170, 170)
        rgb[self.toptrace_mask.astype(bool)] = (20, 60, 220)
        im = Image.fromarray(rgb); d = ImageDraw.Draw(im); font = ImageFont.truetype('arial.ttf', 26)
        for net, pts, w in self.bot_paths:
            d.line(pts, fill=(0, 150, 60), width=4)
        for pad in self.pads:
            R = pad.dia / 2 * MM_PX; col = (230, 120, 0) if pad.merge else (120, 0, 160)
            d.ellipse([pad.x - R, pad.y - R, pad.x + R, pad.y + R], outline=col, width=3)
        self._footprints(d, (0, 110, 0), font=font)
        im = im.crop(CROP)
        if scale != 1.0: im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
        im.save(path)
    def render_all(self):
        o = self.outdir; n = self.name
        self.render_copper(os.path.join(o, f'{n}_copper_top.png'))
        self.render_copper(os.path.join(o, f'{n}_copper_top_preview.jpg'), 0.5)
        self.render_assembly(os.path.join(o, f'{n}_assembly.png'))
        self.render_overlay(os.path.join(o, f'{n}_overlay.png'))
        self.render_overlay(os.path.join(o, f'{n}_overlay_preview.jpg'), 0.5)
    # ---------- documents ----------
    def write_docs(self, bom_rows, circuit_text):
        o = self.outdir; n = self.name
        with open(os.path.join(o, f'{n}_bom.md'), 'w', encoding='utf-8') as f:
            f.write(f'# {self.title}: parts list\n\n| Ref | Part | Value / type | Placement |\n|---|---|---|---|\n')
            for r in bom_rows: f.write('| ' + ' | '.join(r) + ' |\n')
            f.write('\n## Circuit\n\n```\n' + circuit_text + '\n```\n')
            f.write('\nBoard 323.3 x 220.0 mm, 1.6 mm FR4, two copper layers. Front: no solder mask, bare copper etching (ENIG recommended). '
                    'Back: solder mask and silkscreen with designators. Insert parts from the front, solder from the back. '
                    'In a home-etched single-sided version, every back trace is a jumper wire.\n')
        with open(os.path.join(o, f'{n}_netlist.txt'), 'w', encoding='utf-8') as f:
            for nname in sorted(self.nets):
                pins = [f'{p.ref}.{p.pin}' for p in self.pads if p.net.name == nname]
                f.write(f'{nname}: ' + ' '.join(pins) + (f'   [island, {len(self.nets[nname].seeds)} seeds]' if self.nets[nname].seeds else '') + '\n')
    # ---------- gerber ----------
    def export_gerbers(self):
        from gerbonara import GerberFile, ExcellonFile
        from gerbonara import graphic_objects as go, apertures as ap
        from gerbonara.excellon import ExcellonTool
        from gerbonara.utils import MM
        o = self.outdir; n = self.name; gd = os.path.join(o, 'gerbers'); os.makedirs(gd, exist_ok=True)
        x0, y0, x1, y1 = CROP; BW = (x1 - x0) * PX_MM; BH = (y1 - y0) * PX_MM
        def X(px): return (px - x0) * PX_MM
        def Y(py): return (y1 - py) * PX_MM
        def raster_regions(mask):
            """Binary mask (full image) -> list of (polygon_mm, dark) ordered by nesting depth."""
            m = mask[y0:y1, x0:x1].astype(np.uint8)
            up = cv2.resize(m, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
            contours, hier = cv2.findContours(up, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
            if hier is None: return []
            hier = hier[0]; depth = np.zeros(len(contours), int)
            for i in range(len(contours)):
                d = 0; p = hier[i][3]
                while p != -1: d += 1; p = hier[p][3]
                depth[i] = d
            out = []
            for i in np.argsort(depth, kind='stable'):
                c = cv2.approxPolyDP(contours[i], 0.7, True).reshape(-1, 2)
                if len(c) < 3: continue
                pts = [((cx + 0.5) / 2 * PX_MM, BH - (cy + 0.5) / 2 * PX_MM) for cx, cy in c]
                out.append((pts, depth[i] % 2 == 0))
            return out
        # F.Cu: raster etching (includes pads and front traces) + real pad flashes
        objs = [go.Region(outline=pts, unit=MM, polarity_dark=dark) for pts, dark in raster_regions(self.top)]
        aps = {}
        def circ(d):
            if d not in aps: aps[d] = ap.CircleAperture(d, unit=MM)
            return aps[d]
        for pad in self.pads: objs.append(go.Flash(X(pad.x), Y(pad.y), circ(pad.dia), unit=MM))
        GerberFile(objects=objs).save(os.path.join(gd, f'{n}-F_Cu.gbr'))
        # B.Cu
        objs = [go.Flash(X(p.x), Y(p.y), circ(p.dia), unit=MM) for p in self.pads]
        for net, path, w in self.bot_paths:
            for (a, b) in zip(path[:-1], path[1:]):
                objs.append(go.Line(X(a[0]), Y(a[1]), X(b[0]), Y(b[1]), circ(w), unit=MM))
        GerberFile(objects=objs).save(os.path.join(gd, f'{n}-B_Cu.gbr'))
        # masks: front fully open (no mask), back openings at pads
        GerberFile(objects=[go.Region(outline=[(0, 0), (BW, 0), (BW, BH), (0, BH)], unit=MM)]).save(os.path.join(gd, f'{n}-F_Mask.gbr'))
        GerberFile(objects=[go.Flash(X(p.x), Y(p.y), circ(round(p.dia + 0.1, 2)), unit=MM) for p in self.pads]).save(os.path.join(gd, f'{n}-B_Mask.gbr'))
        # edge
        e = circ(0.1)
        rect = [(0, 0), (BW, 0), (BW, BH), (0, BH)]
        GerberFile(objects=[go.Line(*rect[i], *rect[(i + 1) % 4], e, unit=MM) for i in range(4)]).save(os.path.join(gd, f'{n}-Edge_Cuts.gbr'))
        # back silkscreen: designators, mirrored so they read from the back
        silk = np.zeros((self.H, self.W), np.uint8); im = Image.fromarray(silk); d = ImageDraw.Draw(im)
        font = ImageFont.truetype('arialbd.ttf', 18)
        for p in self.parts:
            txt = p.ref; tw = d.textlength(txt, font=font)
            timg = Image.new('L', (int(tw) + 4, 24), 0); ImageDraw.Draw(timg).text((2, 0), txt, fill=255, font=font)
            timg = timg.transpose(Image.FLIP_LEFT_RIGHT)
            im.paste(timg, (int(p.x - tw / 2), int(p.y + mm(2.0))), timg)
        silk = np.array(im) > 128
        silk &= ~cv2.dilate(self.bot.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
        GerberFile(objects=[go.Region(outline=pts, unit=MM, polarity_dark=dark) for pts, dark in raster_regions(silk)] +
                   [go.Line(*rect[i], *rect[(i + 1) % 4], circ(0.15), unit=MM) for i in range(4)]).save(os.path.join(gd, f'{n}-B_SilkS.gbr'))
        # drills
        tools = {}
        dobjs = []
        for p in self.pads:
            if p.drill not in tools: tools[p.drill] = ExcellonTool(p.drill, plated=True, unit=MM)
            dobjs.append(go.Flash(X(p.x), Y(p.y), tools[p.drill], unit=MM))
        ExcellonFile(objects=dobjs).save(os.path.join(gd, f'{n}-PTH.drl'))
        with open(os.path.join(gd, 'README_FAB.txt'), 'w', encoding='utf-8') as f:
            f.write(f'{self.title}\nBoard: {BW:.1f} x {BH:.1f} mm, 2 layers, 1.6 mm FR4, 1 oz copper.\n'
                    'Front copper is artwork (an etching by Albrecht Durer, 1518): please do not run copper-feature DRC repair on it; '
                    'features below 0.15 mm may thin or drop, that is acceptable. No solder mask on the front (F_Mask is fully open). '
                    'Surface finish ENIG preferred (bare copper tarnishes and will be touched). Back: normal green mask, white silkscreen.\n'
                    'All holes plated. Units mm, Gerber X2 / RS-274X, Excellon metric.\n')
        zpath = os.path.join(o, f'{n}_gerbers.zip')
        with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
            for fn in os.listdir(gd): z.write(os.path.join(gd, fn), fn)
        return zpath
