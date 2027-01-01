"""Private generator and encrypted ground truth. Never pass the private directory to OCR."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
from fontTools.ttLib import TTFont
import random,json,uuid,os
from common import fonts,chars
from cryptography.fernet import Fernet

def cipher():
    key=os.environ.get('BBURMASSO_KEY')
    if not key: raise RuntimeError('需要输入批次加密密钥')
    return Fernet(key.encode())

def fontfile():
    for f in fonts():
        if 'nuosusil' not in f.name.lower().replace(' ',''): continue
        t=TTFont(f); cmap=t.getBestCmap();t.close()
        if all(ord(c) in cmap for c in chars()): return f
    raise RuntimeError('请放入覆盖全部1165字的 NuosuSIL 字体')

def run(out,n):
    f=fontfile(); enc=cipher(); out=Path(out); imgs=out/'images'; private=out/'private'; seed=out/'initial_named';
    for d in (imgs,private,seed): d.mkdir(parents=True,exist_ok=True)
    rng=random.Random(); labels={}; alphabet=chars()
    # Each character has a clean reference image; only the generator owns these names.
    for c in alphabet:
        font=ImageFont.truetype(str(f),72); im=Image.new('RGB',(128,128),'white'); d=ImageDraw.Draw(im)
        b=d.textbbox((0,0),c,font=font);d.text(((128-(b[2]-b[0]))/2-b[0],(128-(b[3]-b[1]))/2-b[1]),c,font=font,fill='black')
        im.save(seed/(c+'.png'))
    for i in range(n):
        c=alphabet[i] if i<len(alphabet) else rng.choice(alphabet)
        text=c if i<len(alphabet) else ''.join(rng.choices(alphabet,k=rng.choice([1,2,3,5,8])))
        if i>=len(alphabet) and rng.random()<.4: text+=rng.choice(['ABC','abc','123','，。','!?'])
        size=rng.randint(32,90); font=ImageFont.truetype(str(f),size)
        bg=rng.choice(['white','#eee2c9','#dce2e5','#f5f0e5']); fg=rng.choice(['black','#26344c','#633030','#31533a'])
        layout=rng.choice(['line','vertical','multiline','offset']) if i>=len(alphabet) else 'line'
        lines=list(text) if layout=='vertical' else [text[:3],text[3:]] if layout=='multiline' and len(text)>3 else [text]
        width=max(160,max(len(s) for s in lines)*size+60); height=max(140,len(lines)*(size+18)+50)
        im=Image.new('RGB',(width,height),bg); d=ImageDraw.Draw(im)
        for j,s in enumerate(lines): d.text((25+(rng.randint(0,12) if layout=='offset' else 0),15+j*(size+18)),s,font=font,fill=fg)
        kinds=['clean','blur','shadow','stain','rotate','damage','bleed','warp']
        weights=json.loads(os.environ.get('BBURMASSO_WEIGHTS','{}'))
        kind='clean' if i<len(alphabet) else rng.choices(kinds,weights=[max(1,float(weights.get(k,1))) for k in kinds])[0]
        if kind=='blur': im=im.filter(ImageFilter.GaussianBlur(rng.uniform(.5,2)))
        if kind in ('shadow','bleed'):
            layer=ImageChops.offset(im,3,2) if kind=='shadow' else ImageChops.offset(im.transpose(Image.Transpose.FLIP_LEFT_RIGHT),5,4)
            im=Image.blend(im,layer,.25 if kind=='shadow' else .13)
        if kind=='stain':
            d=ImageDraw.Draw(im)
            for _ in range(5):
                x=rng.randrange(im.width);y=rng.randrange(im.height);d.ellipse((x,y,x+12,y+7),fill='#b5a68d')
        if kind=='rotate': im=im.rotate(rng.uniform(-12,12),expand=True,fillcolor=bg)
        if kind=='damage':
            x=rng.randrange(im.width);ImageDraw.Draw(im).rectangle((x,0,x+3,im.height),fill=bg)
        if kind=='warp':
            w,h=im.size; im=im.transform((w,h),Image.Transform.QUAD,(0,0,0,h,w,h-8,w,5),fillcolor=bg)
        name='IMG'+uuid.uuid4().hex[:16].upper()+'.png';im.save(imgs/name);labels[name]={'text':text,'type':kind,'layout':layout}
    (private/'truth.enc').write_bytes(enc.encrypt(json.dumps(labels,ensure_ascii=False).encode()))
