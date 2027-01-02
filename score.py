import json, shutil
from difflib import SequenceMatcher
from pathlib import Path
from cryptography.fernet import Fernet
from vault import getkey

def run(root,result):
    root=Path(root);truth=json.loads(Fernet(getkey(root)).decrypt((root/'private/truth.enc').read_bytes()));pred=json.loads(Path(result).read_text(encoding='utf-8'))
    def dist(a,b):
        row=list(range(len(b)+1))
        for i,x in enumerate(a,1):
            nxt=[i]
            for j,y in enumerate(b,1):nxt.append(min(nxt[-1]+1,row[j]+1,row[j-1]+(x!=y)))
            row=nxt
        return row[-1]
    total=errors=0;types={};weak={}
    # Export ground truth only after blind recognition has finished.
    home=root.parent.parent
    yes=home/'yes_png'/root.name; no=home/'no_png'/root.name
    yes.mkdir(parents=True,exist_ok=True);no.mkdir(parents=True,exist_ok=True)
    metadata=root/'recognition_details.json'
    details={}

    for k,v in truth.items():
        a=v['text']; b=pred.get(k,{}).get('text','')
        for op,i,j,_,_ in SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
            if op in ('replace','delete'):
                for c in a[i:j]:
                    if 0xA000<=ord(c)<=0xA48C: weak[c]=weak.get(c,0)+1
        ok=k in pred and a==b
        target=yes if ok else no
        source=root/'images'/k
        if source.exists(): shutil.copy2(source,target/k)
        details[k]={'generated':v,'recognized':pred.get(k,{}),'success':ok,'edit_distance':dist(a,b)}
        n=len(v['text']);e=dist(v['text'],pred.get(k,{}).get('text',''));total+=n;errors+=e
        t=types.setdefault(v['type'],{'characters':0,'errors':0,'images':0});t['characters']+=n;t['errors']+=e;t['images']+=1
    metadata.write_text(json.dumps(details,ensure_ascii=False,indent=2),encoding='utf-8')
    for folder in (yes,no):
        subset={k:v for k,v in details.items() if v['success']==(folder==yes)}
        (folder/'details.json').write_text(json.dumps(subset,ensure_ascii=False,indent=2),encoding='utf-8')
    return {'characters':total,'errors':errors,'accuracy':max(0,1-errors/max(1,total)),'by_type':types,'weak_chars':weak}
