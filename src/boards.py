"""The three Durer boards. Run: python src/boards.py [1|2|3|all]"""
import sys, os, time
sys.path.insert(0, os.path.dirname(__file__))
from durerpcb import Board, mm

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'boards')

ROOF = [(1235, 812), (1708, 812), (1860, 1588), (1235, 1588)]
BARREL = [(1282, 1585), (1480, 1590), (1600, 1608), (1750, 1640), (1900, 1655), (2000, 1668), (2100, 1676), (2215, 1682),
          (2230, 1690), (2230, 1815), (2100, 1812), (2000, 1800), (1900, 1792), (1750, 1778), (1600, 1768), (1480, 1760),
          (1300, 1755), (1282, 1700)]

def roof_right(y): return 1708 + (y - 812) * (1860 - 1708) / (1588 - 812)

def landscape_and_roof(b, roof_bus_rows=(880, 1000, 1120, 1240, 1360, 1480)):
    """Shared: VCC is the uncut landscape, GND is the barn roof island, battery at the roof's left foot."""
    for s in [(2000, 300), (800, 2300), (3000, 700), (2400, 2300)]: b.seed('VCC', s)
    b.island('GND', ROOF, seeds=[(1600, 1000), (1350, 1570)])
    for y in roof_bus_rows:  # thin horizontal stitches tie the thatch columns into one ground plane
        b.trace('GND', [(1250, y), (roof_right(y) - 14, y)], width=0.35, halo=False)
    b.part('BT1', 'WIRE2W', '9V snap', (1235, 1200), 0, {'1': 'VCC', '2': 'GND'})
    b.trace('GND', [(1480, 1470), (1480, 1578)], width=0.35, halo=False)   # stitches tying the wall planks to the thatch
    b.trace('GND', [(1800, 1470), (1800, 1578)], width=0.35, halo=False)

def cannon_detector(b):
    """Shared by boards 1 and 2: barrel = SENSE island, Darlington on the barn wall, LED in the muzzle."""
    b.island('SENSE', BARREL, seeds=[(1700, 1705), (2150, 1745)])
    b.trace('SENSE', [(1300, 1672), (2200, 1748)], width=0.35, halo=False)  # axis stitch so the whole barrel senses
    b.part('Q1', 'TO92', 'BC547', (1600, 1560), 0, {'1': 'N_C', '2': 'N_B1', '3': 'N_E1B2'})
    b.part('Q2', 'TO92', 'BC547', (1700, 1560), 0, {'1': 'N_C', '2': 'N_E1B2', '3': 'GND'})
    b.part('R1', 'AXIAL', '100k', (1530, 1588.5), 90, {'1': 'N_B1', '2': 'SENSE'})
    b.part('R3', 'AXIAL', '1M', (1696.5, 1505), 0, {'1': 'N_B1', '2': 'GND'})
    b.part('D1', 'LED5', 'red 5 mm', (2265, 1739), -90, {'K': 'N_C', 'A': 'N_LEDA'})
    b.part('R2', 'AXIAL', '470R', (2346.5, 1800), 0, {'1': 'N_LEDA', '2': 'VCC'})
    b.trace('N_B1', [('R1', '1'), (1530, 1505), (1600, 1505), ('Q1', '2')])
    b.trace('N_B1', [(1600, 1505), ('R3', '1')])
    b.trace('N_E1B2', [('Q1', '3'), (1628, 1535), (1700, 1535), ('Q2', '2')])
    b.trace('N_LEDA', [('D1', 'A'), (2265, 1800), ('R2', '1')])
    b.route('N_C', ('Q1', '1'), ('Q2', '1'))
    b.route('N_C', ('Q2', '1'), ('D1', 'K'))

BOM_DET = [
    ('Q1, Q2', 'NPN transistor TO-92', 'BC547 (pad 1 = C, 2 = B, 3 = E; flat face toward the top of the picture for Q1, toward the bottom for Q2)', 'barn wall under the eave'),
    ('R1', 'resistor 1/4 W', '100 k', 'across the cannon barrel, up to the wall'),
    ('R3', 'resistor 1/4 W', '1 M', 'on the barn wall, right of R1'),
    ('R2', 'resistor 1/4 W', '470 R', 'ground in front of the muzzle'),
    ('D1', 'LED 5 mm', 'red (cathode = short leg = top pad)', 'standing in the muzzle'),
    ('BT1', '9 V battery snap', 'red lead to +, black lead to the roof', 'roof, left foot'),
]
CIRCUIT1 = """barrel (SENSE) --R1 100k--+-- Q1 base          Q1 emitter -> Q2 base
                          |                   Q1 collector + Q2 collector -> LED cathode
                      R3 1M                   Q2 emitter -> GND (barn roof)
                          |                   LED anode -> R2 470R -> +9V (landscape)
                         GND                  Battery: + landscape, - roof
A tongue or finger across the barrel outline bridges +9V landscape to the barrel; the Darlington lights the LED."""

def board1():
    b = Board('board1_lickometer', 'Durer board 1: Lickometer', os.path.join(OUT, 'board1_lickometer'))
    landscape_and_roof(b); cannon_detector(b)
    b.build()
    return b, BOM_DET, CIRCUIT1

def finish(b, bom, circuit):
    print('\n'.join(['OK' if b.verified_ok else 'FAILED'] + b.report + b.notes))
    b.render_all(); b.write_docs(bom, circuit)
    if b.verified_ok:
        z = b.export_gerbers(); print('gerbers', z, os.path.getsize(z) // 1024, 'KB')
    else:
        print('NOT exporting gerbers: verification failed')

# ----------------------------------------------------------------------------------------------
# Board 2: lick counter
# ----------------------------------------------------------------------------------------------
def board2():
    b = Board('board2_lick_counter', 'Durer board 2: Lick counter', os.path.join(OUT, 'board2_lick_counter'))
    landscape_and_roof(b, roof_bus_rows=(840, 1000, 1150, 1225, 1375, 1480)); cannon_detector(b)
    # display on the upper roof, five segment resistors in a row above the counter's top pins, two more at the right,
    # CD4026 below the display, 555 at the lower left, reset button and its pull-down at the upper left
    b.part('DS1', 'SEG7', '0.56in CC', (1460, 960), 0,
           {'1': 'N_De', '2': 'N_Dd', '3': 'GND', '4': 'N_Dc', '5': 'NC1', '6': 'N_Db', '7': 'N_Da', '8': 'GND', '9': 'N_Df', '10': 'N_Dg'})
    cols = {'c': 1390, 'b': 1430, 'e': 1470, 'a': 1510, 'd': 1550}
    refs = {}
    for k, seg in enumerate('abcdefg'):
        refs[seg] = f'R{10 + k}'
        if seg in cols: b.part(refs[seg], 'AXIAL', '1k', (cols[seg], 1165), 90, {'1': f'N_D{seg}', '2': f'N_S{seg}'})
    b.part(refs['f'], 'AXIAL', '1k', (1660, 980), 90, {'1': 'N_Df', '2': 'N_Sf'})
    b.part(refs['g'], 'AXIAL', '1k', (1700, 980), 90, {'1': 'N_Dg', '2': 'N_Sg'})
    b.part('U2', 'DIP16', 'CD4026', (1470, 1320), 0,
           {'1': 'N_CLK', '2': 'GND', '3': 'VCC', '4': 'NC2', '5': 'NC3', '6': 'N_Sf', '7': 'N_Sg', '8': 'GND',
            '9': 'N_Sd', '10': 'N_Sa', '11': 'N_Se', '12': 'N_Sb', '13': 'N_Sc', '14': 'NC4', '15': 'N_RST', '16': 'VCC'})
    b.part('U1', 'DIP8', 'TLC555', (1330, 1470), 0,
           {'1': 'GND', '2': 'N_C', '3': 'N_CLK', '4': 'VCC', '5': 'N_CTL', '6': 'N_THR', '7': 'N_THR', '8': 'VCC'})
    b.part('R5', 'AXIAL', '100k', (1262, 1370), 90, {'1': 'N_THR', '2': 'VCC'})
    b.part('C1', 'ECAP', '2.2uF', (1318, 1340), 0, {'+': 'N_THR', '-': 'GND'})
    b.part('C2', 'CAP', '10nF', (1440, 1440), 90, {'1': 'N_CTL', '2': 'GND'})
    b.part('C3', 'CAP', '100nF', (1300, 1292), 0, {'1': 'VCC', '2': 'GND'})
    b.part('SW1', 'TACT', 'reset', (1300, 1120), 0, {'1': 'N_RST', '2': 'N_RST', '3': 'VCC', '4': 'VCC'})
    b.part('R6', 'AXIAL', '10k', (1320, 1050), 0, {'1': 'N_RST', '2': 'GND'})
    b.part('V1', 'VIA', '+9V tap', (1205, 1470), 0, {'1': 'VCC'})
    b.part('V2', 'VIA', '+9V tap', (1205, 1300), 0, {'1': 'VCC'})
    b.part('V3', 'VIA', '+9V tap', (1850, 1342), 0, {'1': 'VCC'})
    # chip side of the five middle resistors: short diagonals straight down to the counter's top pins
    pins4026 = {'a': '10', 'b': '12', 'c': '13', 'd': '9', 'e': '11', 'f': '6', 'g': '7'}
    for seg in 'cbead': b.route(f'N_S{seg}', (refs[seg], '2'), ('U2', pins4026[seg]))
    # display side: c on the back; d and e cross it on the front; a and b go round the display's right side on the back
    b.route('N_Dc', (refs['c'], '1'), ('DS1', '4'), via=[(1390, 1064), (1488, 1064)])
    b.trace('N_De', [(refs['e'], '1'), (1470, 1089), (1403, 1089), ('DS1', '1')])
    b.trace('N_Dd', [(refs['d'], '1'), (1550, 1076), (1432, 1076), ('DS1', '2')])
    b.route('N_Da', (refs['a'], '1'), ('DS1', '7'), via=[(1510, 1125), (1615, 1125), (1615, 835), (1488, 835)])
    b.route('N_Db', (refs['b'], '1'), ('DS1', '6'), via=[(1430, 1085), (1600, 1085), (1600, 850), (1517, 850)])
    b.route('N_Df', (refs['f'], '1'), ('DS1', '9'), via=[(1660, 820), (1432, 820)])
    b.route('N_Dg', (refs['g'], '1'), ('DS1', '10'), via=[(1700, 805), (1403, 805)])
    b.route('N_Sf', (refs['f'], '2'), ('U2', '6'), via=[(1660, 1320), (1513, 1320)])
    b.route('N_Sg', (refs['g'], '2'), ('U2', '7'), via=[(1700, 1335), (1541, 1335)])
    b.trace('N_CLK', [('U1', '3'), (1344, 1532), (1405, 1532), (1405, 1385), (1371, 1385), ('U2', '1')])
    b.route('N_C', ('U1', '2'), ('Q2', '1'), via=[(1316, 1580), (1672, 1580)])
    b.route('N_THR', ('U1', '6'), ('U1', '7'))
    b.route('N_THR', ('U1', '7'), ('C1', '+'))
    b.route('N_THR', ('C1', '+'), ('R5', '1'))
    b.route('N_CTL', ('U1', '5'), ('C2', '1'))
    b.route('N_RST', ('SW1', '1'), ('SW1', '2'))
    b.route('N_RST', ('SW1', '1'), ('R6', '1'))
    b.route('N_RST', ('SW1', '2'), ('U2', '15'), via=[(1360, 1098), (1360, 1245), (1399, 1245)])
    b.route('VCC', ('U1', '4'), ('V1', '1'), via=[(1373, 1470), (1205, 1470)])
    b.route('VCC', ('U1', '8'), ('V1', '1'))
    b.route('VCC', ('R5', '2'), ('U1', '8'))
    b.route('VCC', ('U2', '16'), ('C3', '1'))
    b.route('VCC', ('C3', '1'), ('V2', '1'))
    b.route('VCC', ('U2', '3'), ('V3', '1'), via=[(1428, 1390), (1850, 1390)])
    b.route('VCC', ('SW1', '4'), ('SW1', '3'))
    b.route('VCC', ('SW1', '3'), ('V2', '1'))
    b.build()
    bom = BOM_DET + [
        ('U1', 'timer IC DIP-8', 'TLC555 (CMOS) as a 240 ms one-shot', 'barn roof, lower left'),
        ('U2', 'decade counter + 7-seg decoder DIP-16', 'CD4026B', 'barn roof, centre'),
        ('DS1', '7-segment display 0.56 in', 'common cathode (e.g. 5161AS)', 'barn roof, upper centre'),
        ('R10-R16', 'resistor 1/4 W x7', '1 k (segment current)', 'R12,R11,R14,R10,R13 (c,b,e,a,d) in a row between display and counter; R15 (f), R16 (g) at the right of the display'),
        ('R5', 'resistor 1/4 W', '100 k (one-shot timing)', 'roof, left edge, above U1'),
        ('R6', 'resistor 1/4 W', '10 k (reset pull-down)', 'roof, upper left, above the button'),
        ('C1', 'electrolytic 2.2 uF', '+ toward the roof edge (left)', 'left of U2'),
        ('C2', 'ceramic 10 nF', '555 control pin', 'right of U1'),
        ('C3', 'ceramic 100 nF', 'decoupling', 'left of U2, above C1'),
        ('SW1', 'tactile switch 6 x 6 mm', 'reset to 0', 'roof, upper left'),
        ('V1, V2, V3', 'wire links (vias)', 'tap +9 V from the landscape into the roof', 'just outside the roof seam, left and right'),
    ]
    circuit = CIRCUIT1 + """

Counter stage (all on the barn roof):
 Q2 collector (low while licked) -> U1 TLC555 pin 2 (trigger). U1 one-shot: pins 6+7 -> R5 100k -> +9V, pins 6+7 -> C1 2.2uF -> GND
 (T = 1.1 R C = 240 ms, so a lick with contact bounce counts once). Pin 4 and 8 -> +9V, pin 5 -> C2 10nF -> GND, pin 1 -> GND.
 U1 pin 3 (output) -> U2 CD4026 pin 1 (clock). U2: pin 2 -> GND, pin 3 -> +9V, pin 8 -> GND, pin 16 -> +9V (C3 100nF across),
 pin 15 (reset) -> R6 10k -> GND and SW1 -> +9V. Segments a..g = pins 10,12,13,9,11,6,7 -> 1k each -> DS1 (common cathode -> GND).
 Pins 4, 5, 14 unused. Count 0..9 then wraps."""
    return b, bom, circuit

# ----------------------------------------------------------------------------------------------
# Board 3: touch organ
# ----------------------------------------------------------------------------------------------
K1 = [(650, 1385), (690, 1350), (760, 1335), (810, 1370), (835, 1440), (840, 1540), (820, 1610), (760, 1640), (690, 1630), (650, 1580), (640, 1480)]
# seams shared by neighbouring figures, top to bottom
SEAM23 = [(3060, 1450), (3055, 1600), (3045, 1800), (3040, 2000), (3030, 2200), (3010, 2320)]
SEAM34 = [(3225, 1330), (3245, 1450), (3245, 1600), (3238, 1800), (3235, 2000), (3240, 2200), (3250, 2320)]
SEAM45 = [(3520, 1450), (3545, 1600), (3550, 1850), (3530, 2050), (3545, 2200)]
K2 = [(2740, 1270), (2800, 1230), (2860, 1250), (2880, 1360), (2900, 1430)] + SEAM23 + [(3000, 2420), (2920, 2440), (2820, 2440), (2700, 2400), (2650, 2200), (2660, 1900), (2680, 1700), (2700, 1500), (2720, 1380)]
K3 = [(3090, 1180), (3150, 1150), (3200, 1180)] + SEAM34 + [(3180, 2330), (3100, 2330)] + SEAM23[::-1] + [(3065, 1300)]
K4 = [(3290, 1210), (3380, 1150), (3470, 1200), (3480, 1330)] + SEAM45 + [(3560, 2330), (3500, 2400), (3400, 2380), (3300, 2320)] + SEAM34[::-1]
K5 = [(3560, 1170), (3640, 1130), (3672, 1170), (3672, 1800), (3660, 2050), (3640, 2200), (3600, 2240)] + SEAM45[::-1]

def board3():
    b = Board('board3_touch_organ', 'Durer board 3: Touch organ', os.path.join(OUT, 'board3_touch_organ'))
    landscape_and_roof(b, roof_bus_rows=(880, 1000, 1120, 1240, 1380, 1480))
    keys = [('K1', K1, (740, 1500), 22e6, '22M'), ('K2', K2, (2850, 1900), 15e6, '15M'), ('K3', K3, (3140, 1800), 10e6, '10M'),
            ('K4', K4, (3400, 1700), 6.8e6, '6.8M'), ('K5', K5, (3615, 1700), 4.7e6, '4.7M')]
    rk_centres = {'K1': (740, 1516), 'K2': (2850, 1856), 'K3': (3140, 1756), 'K4': (3400, 1706), 'K5': (3615, 1756)}
    for name, poly, seed, _, val in keys:
        b.island(name, poly, seeds=[seed])
        b.part('R' + name, 'AXIAL', val, rk_centres[name], 90, {'1': name, '2': 'N_T'})
    b.part('U1', 'DIP8', 'TLC555', (1470, 1300), 0,
           {'1': 'GND', '2': 'N_T', '3': 'N_OUT', '4': 'VCC', '5': 'N_CTL', '6': 'N_T', '7': 'N_DIS', '8': 'VCC'})
    b.part('R1', 'AXIAL', '220k', (1470, 1200), 0, {'1': 'N_DIS', '2': 'N_T'})
    b.part('C1', 'CAP', '100pF', (1600, 1200), 0, {'1': 'N_T', '2': 'GND'})
    b.part('C2', 'CAP', '10nF', (1600, 1280), 90, {'1': 'N_CTL', '2': 'GND'})
    b.part('C3', 'CAP', '100nF', (1340, 1300), 90, {'1': 'VCC', '2': 'GND'})
    b.part('PZ1', 'WIRE2', 'piezo 27 mm', (1711, 2250), 0, {'1': 'N_OUT', '2': 'GND'})
    b.part('V1', 'VIA', '+9V tap', (1210, 1258), 0, {'1': 'VCC'})
    b.part('V2', 'VIA', '+9V tap', (1850, 1342), 0, {'1': 'VCC'})
    b.part('GV1', 'VIA', 'GND tap', (1739, 1500), 0, {'1': 'GND'})
    b.route('N_DIS', ('U1', '7'), ('R1', '1'))
    b.route('N_T', ('U1', '6'), ('R1', '2'))
    b.route('N_T', ('U1', '2'), ('U1', '6'))
    b.route('N_T', ('R1', '2'), ('C1', '1'))
    b.route('N_CTL', ('U1', '5'), ('C2', '1'))
    b.route('VCC', ('U1', '4'), ('V2', '1'))
    b.trace('VCC', [('U1', '8'), ('V1', '1')])            # +9V enters the roof on the front, across the seam
    b.trace('VCC', [('C3', '1'), (1340, 1258)])
    b.route('N_OUT', ('U1', '3'), ('PZ1', '1'), via=[(1484, 1400), (1683, 1400)])
    b.route('GND', ('PZ1', '2'), ('GV1', '1'))
    # key bus: trunk from the 555's trigger pin, left of the chip, down to y=2320, across to the right edge, up to RK5
    b.route('N_T', ('U1', '2'), ('RK5', '2'), via=[(1456, 1400), (1400, 1400), (1400, 2320), (3615, 2320)])
    b.route('N_T', ('RK1', '2'), (1400, 2320), via=[(740, 2320)])
    for k in ('K2', 'K3', 'K4'):
        x = rk_centres[k][0]; b.route('N_T', ('R' + k, '2'), (x, 2320))
    b.build()
    bom = [
        ('U1', 'timer IC DIP-8', 'TLC555 or ICM7555 (CMOS; a bipolar NE555 will not work with these resistors)', 'barn roof, centre'),
        ('R1', 'resistor 1/4 W', '220 k (discharge)', 'roof, above U1'),
        ('RK1..RK5', 'resistor 1/4 W', '22 M, 15 M, 10 M, 6.8 M, 4.7 M (pitch per figure, low to high, left to right)', 'lying on each figure'),
        ('C1', 'ceramic 100 pF', 'timing capacitor', 'roof, right of R1'),
        ('C2', 'ceramic 10 nF', '555 control pin', 'roof, right of U1'),
        ('C3', 'ceramic 100 nF', 'decoupling', 'roof, left of U1'),
        ('PZ1', 'piezo disc 27 mm with leads', 'glue to the near cannon wheel hub, leads to the two pads below it', 'near wheel'),
        ('BT1', '9 V battery snap', 'red lead to +, black lead to the roof', 'roof, left foot'),
        ('V1, V2, GV1', 'wire links (vias)', '+9 V taps outside the roof seam (left and right); ground tap on the roof for the piezo', 'roof'),
    ]
    circuit = """TLC555 astable with the player in the timing loop.
 Timing node N_T = pins 2 + 6; C1 100 pF from N_T to GND. Pin 7 (discharge) -> R1 220k -> N_T.
 Each key: figure island -> RKn -> N_T. The figure is surrounded by the +9 V landscape; a fingertip on the figure's outline
 bridges +9 V into the figure through the skin, so C1 charges through skin + RKn and discharges through R1:
 f ~ 1 / (0.693 C1 (RKn + R1)) ~ 650, 950, 1400, 2100, 2900 Hz for 22M, 15M, 10M, 6.8M, 4.7M. Untouched, nothing oscillates.
 Pin 3 -> piezo -> GND. Pin 4, 8 -> +9V (C3 100nF). Pin 5 -> C2 10nF -> GND. Pin 1 -> GND.
 Skin resistance shifts the pitch by a semitone or two; a licked fingertip gives the steadiest note."""
    return b, bom, circuit

if __name__ == '__main__':
    which = sys.argv[1] if len(sys.argv) > 1 else '1'
    t = time.time()
    if which in ('1', 'all'): finish(*board1())
    if which in ('2', 'all'): finish(*board2())
    if which in ('3', 'all'): finish(*board3())
    print(f'{time.time() - t:.0f}s')

