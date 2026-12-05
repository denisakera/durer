"""Schematics for the three Durer boards (schemdraw -> SVG/PNG), explicit coordinates."""
import schemdraw, schemdraw.elements as elm
import os
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'boards')

def detector(d):
    """Darlington lick detector. Returns the collector node point."""
    d += elm.Dot(open=True).at((0, 4)).label('barrel\n(SENSE)', loc='left')
    d += elm.Line().at((0, 4)).right().length(1)
    d += elm.Resistor().right().length(3).label('R1 100k', loc='top')
    d += (b1 := elm.Dot())
    d += elm.Resistor().at(b1.center).down().length(3).label('R3 1M', loc='bottom')
    d += elm.Ground()
    d += elm.Line().at(b1.center).right().length(1)
    d += (q1 := elm.BjtNpn(circle=True).anchor('base').label('Q1 BC547', loc='right', ofst=(0.9, 0)))
    d += elm.Line().at(q1.emitter).down().length(0.8)
    d += elm.Line().right().length(2)
    d += (q2 := elm.BjtNpn(circle=True).anchor('base').label('Q2 BC547', loc='right', ofst=(0.9, 0)))
    d += elm.Ground().at(q2.emitter)
    d += elm.Line().at(q1.collector).up().length(1.5)
    d += elm.Line().right().tox(q2.collector)
    d += elm.Line().down().toy(q2.collector)
    nc = (q2.collector[0], q2.collector[1] + 1.5)
    d += elm.Dot().at(nc)
    d += elm.LED().at(nc).up().length(2.5).reverse().label('D1 muzzle', loc='bottom')
    d += elm.Resistor().up().length(2.5).label('R2 470R', loc='bottom')
    d += elm.Vdd().label('+9V landscape')
    d += elm.Dot(open=True).at((0, 2.2)).label('landscape\n(+9V plate)', loc='left')
    d += elm.Line().at((0, 2.2)).right().length(0.6).linestyle('--').label('tongue', loc='bottom', fontsize=8)
    d += elm.Line().at((0.6, 2.2)).up().toy(4).linestyle('--')
    return nc

def board1():
    with schemdraw.Drawing(show=False) as d:
        d.config(unit=2.5, fontsize=11)
        detector(d)
        d.save(os.path.join(OUT, 'board1_lickometer', 'board1_lickometer_schematic.svg'))
        d.save(os.path.join(OUT, 'board1_lickometer', 'board1_lickometer_schematic.png'), dpi=150)

def board2():
    with schemdraw.Drawing(show=False) as d:
        d.config(unit=2.5, fontsize=11)
        nc = detector(d)
        d += elm.Line().at(nc).right().length(3.5)
        u1 = elm.Ic(pins=[elm.IcPin(name='TRIG', pin='2', side='left'), elm.IcPin(name='OUT', pin='3', side='right'),
                          elm.IcPin(name='THR', pin='6', side='top'), elm.IcPin(name='DIS', pin='7', side='top'),
                          elm.IcPin(name='RST', pin='4', side='top'), elm.IcPin(name='VCC', pin='8', side='top'),
                          elm.IcPin(name='CTRL', pin='5', side='bottom'), elm.IcPin(name='GND', pin='1', side='bottom')],
                    edgepadW=1.0, edgepadH=1.2, pinspacing=1.6, label='U1 TLC555\none-shot 240 ms')
        d += (U1 := u1.anchor('TRIG'))
        top = U1.THR[1] + 1.0
        d += elm.Line().at(U1.THR).up().toy(top); d += elm.Dot()
        d += elm.Line().at(U1.DIS).up().toy(top); d += elm.Line().left().tox(U1.THR)
        d += elm.Resistor().at((U1.THR[0], top)).up().length(2.5).label('R5 100k', loc='bottom'); d += elm.Vdd().label('+9V')
        d += elm.Capacitor(polar=True).at((U1.THR[0], top)).left().length(2.5).label('C1 2.2uF', loc='bottom'); d += elm.Ground()
        d += elm.Vdd().at(U1.RST).label('+9V'); d += elm.Vdd().at(U1.VCC).label('+9V')
        d += elm.Ground().at(U1.GND)
        d += elm.Capacitor().at(U1.CTRL).down().length(1.5).label('C2 10nF', loc='bottom'); d += elm.Ground()
        d += elm.Line().at(U1.OUT).right().length(3)
        u2 = elm.Ic(pins=[elm.IcPin(name='CLK', pin='1', side='left'), elm.IcPin(name='INH', pin='2', side='left'),
                          elm.IcPin(name='DEI', pin='3', side='left'), elm.IcPin(name='RST', pin='15', side='left'),
                          elm.IcPin(name='a', pin='10', side='right'), elm.IcPin(name='b', pin='12', side='right'),
                          elm.IcPin(name='c', pin='13', side='right'), elm.IcPin(name='d', pin='9', side='right'),
                          elm.IcPin(name='e', pin='11', side='right'), elm.IcPin(name='f', pin='6', side='right'),
                          elm.IcPin(name='g', pin='7', side='right'),
                          elm.IcPin(name='VDD', pin='16', side='top'), elm.IcPin(name='VSS', pin='8', side='bottom')],
                    edgepadW=1.0, edgepadH=1.0, pinspacing=1.3, label='U2 CD4026')
        d += (U2 := u2.anchor('CLK'))
        d += elm.Ground().at(U2.INH)
        d += elm.Line().at(U2.DEI).left().length(1); d += elm.Vdd().label('+9V', loc='top')
        d += elm.Vdd().at(U2.VDD).label('+9V'); d += elm.Ground().at(U2.VSS)
        d += elm.Capacitor().at(U2.VDD).right().length(2).label('C3 100nF', loc='top'); d += elm.Ground()
        d += elm.Line().at(U2.RST).left().length(1.2); d += (rn := elm.Dot())
        d += elm.Resistor().at(rn.center).down().length(2.5).label('R6 10k', loc='bottom'); d += elm.Ground()
        d += elm.Button().at(rn.center).up().length(2.5).label('SW1 reset', loc='bottom'); d += elm.Vdd().label('+9V')
        for seg in 'abcdefg':
            p = getattr(U2, seg)
            d += elm.Resistor().at(p).right().length(3).label(f'1k', loc='top', fontsize=8)
            d += elm.Line().right().length(0.8)
        x = U2.a[0] + 3.8
        y0, y1 = U2.a[1] - 0.8, U2.g[1] + 0.8
        d += elm.Rect(corner1=(0, 0), corner2=(2.6, y1 - y0)).at((x, y0)).label('DS1 7-seg common cathode', loc='center', fontsize=8)
        for seg in 'abcdefg':
            d += elm.Label().at((x + 0.35, getattr(U2, seg)[1])).label(seg, fontsize=8, loc='right')
        d += elm.Line().at((x + 1.3, y0)).down().length(0.8); d += elm.Ground().label('pins 3, 8', loc='right', fontsize=8)
        d.save(os.path.join(OUT, 'board2_lick_counter', 'board2_lick_counter_schematic.svg'))
        d.save(os.path.join(OUT, 'board2_lick_counter', 'board2_lick_counter_schematic.png'), dpi=150)

def board3():
    with schemdraw.Drawing(show=False) as d:
        d.config(unit=2.5, fontsize=11)
        u1 = elm.Ic(pins=[elm.IcPin(name='TRIG', pin='2', side='left'), elm.IcPin(name='THR', pin='6', side='left'),
                          elm.IcPin(name='DIS', pin='7', side='left'), elm.IcPin(name='OUT', pin='3', side='right'),
                          elm.IcPin(name='RST', pin='4', side='top'), elm.IcPin(name='VCC', pin='8', side='top'),
                          elm.IcPin(name='CTRL', pin='5', side='bottom'), elm.IcPin(name='GND', pin='1', side='bottom')],
                    edgepadW=1.0, edgepadH=1.2, pinspacing=1.6, label='U1 TLC555 (CMOS)')
        d += (U1 := u1.at((10, 0)))
        xb = U1.TRIG[0] - 2.5
        d += elm.Line().at(U1.TRIG).left().tox(xb); d += elm.Dot().label('N_T', loc='top')
        d += elm.Line().at(U1.THR).left().tox(xb); d += elm.Dot()
        d += elm.Resistor().at(U1.DIS).left().tox(xb).label('R1 220k', loc='bottom'); d += elm.Dot()
        d += elm.Line().at((xb, U1.DIS[1])).down().length(1.0)
        d += elm.Capacitor().down().length(2).label('C1 100pF', loc='bottom'); d += elm.Ground()
        d += elm.Line().at((xb, U1.TRIG[1])).up().length(7.5)
        names = ['RK5 4.7M  man at the edge', 'RK4 6.8M  frogged coat', 'RK3 10M  tall hat', 'RK2 15M  robed man', 'RK1 22M  man by the tree']
        for i, nm in enumerate(names):
            y = U1.TRIG[1] + 1.5 + i * 1.5
            d += elm.Dot().at((xb, y))
            d += elm.Resistor().at((xb, y)).left().length(3).label(nm, loc='top', fontsize=8)
            d += elm.Dot(open=True).label('figure', loc='bottom', fontsize=7)
            d += elm.Line().left().length(1.2).linestyle('--').label('skin', loc='bottom', fontsize=7)
            d += elm.Vdd().label('+9V', fontsize=8)
        d += elm.Vdd().at(U1.RST).label('+9V'); d += elm.Vdd().at(U1.VCC).label('+9V')
        d += elm.Ground().at(U1.GND)
        d += elm.Capacitor().at(U1.CTRL).down().length(1.5).label('C2 10nF', loc='bottom'); d += elm.Ground()
        d += elm.Capacitor().at(U1.VCC).right().length(2).label('C3 100nF', loc='top'); d += elm.Ground()
        d += elm.Line().at(U1.OUT).right().length(1.5)
        d += elm.Speaker().right().label('PZ1 piezo\non the wheel', loc='right')
        d.save(os.path.join(OUT, 'board3_touch_organ', 'board3_touch_organ_schematic.svg'))
        d.save(os.path.join(OUT, 'board3_touch_organ', 'board3_touch_organ_schematic.png'), dpi=150)

if __name__ == '__main__':
    board1(); board2(); board3(); print('schematics written')
