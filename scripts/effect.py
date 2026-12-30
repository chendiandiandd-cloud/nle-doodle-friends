from functools import lru_cache
import io
import json
from PIL import Image, ImageOps, ImageFont,ImageDraw

@lru_cache(maxsize=1)
def timing(assets):
    return json.loads((assets/'plan.json').read_text(encoding='utf8'))

@lru_cache(maxsize=12)
def layer(assets,offset,count):
    with (assets/'layers.dat').open('rb') as f:
        f.seek(offset)
        return Image.open(io.BytesIO(f.read(count))).convert('RGBA')

def stamp(canvas,assets,ref):
    if ref:
        o,n,x,y=ref
        pix=layer(assets,o,n)
        canvas.paste(pix,(x,y),pix)


from PIL import ImageChops
import numpy as np
import math

@lru_cache(maxsize=5)
def grade(j):
    y,x=np.ogrid[:720,:960]
    def d(cx,cy):return np.hypot(x-cx,y-cy)
    def ramp(color,a):
        pix=Image.new('RGBA',(960,720),color)
        pix.putalpha(Image.fromarray(np.clip(a*255,0,255).astype('uint8')))
        return pix
    if j==-1:return [ramp('#0e0d23',.58*(d(480,374)-209)/439)]
    if j==3:return [ramp('#170e12',.035+.25*np.clip((d(480,430)-144)/380,0,1))]
    t=[ramp(['#170923','#160d19','#130d19'][j],[.51,.57,.25][j]*np.clip((d(480,360)-170)/505,0,1))]
    if j==0:t.insert(0,ramp('#28130b',(.10+.60*np.clip((y-180)/540,0,1))+0*x))
    if j==1:t.insert(0,ramp('#ffac5b',.47*(1-d(30,410)/870)))
    if j==2:t.insert(0,ramp('#ff8653',.27*(1-d(684,680)/660)))
    return t

def render(f,images,cfg,assets):
    plan=timing(assets)
    if f<518:
        t=min(413,f*24//30)
        shots=plan['shots']
        k=max(j for j,q in enumerate(shots) if q['from']<=t)
        q=shots[k]
        u=(t-q['from'])/((shots[k+1]['from'] if k<4 else 414)-q['from'])
        x,y,w=q['view'];zoom=1+q['push']*.5*(1-math.cos(math.pi*u))
        width=w/zoom;ox=x+(w-width)/2;oy=y+(w-width)*.375
        j=-1;idx=int(q['plate']!=56);a,b=800,(1600/3 if idx else 600)
    elif f<785:
        j=0 if f<598 else 1 if f<691 else 2
        u=(f-[518,598,691][j])/[79,92,93][j]
        sc=[1.24,1.129+.009*u,1.05][j]
        ox=[155+29*u,94+22*u+2*math.sin(5*u),46+12*u][j]
        oy=[205+22*u,139+4*math.sin(3*u),229+4*u+2*math.sin(7*u)][j]
        a,b=[(960,960),(1100,840),(1080,950)][j]
        width=960/sc;idx=j+2
    else:
        j=3
    if j!=3:
        src=images[idx]
        if hasattr(src,'at'):src=src.at(f-518)
        sw,sh=src.size
        k=min(sw/a,sh/b)
        left=(sw-k*a)/2+k*ox;top=(sh-k*b)/2+k*oy
        if j>=0:
            k=min(sw/(960,2400,1080)[j],sh/b)
            left=k*ox
            top=min(sh-b*k,(720,108,0)[j]*k)+k*oy
        # An affine viewport preserves the original push-in and edge framing.
        scale=k*width/960
        left=max(0,min(sw-scale*960,left))
        top=max(0,min(sh-scale*720,top))
        out=src.transform((960,720),Image.Transform.AFFINE,(scale,0,left,0,scale,top),Image.Resampling.BILINEAR,fillcolor='#121111')
        if j>=0:
            out=ImageChops.multiply(out,Image.new('RGB',out.size,['#e9b486','#ffdba1','#8bb2be'][j]))
    else:
        out=Image.new('RGB',(960,720))
        out.paste(ImageOps.fit(images[5],(720,720),centering=(1,0)),(120,0))
    if j==-1 and 19<=t<35:
        base=ImageOps.colorize(out.convert('L'),black='#00121f',white='#adf3ff',mid='#287ba2')
        out=Image.blend(out,base,min(1,(35-t)/3))
    if j==-1:stamp(out,assets,plan['frames'][f])
    for tint in grade(j):out.paste(tint,(0,0),tint)
    if j!=-1:stamp(out,assets,plan['frames'][f])
    if j==3:
        out.paste('black',(0,0,120,720));out.paste('black',(840,0,960,720))
    return out
