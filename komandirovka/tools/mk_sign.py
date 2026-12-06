import sys
from PIL import Image, ImageDraw, ImageFont
lines=sys.argv[2].split("|"); out=sys.argv[1]
W,H=1200,900
im=Image.new("RGB",(W,H),(70,74,82)); d=ImageDraw.Draw(im)
d.line([(600,60),(230,300)],fill=(185,143,73),width=8); d.line([(600,60),(970,300)],fill=(185,143,73),width=8)
d.ellipse([582,42,618,78],fill=(185,143,73))
d.rounded_rectangle([110,260,1090,820],radius=46,fill=(0xEF,0xE3,0xC8),outline=(185,143,73),width=14)
d.rounded_rectangle([146,296,1054,784],radius=30,outline=(0x7C,0x64,0x36),width=3)
size=132
def font(s):
    f=ImageFont.truetype("assets/Lora-Variable.ttf",s); f.set_variation_by_axes([700]); return f
f=font(size)
while max(d.textlength(l,font=f) for l in lines)>820: size-=4; f=font(size)
y=540-len(lines)*size*0.62
for l in lines:
    d.text(((W-d.textlength(l,font=f))/2,y),l,font=f,fill=(0x2A,0x1E,0x10)); y+=size*1.22
im.save(out,quality=95); print(out,size)
