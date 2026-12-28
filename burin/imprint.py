"""Rear silkscreen in reading order; mirror once for the bottom Gerber."""
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
import cv2 as cv
import numpy as np


def legend(base, p, windows):
    page = Image.new('L', (320*p,217*p))
    pen = ImageDraw.Draw(page)

    @lru_cache(None)
    def font(size, gothic):
        family = 'Fraktur.ttf' if gothic else 'Cardo-Bold.ttf'
        return ImageFont.truetype(str(base/'fonts'/family),round(size*p))

    def line(x,y,s,size=4.3,gothic=False):
        # Keep the small Roman figures and hairlines printable.
        pen.text((round(x*p),round(y*p)),s,255,font=font(size,gothic),
                 anchor='mm',stroke_width=round(.05*p))

    def flourish(x,y,width):
        # Paired pen strokes taper out from a little lozenge.
        def stroke(path):
            pen.polygon([(round((x+i)*p),round((y+j)*p)) for i,j in path],255)
        stroke([(-1.4,0),(0,-.87),(1.4,0),(0,.87)])
        for sign in (-1,1):
            for t in (-1,1):
                k = sign*width/2
                stroke([(sign*1.6,0),(sign*3.3,t*.60),(k*.62,t*.22),
                        (k,t*.07),(k*.62,t*.05),(sign*3.3,t*.29)])

    # The monogram is cropped from the supplied print, not typeset.
    monogram = Image.open(base/'mark.png').convert('RGBA').getchannel('A')
    page.paste(monogram.resize((16*p,12*p),Image.Resampling.LANCZOS),(152*p,6*p))
    flourish(96,13,80)
    flourish(224,13,80)
    line(160,29,'Landscape with the Cannon',16,True)
    line(160,43,'A L B R E C H T   D Ü R E R     ·     1518     ·     B U R I N',4.2)

    line(84,62,'The art of wiring',9,True)
    flourish(84,70,50)
    line(84,78,'I    ·    POWER OFF WHILE SOLDERING',4.5)
    line(84,86,'Tin the pads and stripped wire ends. Solder briefly.')
    line(84,93,'Secure the insulated leads to the board for strain relief.')
    line(84,101,'II    ·    CHOOSE ONE FEED',4.5)
    line(84,109,'Use J2 below, or J1 on the front. Never feed both.')
    line(84,116,'J1, viewed from the front:   GND   /   AIN   /   +3 V')
    line(84,123,'AIN is an active-low output. Leave it open if unused.')
    line(84,135,'The proof',7.6,True)
    line(84,144,'Bridge SENSE and DRIVE with 100 kΩ on the front.')
    line(84,151,'The nine lights should glow. Remove to extinguish.')

    line(211,60,'The nine windows',9,True)
    line(211,68,'REAR VIEW    ·    TOP EDGE UP',3.4)
    for n,(x,y) in enumerate(windows,1):
        u = 320-x
        line(u,y+2.9,f'D{n}',2.25)
        line(u-6,y,'−',3.4)
        line(u+6,y,'+',3.4)
        line(u+7.2,y-3.55,f'R{n+3}',2.25)
    flourish(211,126,50)
    line(211,133,'R4–R12   ·   470 Ω each   ·   0603   ·   fit vertically')
    line(211,140,'D1–D9   ·   Amber LEDs   ·   lens against the board')
    line(211,147,'Left wire:  −  cathode      ·      Right wire:  +  anode')
    line(211,154,'Bond each lens over its opening with clear adhesive.')

    line(160,166,'J2  ·  Battery & output',7.5,True)
    line(151,176,'+3 V',3.1)
    line(160,176,'GND',3.1)
    line(169,176,'AIN',3.1)
    flourish(91,184,88)
    flourish(229,184,88)
    line(160,193,'RED   +3 V      ·      BLACK   GND      ·      BLUE   AIN',4.4)
    line(160,201,'Isolated 3 V battery   ·   Two AA cells in series   ·   Observe polarity',4.2)

    ink = np.asarray(page)>127
    tool = cv.getStructuringElement(cv.MORPH_ELLIPSE,(7,7))
    ink = cv.morphologyEx(ink.astype('uint8'),cv.MORPH_CLOSE,tool)
    return cv.flip(cv.morphologyEx(ink,cv.MORPH_OPEN,tool),1)
