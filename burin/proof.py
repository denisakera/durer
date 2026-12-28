"""Render the actual plots with gerbv, independently of the engraving code."""
from pathlib import Path
import subprocess
import tempfile
import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

base = Path(__file__).resolve().parent
def render(layer,x,y,w,h,s):
    with tempfile.TemporaryDirectory() as d:
        out = Path(d)/'plot.png'
        subprocess.run(['gerbv','-x','png','-B','0','-D',str(round(s*25.4)),
                        '-O',f'{x/25.4:.6f}x{(217-y-h)/25.4:.6f}',
                        '-W',f'{(w+.001)/25.4:.6f}x{(h+.001)/25.4:.6f}',
                        '-b','#000000','-f','#FFFFFF','-o',str(out),
                        str(base/'layers'/('burin-'+layer))],check=True)
        a = cv.imread(str(out),0)
        assert a.shape==(h*s,w*s),a.shape
        return (a>80).astype('uint8')

pins = {
    'SENSE':[(157,153.65),(154.6,153.85)],
    'DRIVE':[(170.75,154.65)],
    'GND':[(157,155.55),(154.6,155.35),(156.5,158.9)],
    'AIN':[(159.1,154.6),(160.7,157.8),(159.7,160.4)],
    'VCC':[(169.25,154.65),(162.2,157.8),(163,161.2)]}
def pos(x,y):
    return round((y-134)*40),round((x-110)*40)

report = []
cu,mask = [render(l,110,134,85,34,40) for l in ['front.gtl','mask.gts']]
def verify(a):
    _,labels = cv.connectedComponents(a)
    ids = {}
    for n,points in pins.items():
        values = {labels[pos(*p)] for p in points}
        assert len(values)==1 and 0 not in values,(n,values)
        ids[n] = values.pop()
    assert len(set(ids.values()))==5
    nets = {n:(labels==i).astype('uint8') for n,i in ids.items()}
    for x,n in [(121,'SENSE'),(134,'SENSE'),(152,'SENSE'),(165,'SENSE'),(183,'DRIVE')]:
        col = (x-110)*40
        assert nets[n][:760,col-80:col+80].sum()>400,(n,x)
    return nets

live = verify(cu)
verify(cv.erode(cu,cv.getStructuringElement(cv.MORPH_ELLIPSE,(5,5))))

# Check plated transitions and all nine LED branches on the plotted
# back, in the same coordinates as the face (before assembly mirroring).
sites = [(89.15,78.1),(108.75,77.6),(130.5,77.45),
         (90.85,93.55),(112.1,93.55),(134.35,94.25),
         (92.1,114.3),(116.85,115.3),(141.3,116.1)]
rear = render('rear.gbl',72,66,100,130,40)
rmask = render('rear-mask.gbs',72,66,100,130,40)
silk = render('rear-silk.gbo',72,66,100,130,40)
assert not (silk & cv.dilate(rmask,cv.getStructuringElement(cv.MORPH_ELLIPSE,(17,17)))).any()
def at(x,y):
    return round((y-66)*40),round((x-72)*40)

holes = (base/'layers/burin-plated.drl').read_text().splitlines()
assert 'T1C0.300' in holes
via = [(x,217-y) for x,y in [tuple(map(float,l[1:].split('Y'))) for l in holes if l.startswith('X')]]
assert len(via)==3
for name,p in zip(['AIN','VCC','GND'],via):
    assert live[name][pos(*p)] and not mask[pos(*p)] and not rmask[at(*p)]
    for metal,index in [(cu,pos),(rear,at)]:
        i,j = index(*p)
        assert cv.distanceTransform(metal[i-24:i+25,j-24:j+25],cv.DIST_L2,5)[24,24]>=14

def check_routes(a):
    _,labels = cv.connectedComponents(a)
    sink,supply,ground = [labels[at(*p)] for p in via]
    assert [labels[at(x,184)] for x in (169,160,151)]==[supply,ground,sink]
    branches = []
    for x,y in sites:
        assert labels[at(x-3.4,y-4.25)]==supply
        assert labels[at(x+3.4,y)]==sink
        anode = labels[at(x-3.4,y)]
        assert labels[at(x-3.4,y-2.75)]==anode
        branches.append(anode)
    assert len(set(branches+[sink,supply,ground,0]))==13

check_routes(rear)
check_routes(cv.erode(rear,cv.getStructuringElement(cv.MORPH_ELLIPSE,(7,7))))
check_routes(cv.dilate(rear,cv.getStructuringElement(cv.MORPH_ELLIPSE,(9,9))))
_,wet,wet_stats,_ = cv.connectedComponentsWithStats(rear & rmask)
terminals = {wet[at(x+dx,y+dy)] for x,y in sites
             for dx,dy in [(-3.4,-4.25),(-3.4,-2.75),(-3.4,0),(3.4,0)]}
assert len(terminals)==36 and 0 not in terminals
j2 = [wet[at(x,184)] for x in (169,160,151)]
assert len(terminals.union(j2))==39 and min(j2)>0
areas_j2 = wet_stats[j2,cv.CC_STAT_AREA]/1600
assert min(areas_j2)>5
report.extend(['Three tented 0.30 mm PTH transitions reach AIN, VCC and GND.',
               'Rear J2, left to right: +3 V, GND, AIN. Exposed mm²: '+', '.join(f'{v:.2f}' for v in areas_j2),
               'Plotted rear legend clears solder and glazing openings by 0.20 mm in the sampled plot.',
               'Rear: 39 isolated exposed lands. Nine separate series branches; rail connectivity retained',
               'after 0.075 mm erosion, and no inter-net mergers after 0.10 mm dilation.'])
_,openings,stats,_ = cv.connectedComponentsWithStats(cu & mask)
lands = {openings[pos(*p)] for group in pins.values() for p in group}
assert 0 not in lands and len(lands)==12
areas = stats[list(lands),cv.CC_STAT_AREA]/1600
assert min(areas)>.4 and max(areas)<4,areas
report.append('Gerbv / front crop at 40 samples per mm. Five distinct nets, all endpoints connected.')
report.append('Connectivity retained after 0.05 mm radial erosion, including five hatch sample areas.')
report.append(f'Twelve independent solder openings; wettable area {min(areas):.2f}–{max(areas):.2f} mm².')
for n,a in live.items():
    dist = cv.distanceTransform(1-(cu-a),cv.DIST_L2,cv.DIST_MASK_PRECISE)
    gap = (dist[a>0].min()-np.sqrt(2))/40
    assert gap>=.15,(n,gap)
    report.append(f'{n}: sampled clearance to other copper >= {gap:.3f} mm')
    for p in pins[n]:
        assert mask[pos(*p)],p
    if n in ('DRIVE','SENSE'):
        report.append(f'  Exposed above y=153 mm: {(a[:760]&mask[:760]).sum()/1600:.2f} mm²')

def colour(a):
    return np.array([[20,24,25],[236,192,108]],np.uint8)[a]

detail = colour(cu & mask)
Image.fromarray(detail).save(base/'detail.png')
crop = (42*40,18*40,65*40,30*40)
new = Image.fromarray(detail).crop(crop)
old = Image.open(base/'previous.png')
before_after = Image.new('RGB',(920,1000),'#141819')
before_after.paste(old)
before_after.paste(new,(0,520))
before_after.save(base/'comparison.png')

# Assembly key is a print companion; all highlights come from the actual
# exposed islands, so a solder land can be found even among similar flecks.
index = np.array([[18,22,23],[112,92,58]],np.uint8)[cu & mask]
palette = {'SENSE':'#67eadb','DRIVE':'#ff7751','GND':'#d2bcff',
           'VCC':'#fcda7f','AIN':'#89beff'}
for n,group in pins.items():
    for p in group:
        index[openings==openings[pos(*p)]]=tuple(bytes.fromhex(palette[n][1:]))
# Transparent, registration-matched artwork for the offline assembly viewer.
# Keep the two contact areas separate from their solder terminals.
highlight = np.zeros((*cu.shape,4),np.uint8)
for n,group in pins.items():
    region = np.isin(openings,[openings[pos(*p)] for p in group])
    if n in ('SENSE','DRIVE'):
        region[:760] |= (live[n][:760]&mask[:760]).astype(bool)
    highlight[region] = (*bytes.fromhex(palette[n][1:]),255)
Image.fromarray(highlight).save(base/'zones.png')
key = Image.new('RGB',(1840,1120),'#121617')
key.paste(Image.fromarray(index).crop(crop).resize((1840,960),Image.Resampling.LANCZOS))
d = ImageDraw.Draw(key)
def caption(u,v,s,col='#f8edd8',size=26):
    d.text((u,v),s,anchor='mm',font=ImageFont.truetype('DejaVuSans.ttf',size),
           stroke_width=5,stroke_fill='#121617',fill=col)
for u,v,txt in [(190,72,'R1   10 MΩ'),(490,54,'Q1   BSS138'),(1438,106,'R3   1 MΩ'),
                (715,359,'R2   10 kΩ')]:
    caption(u,v,txt)
for u,v,n in [(360,775,'GND'),(612,838,'AIN'),(884,873,'VCC')]:
    caption(u,v,'+3 V' if n=='VCC' else n,palette[n],32)
for u,n in zip([155,510,850,1210,1640],palette):
    caption(u,1010,n,palette[n],32)
caption(920,1072,'Front view     /     Q1: gate upper left, source lower left, drain right     /     All resistors 0603')
key.save(base/'assembly.png')
for n,c in [('SENSE',(103,234,219)),('DRIVE',(255,119,81))]:
    detail[(live[n]&mask)>0]=c
guide = Image.fromarray(detail)
d = ImageDraw.Draw(guide)
for n,x,col in [('SENSE',149,'#67eadb'),('DRIVE',183,'#ff7751')]:
    u = (x-110)*40
    d.text((u,120),n,anchor='mm',font=ImageFont.truetype('DejaVuSans.ttf',44),
           stroke_width=7,stroke_fill='#141819',fill=col)
    d.line((u,158,u,241),fill=col,width=4)
guide.resize((2125,850),Image.Resampling.LANCZOS).save(base/'locator.png')

full = render('front.gtl',0,0,320,217,40)
fmask = render('mask.gts',0,0,320,217,40)
light = np.zeros_like(rear)
for x,y in sites:
    i,j = at(x,y)
    area = np.s_[i-24:i+24,j-48:j+48]
    front_area = np.s_[round(y*40)-24:round(y*40)+24,round(x*40)-48:round(x*40)+48]
    assert not rear[area].any() and not full[front_area].any()
    assert rmask[area].all() and fmask[front_area].all()
    zone = np.s_[i-50:i+50,j-80:j+80]
    light[zone] = rmask[zone]
report.append('Each of nine windows has a clear 2.4 × 1.2 mm central path on all four plotted layers.')
full &= fmask
for i in (0,-1):
    assert not full[i].any() and not full[:,i].any()
preview = cv.resize(full*255,(3200,2170),interpolation=cv.INTER_AREA)
palette = np.linspace(*colour([0,1]),256).astype('uint8')
face = palette[preview]
Image.fromarray(face).save(base/'front.png')
roof = face[660:1680,720:1720]
glow = cv.resize(light[:4080]*255,(1000,1020),interpolation=cv.INTER_AREA).astype(float)/255
halo = cv.GaussianBlur(glow,(0,0),14)*1.7
roof[:] = np.clip(roof+glow[:,:,None]*[245,180,45]+halo[:,:,None]*[173,63,6],0,255)
Image.fromarray(roof[:630,:800]).save(base/'windows.png')

# Assembly view: flip left-to-right once, keeping the upper edge up.
art = np.array([[20,24,25],[48,54,51]],np.uint8)[rear]
art[(rmask&rear)>0] = [244,194,109]
art[light>0] = [244,129,57]
cream = (246,237,214)
art[silk>0] = cream
back_img = Image.fromarray(art[:,::-1]).resize((2000,2600),Image.Resampling.LANCZOS)
back_img.save(base/'rear-detail.png')
key = Image.new('RGB',(6400,4340),(20,24,25))
key.paste(back_img,(148*20,66*20))
printing = render('rear-silk.gbo',0,0,320,217,20)
printing[66*20:196*20,72*20:172*20] = 0  # already rendered at 40 samples/mm
key.paste(cream,(0,0,6400,4340),Image.fromarray(printing[:,::-1]*255))
key.crop((152*20,53*20,270*20,159*20)).save(base/'rear-key.png')
key.crop((88*20,159*20,232*20,207*20)).save(base/'power.png')
key.resize((3200,2170),Image.Resampling.LANCZOS).save(base/'rear.png')
print('\n'.join(report))
(base/'checks.txt').write_text('\n'.join(report)+'\n')
