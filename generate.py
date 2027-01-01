from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
from fontTools.ttLib import TTFont
import random,json,uuid,math
import numpy as np
import cv2
from common import fonts,chars
from cryptography.fernet import Fernet
from vault import getkey

def fontfile():
    for f in fonts():
        if 'nuosusil' not in f.name.lower().replace(' ',''): continue
        t=TTFont(f); cmap=t.getBestCmap();t.close()
        if all(ord(c) in cmap for c in chars()): return f
    raise RuntimeError('缺少覆盖1165字的 NuosuSIL 字体')
KINDS=['clean','gaussian','motion','defocus','rotate','perspective','elastic','noise','stain','shadow','bleed','damage']
def run(root,n,level=1,weights=None):
    root=Path(root); f=fontfile(); enc=Fernet(getkey(root,True)); rng=random.Random(); labels={}; alphabet=chars()
    imgs=root/'images'; seed=root/'initial_named'; imgs.mkdir(parents=True,exist_ok=True);seed.mkdir(exist_ok=True)
    if (root/'private'/'truth.enc').exists(): raise RuntimeError('批次已存在')
    for c in alphabet:
        font=ImageFont.truetype(str(f),72); im=Image.new('RGB',(128,128),'white'); d=ImageDraw.Draw(im);b=d.textbbox((0,0),c,font=font);d.text(((128-b[2]+b[0])/2-b[0],(128-b[3]+b[1])/2-b[1]),c,font=font,fill='black');im.save(seed/(c+'.png'))
    weights=weights or {}; kinds=KINDS[:7] if level==0 else KINDS
    for i in range(n):
        text=alphabet[i] if i<len(alphabet) else ''.join(rng.choices(alphabet,k=rng.choice([1,2,3,5,8])))
        if i>=len(alphabet) and rng.random()<.35: text+=rng.choice(['ABC','abc','123','!?'])
        size=rng.randint(32,90); font=ImageFont.truetype(str(f),size)
        bg=rng.choice(['white','#eee2c9','#dce2e5','#f5f0e5']);fg=rng.choice(['black','#26344c','#633030','#31533a'])
        layout='line' if i<len(alphabet) else rng.choice(['line','vertical','multiline','offset','columns'])
        lines=list(text) if layout=='vertical' else [text[j:j+3] for j in range(0,len(text),3)] if layout in ('multiline','columns') else [text]
        if layout=='columns': lines=lines[::-1]
        w=max(160,max(map(len,lines))*size+70);h=max(140,len(lines)*(size+18)+50)
        im=Image.new('RGB',(w,h),bg);d=ImageDraw.Draw(im)
        for j,s in enumerate(lines): d.text((25+(rng.randint(0,20) if layout=='offset' else 0),15+j*(size+18)),s,font=font,fill=fg)
        kind='clean' if i<len(alphabet) else rng.choices(kinds,weights=[max(.1,float(weights.get(k,1))) for k in kinds])[0]
        if kind=='gaussian': im=im.filter(ImageFilter.GaussianBlur(rng.uniform(.5,3)))
        elif kind=='motion':
            a=np.asarray(im); k=rng.choice([3,5,9]); kernel=np.zeros((k,k),np.float32);kernel[k//2,:]=1/k;im=Image.fromarray(cv2.filter2D(a,-1,kernel))
        elif kind=='defocus': im=im.filter(ImageFilter.BoxBlur(rng.uniform(1,3)))
        elif kind=='rotate': im=im.rotate(rng.uniform(-25,25),expand=True,fillcolor=bg)
        elif kind=='perspective':
            a=np.asarray(im); dx=min(w//8,25);dy=min(h//8,20);src=np.float32([[0,0],[w-1,0],[w-1,h-1],[0,h-1]]);dst=np.float32([[dx,dy],[w-1-dx,0],[w-1,h-1-dy],[0,h-1]]);im=Image.fromarray(cv2.warpPerspective(a,cv2.getPerspectiveTransform(src,dst),(w,h),borderValue=tuple(Image.new('RGB',(1,1),bg).getpixel((0,0)))))
        elif kind=='elastic':
            a=np.asarray(im); yy,xx=np.indices((h,w),dtype=np.float32);mx=xx+3*np.sin(yy/13);my=yy+3*np.sin(xx/19);im=Image.fromarray(cv2.remap(a,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE))
        elif kind in ('shadow','bleed'):
            layer=ImageChops.offset(im,4,3) if kind=='shadow' else ImageChops.offset(im.transpose(Image.Transpose.FLIP_LEFT_RIGHT),7,5);im=Image.blend(im,layer,.25 if kind=='shadow' else .16)
        elif kind in ('stain','noise','damage'):
            d=ImageDraw.Draw(im)
            if kind=='damage':
                x=rng.randrange(w);d.rectangle((x,0,x+rng.randint(2,7),h),fill=bg)
            else:
                for _ in range(rng.randint(15,100)):
                    x=rng.randrange(w);y=rng.randrange(h);r=rng.randint(1,12 if kind=='stain' else 4);color=rng.choice(['#a69b88','#79706a','#bcb0a0','#576b7a']);box=(x,y,x+r,y+r)
                    shape=rng.randrange(3)
                    if shape==0:d.ellipse(box,fill=color)
                    elif shape==1:d.rectangle(box,fill=color)
                    else:d.polygon([(x,y),(x+r,y+r),(x-r,y+r)],fill=color)
        name='IMG'+uuid.uuid4().hex.upper()+'.png';im.save(imgs/name);labels[name]={'text':text,'type':kind,'layout':layout}
    (root/'private'/'truth.enc').write_bytes(enc.encrypt(json.dumps(labels,ensure_ascii=False).encode()))
