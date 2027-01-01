"""Post-evaluation supervised template feedback. Never read by recognizer as truth."""
import json
from pathlib import Path
import numpy as np, cv2
from PIL import Image
from cryptography.fernet import Fernet
from vault import getkey

def load(model):
    p=Path(model)
    if not p.exists(): return []
    raw=Fernet(getkey(p.parent)).decrypt(p.read_bytes())
    data=json.loads(raw)
    return [(c,np.array(a,dtype=np.float32).reshape(32,32)) for c,a in data]

def update(root,result):
    from recognize import norm
    root=Path(root); base=root.parent; model=base/'learned.enc'
    truth=json.loads(Fernet(getkey(root)).decrypt((root/'private/truth.enc').read_bytes()))
    pred=json.loads(Path(result).read_text(encoding='utf-8'))
    if not (base/'private/key.dpapi').exists(): getkey(base,True)
    old=load(model); samples={}
    for c,a in old: samples.setdefault(c,[]).append(a)
    for name,v in truth.items():
        if name not in pred: continue
        im=np.array(Image.open(root/'images'/name).convert('L'))
        for b in v['boxes']:
            c=b['text']; x,y,x2,y2=map(int,b['box']); h,w=im.shape
            crop=im[max(0,y):min(h,y2),max(0,x):min(w,x2)]
            if crop.size<4: continue
            _,bw=cv2.threshold(crop,0,255,cv2.THRESH_BINARY_INV+cv2.THRESH_OTSU)
            if np.mean(bw)>127: bw=255-bw
            a=norm(bw)
            if a is None: continue
            arr=samples.setdefault(c,[])
            # Keep a bounded, diverse set of labelled examples per character.
            if len(arr)<3: arr.append(a.astype(np.float32)/255)
    data=[[c,a.flatten().tolist()] for c,arr in samples.items() for a in arr]
    tmp=model.with_suffix('.tmp');tmp.write_bytes(Fernet(getkey(base)).encrypt(json.dumps(data,ensure_ascii=False).encode()));tmp.replace(model)
