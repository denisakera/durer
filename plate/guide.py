"""Make the separate touch locator from gold.png using Pillow."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

base = Path(__file__).resolve().parent
canvas = Image.new("RGB", (1500, 760), "#171c1f")
image = Image.open(base/"gold.png").crop((1140, 1330, 2140, 1690))
canvas.paste(image.resize((1500, 540), Image.Resampling.LANCZOS), (0, 110))
draw = ImageDraw.Draw(canvas, "RGBA")
gold = "#e9be6a"
paper = "#f5edd9"
def label(x,y,text,size,color=paper,anchor="lm"):
    draw.text((x,y),text,font=ImageFont.truetype("DejaVuSans.ttf",size),
              fill=color,anchor=anchor)

label(40,54,"1518   /   TOUCH PLATE",28,gold)
label(1460,54,"Front detail     •     320 × 217 mm",24,paper,"rm")
for left,right,color,text in [(540,744,"#a1edd8","E1   /   DRIVE"),(753,945,"#f9b6a1","E2   /   SENSE")]:
    draw.rectangle((left,290,right,374),outline=color,width=4)
    x = (left+right)//2
    draw.line((x,290,x,228),fill=color,width=3)
    draw.rounded_rectangle((x-91,177,x+91,228),6,fill="#171c1f")
    label(x,203,text,21,color,"mm")
label(40,705,"Bridge both sets of gold strokes at the centre seam.",28)
label(1460,705,"AIN   /   active low",24,gold,"rm")
canvas.save(base/"contacts.png")
