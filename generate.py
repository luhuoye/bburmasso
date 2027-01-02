from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageEnhance
from fontTools.ttLib import TTFont
import random,json,uuid,math
import numpy as np, cv2
from common import fonts,chars
from cryptography.fernet import Fernet
from vault import getkey

def fontfile():
    for f in fonts():
        if 'nuosusil' in f.name.lower().replace(' ',''):
            t=TTFont(f); cmap=t.getBestCmap();t.close()
            if all(ord(c) in cmap for c in chars()): return f
    raise RuntimeError('缺少覆盖1165字的 NuosuSIL 字体')
KINDS=['clean','gaussian','motion','rotate','perspective','elastic','noise','stain','shadow','bleed','damage','exposure','stretch']
def run(root,n,level=1,weights=None):
    root=Path(root); f=fontfile(); enc=Fernet(getkey(root,True)); rng=random.Random(); labels={}; alphabet=chars()
    imgs=root/'images'; imgs.mkdir(parents=True,exist_ok=True)
    if n<1: raise ValueError('图片数量必须为正数')
    pool=alphabet*10 if not (root.parent/'coverage_done').exists() else []; rng.shuffle(pool)
    # First ten copies per character are guaranteed; longer mixed lines supplement coverage.
    mixed=set(rng.sample(range(n),math.ceil(n/2))); long=set(rng.sample(range(n),math.ceil(n/2)))
    kinds=KINDS[:5] if level<=0 else KINDS
    for i in range(n):
        text=pool[i] if i<len(pool) else rng.choice(alphabet)
        weak=(weights or {}).get('weak_chars',{})
        if weak and i>=len(pool) and rng.random()<0.65:
            candidates=[c for c in weak if c in alphabet]
            if candidates: text=rng.choices(candidates,weights=[max(1,weak[c]) for c in candidates],k=1)[0]
        if i in long: text+=''.join(rng.choices(alphabet,k=rng.randint(10,18)))
        if i in mixed: text+=rng.choice(['ABC','abc','123','!?','，。','中文','汉字'])
        size=rng.randint(28,64); font=ImageFont.truetype(str(f),size)
        bg=rng.choice(['white','#eee2c9','#dce2e5','#f5f0e5']); fg=rng.choice(['black','#26344c','#633030','#31533a'])
        layout=rng.choice(['line','vertical','multiline','offset']); cols=1 if layout=='vertical' else rng.randint(3,8) if layout in ('multiline','offset') else len(text)
        w=max(180,cols*(size+10)+80);h=max(150,math.ceil(len(text)/cols)*(size+18)+70)
        im=Image.new('RGB',(w,h),bg); d=ImageDraw.Draw(im); boxes=[]
        for j,c in enumerate(text):
            x=25+(j%cols)*(size+10)+(rng.randint(0,8) if layout=='offset' else 0);y=20+(j//cols)*(size+18)
            fs=rng.randint(max(18,size-6),size+6); ff=ImageFont.truetype(str(f),fs)
            color=fg if rng.random()<.7 else rng.choice(['#243a72','#702c22','#25533a'])
            # NuosuSIL may lack CJK; use Windows system CJK font for non-Yi if available.
            if ord(c)<0xA000 and ord(c)>0x2fff:
                for path in [Path('C:/Windows/Fonts/msyh.ttc'),Path('C:/Windows/Fonts/simsun.ttc')]:
                    if path.exists(): ff=ImageFont.truetype(str(path),fs);break
            d.text((x,y),c,font=ff,fill=color); b=d.textbbox((x,y),c,font=ff);boxes.append({'text':c,'box':list(b),'size':fs,'color':color})
        kind=rng.choices(kinds,weights=[max(.1,float((weights or {}).get(k,1))) for k in kinds])[0]
        # Geometry is recorded in image coordinates; transform bounding boxes with the same mapping.
        mat=None; parameters={}
        if kind=='gaussian':
            radius=rng.uniform(.1,1.2) if level<0 else rng.uniform(.3,6)
            parameters['radius']=radius; im=im.filter(ImageFilter.GaussianBlur(radius))
        elif kind=='motion':
            k=rng.choice([3,5] if level<0 else [3,5,9,15]);ker=np.zeros((k,k),np.float32);ker[k//2,:]=1/k;im=Image.fromarray(cv2.filter2D(np.asarray(im),-1,ker))
        elif kind=='rotate':
            angle=rng.uniform(-8,8) if level<0 else rng.uniform(-25,25);mat=cv2.getRotationMatrix2D((w/2,h/2),angle,1);im=Image.fromarray(cv2.warpAffine(np.asarray(im),mat,(w,h),borderValue=Image.new('RGB',(1,1),bg).getpixel((0,0))))
        elif kind=='perspective':
            src=np.float32([[0,0],[w-1,0],[w-1,h-1],[0,h-1]]);dx=w*(.025 if level<0 else .08);dy=h*(.025 if level<0 else .08);dst=np.float32([[dx,dy],[w-1-dx,0],[w-1,h-1-dy],[0,h-1]])
            mat=cv2.getPerspectiveTransform(src,dst);im=Image.fromarray(cv2.warpPerspective(np.asarray(im),mat,(w,h),borderValue=Image.new('RGB',(1,1),bg).getpixel((0,0))))
        elif kind=='stretch':
            sx,sy=rng.choice([(1.5,1),(1,1.5)]);im=im.resize((int(w*sx),int(h*sy)));mat=np.array([[sx,0,0],[0,sy,0]])
        elif kind=='exposure': im=ImageEnhance.Brightness(im).enhance(rng.choice([.35,.55,1.7,2.4]))
        elif kind in ('shadow','bleed'):
            layer=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if kind=='bleed' else im; im=Image.blend(im,layer,.2)
        elif kind in ('noise','stain','damage'):
            d=ImageDraw.Draw(im)
            for _ in range(rng.randint(30,180)):
                x=rng.randrange(w);y=rng.randrange(h);r=rng.randint(1,max(1,int(size*0.025))) if kind=='noise' else rng.randint(1,18 if kind=='stain' else 5);col=rng.choice(['#9b8b73','#594f42','#3e5365','#bcb0a0']);b=(x,y,x+r,y+r)
                if rng.randrange(3)==0:d.rectangle(b,fill=col)
                elif rng.randrange(2):d.ellipse(b,fill=col)
                else:d.polygon([(x,y),(x+r,y+r),(x-r,y+r)],fill=col)
        elif kind=='elastic':
            yy,xx=np.indices((h,w),dtype=np.float32);im=Image.fromarray(cv2.remap(np.asarray(im),xx+3*np.sin(yy/13),yy+3*np.sin(xx/19),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE))
        for b in boxes:
            if mat is not None:
                x,y,x2,y2=b['box'];pts=np.float32([[[x,y],[x2,y],[x2,y2],[x,y2]]]);p=cv2.perspectiveTransform(pts,mat) if mat.shape==(3,3) else cv2.transform(pts,mat);p=p[0];b['box']=[float(p[:,0].min()),float(p[:,1].min()),float(p[:,0].max()),float(p[:,1].max())]
        name='IMG'+uuid.uuid4().hex.upper()+'.png';im.save(imgs/name);print(f'PROGRESS generate {i+1} {n}',flush=True);labels[name]={'text':text,'type':kind,'layout':layout,'size':im.size,'boxes':boxes,'difficulty':level,'parameters':parameters,'font':f.name,'geometry':'approximate' if kind=='elastic' else 'bbox'}
    (root/'private'/'truth.enc').write_bytes(enc.encrypt(json.dumps(labels,ensure_ascii=False).encode()))
    if n>=11650 and pool: (root.parent/'coverage_done').touch()
