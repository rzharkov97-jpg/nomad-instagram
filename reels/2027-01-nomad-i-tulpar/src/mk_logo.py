import sys, numpy as np
from PIL import Image, ImageFilter
W,H=1080,1920
src=Image.open(sys.argv[1]).convert("RGBA"); out=sys.argv[2]
print("logo", src.size, src.getbbox())
src=src.crop(src.getbbox())
def bg():
    y=np.linspace(0,1,H)[:,None]; x=np.linspace(0,1,W)[None,:]
    top=np.array([0x14,0x12,0x0F],float); bot=np.array([0x0B,0x0A,0x08],float)
    a=(top[None,None,:]*(1-y[...,None])+bot[None,None,:]*y[...,None])*np.ones((H,W,1))
    # warm glow behind the emblem
    d=np.sqrt(((x-0.5)*W)**2+((y-0.40)*H)**2)
    g=np.exp(-(d/520.0)**2)[...,None]*np.array([0xB9,0x8F,0x49],float)*0.20
    return np.clip(a+g,0,255)
def gold(logo,w):
    s=logo.resize((w,int(logo.height*w/logo.width)),Image.LANCZOS)
    a=np.asarray(s).astype(float); lum=a[...,:3].mean(-1)/255.0; al=a[...,3:]/255.0
    lum=(lum-lum[al[...,0]>0.5].min())/(np.ptp(lum[al[...,0]>0.5])+1e-6)
    lo=np.array([0x8C,0x67,0x2C],float); hi=np.array([0xF3,0xD9,0x9A],float)
    rgb=lo[None,None,:]*(1-lum[...,None])+hi[None,None,:]*lum[...,None]
    return rgb,al
b=bg(); rgb,al=gold(src,860)
h,w=al.shape[:2]; x0=(W-w)//2; y0=int(H*0.42-h*0.5)
b[y0:y0+h,x0:x0+w]=b[y0:y0+h,x0:x0+w]*(1-al)+rgb*al
Image.fromarray(b.astype("uint8")).save(out,quality=95)
print("saved",out,(x0,y0,w,h))
