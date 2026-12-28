"""Compare KiCad's plotted rectangular-grid art and pad flashes to the preview."""
from pathlib import Path
import re
from zipfile import ZipFile

import cv2 as cv
import numpy as np

base = Path(__file__).resolve().parent
def regions(data):
    # Scanline winding numbers. The art consists only of orthogonal regions.
    assert '%FSLAX46Y46*%' in data and '%MOMM*%' in data
    edges = np.zeros((2170,3201),np.int32)
    flashes = []
    for line in data.splitlines():
        if not line.startswith('X'):
            continue
        x,y,d = map(int,re.fullmatch(r'X(\d+)Y-(\d+)D0([123])\*',line).groups())
        assert not x%100000 and not y%100000
        x,y = x//100000,y//100000
        if d == 3:
            flashes.append((x,y))
        elif d == 1 and y != py:
            assert x == px
            edges[min(y,py):max(y,py),x] += 1 if y>py else -1
        px,py = x,y
    return (edges.cumsum(axis=1)[:,:-1]!=0).astype('uint8'),flashes

with ZipFile(base/'gerbers.zip') as archive:
    windows,extra = regions(archive.read('plate-F_Mask.gts').decode())
    top = archive.read('plate-F_Cu.gtl').decode()
    metal,pads = regions(top)
assert not extra
assert np.array_equal(windows,cv.imread(str(base/'gold.png'))[:,:,2]>100)
assert pads == [(1568,1478),(1706,1478),(1600,1480),(1690,1480)]
for (x,y),width in zip(pads,[136,128]):
    assert f'R,{width/10:.6f}X5.600000*%' in top
    left,right = x-width//2,x+width//2
    assert not metal[y-31:y+31,left-3:right+3].any()
    metal[y-28:y+28,left:right] = 1
    print(f'{x/10} mm: {windows[y-28:y+28,left:right].sum()/100} mm² exposed')
assert np.all(cv.dilate(windows,np.ones((3,3),np.uint8)) <= metal)
print('Mask matches preview; copper backing and contact isolation pass.')
