"""Rebuild the plate from the museum scan. Python 3, numpy, opencv-python-headless."""
from pathlib import Path
import json
import uuid
import cv2 as cv
import numpy as np

BASE = Path(__file__).resolve().parent
scan = cv.imread(str(BASE.parent / 'DP815897.jpg'), cv.IMREAD_GRAYSCALE)
img = cv.resize(scan[76:2536, 72:3722], (3200, 2170), interpolation=cv.INTER_AREA)
local = cv.GaussianBlur(img, (0, 0), 8)
score = .65 * local + .35 * 185 - img - 16
ink = (score > 0).astype('uint8')
ink[:12] = ink[-12:] = 0
ink[:, :12] = ink[:, -12:] = 0

def corners(a):
    # Resolve diagonal-only contacts, so neither metal nor void has a zero-width neck.
    for _ in range(20):
        p,q,r,s = a[:-1,:-1],a[:-1,1:],a[1:,:-1],a[1:,1:]
        y,x = np.where((p == s) & (q == r) & (p != q))
        if not len(x):
            return
        a[y+1,x+1] = q[y,x]
    raise ValueError('unresolved corners')

# Grow copper beyond mask windows, using a coarser grid for metal.
def grow(a, n):
    return cv.dilate(a, np.ones((n,n),np.uint8))

metal = grow(ink.reshape(1085,2,1600,2).max((1,3)), 3)
metal = cv.morphologyEx(metal, cv.MORPH_CLOSE, np.ones((3,3),np.uint8))
metal[723:755,748:887] = 0
corners(metal)
contacts = np.zeros_like(ink)
ink[1445:1511,1495:1775] = 0
for left,right,x in [(1500,1636,1600),(1642,1770,1690)]:
    contacts[1450:1506,left:right] = 1
    ink[1452:1504,left+2:right-2] = (score[1452:1504,left+2:right-2] > 0)
    cv.circle(ink,(x,1480),6,0,-1)
corners(ink)
backing = np.maximum(contacts, metal.repeat(2,0).repeat(2,1))
assert np.all(grow(ink,3) <= backing)
assert np.all(grow(contacts,7) + backing - contacts <= 1)
cv.imwrite(str(BASE/'gold.png'), np.where(ink[:,:,None], [106,190,233], [31,28,23]).astype('uint8'))

def strips(a):
    """Sweep maximal horizontal runs into non-self-intersecting stair polygons."""
    active = {}
    for y,row in enumerate(np.vstack((a,np.zeros_like(a[0])))):
        new = {}
        prev = list(active)
        i = 0
        for l,r in np.flatnonzero(np.diff(np.pad(row,1))).reshape(-1,2).tolist():
            while i < len(prev) and prev[i][1] <= l:
                i += 1
            if i < len(prev) and prev[i][0] < r and prev[i] in active and y % 64:
                a0,b0 = prev[i]
                left,right = active.pop(prev[i])
                if a0 != l:
                    left.extend([(a0,y),(l,y)])
                if b0 != r:
                    right.extend([(b0,y),(r,y)])
                i += 1
            else:
                left,right = [(l,y)],[(r,y)]
            new[l,r] = left,right
        for (l,r),(left,right) in active.items():
            yield left + [(l,y),(r,y)] + right[::-1]
        active = new

nets = ['','VCC','AIN','GND','DRIVE','SENSE']
pcb = ['(kicad_pcb (version 20240108) (generator "plate") (general (thickness 1.6)) (paper "A3")',
       '(gr_rect (start 0 0)(end 320 217)(stroke(width 0.05)(type default))(fill none)(layer "Edge.Cuts"))']
pcb.extend(f'(net {i} "{n}")' for i,n in enumerate(nets))
parts = {}
def uid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL,'durer:plate:'+key))

lib = BASE/'Plate.pretty'
lib.mkdir(exist_ok=True)
for kind,ext in [('fp','pretty'),('sym','kicad_sym')]:
    (BASE/f'{kind}-lib-table').write_text(
        f'({kind}_lib_table\n (version 7)\n (lib (name "Plate") (type "KiCad") '
        f'(uri "${{KIPRJMOD}}/Plate.{ext}") (options "") (descr "Plate"))\n)\n')
def part(ref,value,name,x,y,pads,front=False):
    side = 'F' if front else 'B'
    parts[ref] = (value,name,[p[-1] for p in pads])
    pcb.append(f'(footprint "Plate:{name}" (layer "{side}.Cu")(at {x} {y})(path "/{uid(ref)}")(attr smd)')
    mod = [f'(footprint "{name}" (version 20240108)(generator "plate")(layer "F.Cu")(attr smd)']
    for field,text in [('Reference',ref),('Value',value)]:
        pcb.append(f'(property "{field}" "{text}" (at 0 0)(layer "{side}.Fab")(hide yes)(effects(font(size 1 1)(thickness 0.15))))')
    for i,(dx,dy,w,h,n) in enumerate(pads,1):
        layers = '"F.Cu"' if front else '"B.Cu" "B.Mask"' + ('' if ref=='J1' else ' "B.Paste"')
        pcb.append(f'(pad "{i}" smd rect (at {dx} {dy})(size {w} {h})(layers {layers})(net {nets.index(n)} "{n}"))')
        mod.append(f'(pad "{i}" smd rect (at {dx} {dy if front else -dy})(size {w} {h})(layers {layers.replace("B.","F.")}))')
    (lib/f'{name}.kicad_mod').write_text('\n'.join(mod+[')']))
    pcb.append(')')

part('E1','Drive','Etch_L',156.8,147.8,[(0,0,13.6,5.6,'DRIVE')],True)
part('E2','Sense','Etch_R',170.6,147.8,[(0,0,12.8,5.6,'SENSE')],True)
part('Q1','BSS138','SOT23',173,161,[(1.05,-.95,1.1,.65,'SENSE'),(1.05,.95,1.1,.65,'GND'),(-1.05,0,1.1,.65,'AIN')])
part('R1','10M','0805_V',177,161,[(0,-.95,1.4,1,'SENSE'),(0,.95,1.4,1,'GND')])
part('R2','10k','0805_H',166,161,[(-.95,0,1,1.4,'VCC'),(.95,0,1,1.4,'AIN')])
part('R3','1M','0805_V',160,161,[(0,-.95,1.4,1,'DRIVE'),(0,.95,1.4,1,'VCC')])
part('J1','3V / ADC','Wires',169,172,[(-4,0,2.4,3,'VCC'),(0,0,2.4,3,'AIN'),(4,0,2.4,3,'GND')])
def route(n,*pts):
    for (x,y),(u,v) in zip(pts,pts[1:]):
        pcb.append(f'(segment(start {x} {y})(end {u} {v})(width 0.3)(layer "B.Cu")(net {nets.index(n)}))')
for x,n in [(160,'DRIVE'),(169,'SENSE')]:
    pcb.append(f'(via(at {x} 148)(size 0.7)(drill 0.3)(layers "F.Cu" "B.Cu")(net {nets.index(n)}))')
route('DRIVE',(160,148),(160,160.05))
route('SENSE',(169,148),(169,155),(174.05,160.05),(177,160.05))
route('AIN',(166.95,161),(169,161),(171.95,161))
route('AIN',(169,161),(169,172))
route('VCC',(160,161.95),(161,162.95),(165,162.95),(165,172))
route('VCC',(165.05,161),(165,162.95))
route('GND',(177,161.95),(174.05,161.95),(173,163),(173,172))
for x,y,t in [(165,175,'+3V'),(169,175,'AIN'),(173,175,'GND'),(173,158,'Q1'),(177,159,'R1'),(166,159,'R2'),(162,161,'R3')]:
    pcb.append(f'(gr_text "{t}" (at {x} {y})(layer "B.SilkS")(effects(font(size 0.85 0.85)(thickness 0.15))(justify mirror)))')
with (BASE/'plate.kicad_pcb').open('w') as f:
    print(*pcb,sep='\n',file=f)
    for layer,a,scale in [('F.Cu',metal,5),('F.Mask',ink,10)]:
        area = 0
        for poly in strips(a):
            area += sum(x*(v-y) for (x,y),(_,v) in zip(poly,poly[1:]+poly[:1]))
            pts = ''.join(f'(xy {x/scale:g} {y/scale:g})' for x,y in poly)
            print(f'(gr_poly(pts{pts})(stroke(width 0)(type solid))(fill yes)(layer "{layer}"))',file=f)
        assert -area == int(a.sum())
    print(')',file=f)
rules = dict(min_clearance=.18,min_track_width=.18,min_copper_edge_clearance=.5,
             min_through_hole_diameter=.3,min_via_diameter=.65,min_via_annular_width=.15)
project = dict(board={'design_settings':{'rules':rules}},net_settings={'classes':[dict(name='Default',clearance=.2,track_width=.3)]})
(BASE/'plate.kicad_pro').write_text(json.dumps(project,indent=2))

# Schematic coordinates in tenths of an inch, y positive down on the sheet.
def at(x,y):
    return f'{x*2.54:g} {y*2.54:g}'

root = uid('sheet')
defs,items = [],[]
font = '(effects(font(size 1.27 1.27)))'
stroke = '(stroke(width 0)(type default))'
def symbol(ref,x,y,w,h,pins):
    value,name,_ = parts[ref]
    key = 'Plate:'+ref
    def fields(x,y):
        return (f'(property "Reference" "{ref}" (at {at(x+w+3,y-.6)} 0){font})'
                f'(property "Value" "{value}" (at {at(x+w+3,y+.6)} 0){font})'
                f'(property "Footprint" "Plate:{name}" (at {at(x,y)} 0)(effects(font(size 1 1))hide))')
    defs.append(f'(symbol "{key}" (pin_numbers hide)(pin_names(offset 0.5))(in_bom yes)(on_board yes){fields(0,0)}'
                f'(symbol "{ref}_1_1"(rectangle(start {at(-w,h)})(end {at(w,-h)}){stroke}(fill(type background)))')
    for i,(dx,dy,angle,label) in enumerate(pins,1):
        defs.append(f'(pin passive line(at {at(dx,-dy)} {angle})(length 2.54)(name "{label}"{font})(number "{i}"{font}))')
    defs.append('))')
    items.append(f'(symbol(lib_id "{key}")(at {at(x,y)} 0)(unit 1)(in_bom yes)(on_board yes)(uuid "{uid(ref)}"){fields(x,y)}'
                 f'(instances(project "plate"(path "/{root}"(reference "{ref}")(unit 1)))))')

vertical = [(0,-3,270,'~'),(0,3,90,'~')]
symbol('R3',32,26,1,2,vertical[::-1])
symbol('R2',60,26,1,2,vertical)
symbol('R1',46,50,1,2,vertical)
symbol('E1',32,34,2,1,[(0,-2,270,'~')])
symbol('E2',32,40,2,1,[(0,2,90,'~')])
symbol('Q1',60,42,2,2,[(-3,0,0,'G'),(0,3,90,'S'),(0,-3,270,'D')])
symbol('J1',82,36,2,3,[(-3,-2,0,'VCC'),(-3,0,0,'AIN'),(-3,2,0,'GND')])
def wire(*pts):
    for p,q in zip(pts,pts[1:]):
        items.append(f'(wire(pts(xy {at(*p)})(xy {at(*q)})){stroke})')
wire((32,32),(32,29))
wire((32,23),(32,19),(60,19),(74,19),(74,34),(79,34))
wire((60,19),(60,23))
wire((32,42),(46,42),(57,42))
wire((46,42),(46,47))
wire((60,29),(60,36),(60,39))
wire((60,36),(79,36))
wire((46,53),(46,57),(60,57),(74,57),(74,38),(79,38))
wire((60,45),(60,57))
for x,y in [(60,19),(46,42),(60,36),(60,57)]:
    items.append(f'(junction(at {at(x,y)})(diameter 1)(color 0 0 0 0))')
for n,x,y in [('VCC',32,19),('DRIVE',32,31),('SENSE',32,42),('GND',46,57),('AIN',60,36)]:
    items.append(f'(global_label "{n}"(shape passive)(at {at(x,y)} 180)(effects(font(size 1.27 1.27))(justify right)))')
sch = [f'(kicad_sch(version 20231120)(generator "plate")(uuid "{root}")(paper "A4")',
       '(title_block(title "Dürer / Resistive touch plate")(rev "1"))','(lib_symbols',*defs,')',*items,')']
(BASE/'plate.kicad_sch').write_text('\n'.join(sch))
(BASE/'Plate.kicad_sym').write_text('(kicad_symbol_lib (version 20231120)(generator "plate")\n' +
                                    '\n'.join(defs).replace('(symbol "Plate:', '(symbol "') + '\n)')
