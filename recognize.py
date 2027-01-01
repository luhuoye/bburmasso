"""Blind baseline recognizer: reads only image input and font templates."""
import sys,json
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageFont,ImageDraw
from fontTools.ttLib import TTFont
from common import fonts,chars
def norm(a):
    ys,xs=np.where(a>0)
    if not len(xs): return None
    a=a[ys.min():ys.max()+1,xs.min():xs.max()+1]
    h,w=a.shape; scale=min(28/w,28/h)
    a=cv2.resize(a,(max(1,round(w*scale)),max(1,round(h*scale))),interpolation=cv2.INTER_AREA)
    b=np.zeros((32,32),np.uint8);h,w=a.shape;b[(32-h)//2:(32-h)//2+h,(32-w)//2:(32-w)//2+w]=a
    return b
def templates():
    out=[]
    for f in fonts():
        try:
            t=TTFont(f); cmap=t.getBestCmap();t.close(); font=ImageFont.truetype(str(f),64)
            for c in chars()+list('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789，。!?'):
                if ord(c) not in cmap: continue
                im=Image.new('L',(120,120),0);ImageDraw.Draw(im).text((8,0),c,font=font,fill=255)
                a=norm(np.array(im))
                if a is not None: out.append((c,a.astype(np.float32)/255))
        except Exception: continue
    if not out: raise RuntimeError('没有可用的彝文字体')
    return out
def recognize(folder, model=None):
    ts=templates(); results={}
    if model:
        import learn
        ts.extend(learn.load(model))
    paths=[p for p in sorted(Path(folder).rglob('*')) if p.is_file() and p.suffix.lower() in ('.png','.jpg','.jpeg','.bmp','.tif','.tiff')]
    for i,p in enumerate(paths):
        im=np.array(Image.open(p).convert('L')); _,bw=cv2.threshold(im,0,255,cv2.THRESH_BINARY_INV+cv2.THRESH_OTSU)
        if np.mean(bw)>127: bw=255-bw
        cols=np.where(np.any(bw>0,axis=0))[0]
        groups=np.split(cols,np.where(np.diff(cols)>2)[0]+1) if len(cols) else []
        s=''; items=[]
        for g in groups:
            if len(g)==0: continue
            a=norm(bw[:,g[0]:g[-1]+1])
            if a is None: continue
            a=a.astype(np.float32)/255
            c=min(ts,key=lambda t:float(np.mean((a-t[1])**2)))[0];s+=c
            ys=np.where(np.any(bw[:,g[0]:g[-1]+1]>0,axis=1))[0]
            if len(ys):
                x,y,x2,y2=int(g[0]),int(ys[0]),int(g[-1]+1),int(ys[-1]+1)
                rgb=np.array(Image.open(p).convert('RGB'))[y:y2,x:x2]; mask=bw[y:y2,x:x2]>0
                col=np.median(rgb[mask],axis=0).astype(int) if mask.any() else [0,0,0]
                items.append({'text':c,'box':[x,y,x2,y2],'color':''.join(f'{v:02x}' for v in col)})
        results[str(p.relative_to(folder))]={'text':s,'size':list(Image.open(p).size),'items':items}
        print(f'PROGRESS recognize {i+1} {len(paths)}',flush=True)
    return results
if __name__=='__main__':
    Path(sys.argv[2]).write_text(json.dumps(recognize(sys.argv[1]),ensure_ascii=False),encoding='utf-8')
