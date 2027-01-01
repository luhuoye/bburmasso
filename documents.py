"""Word layout from recognition output only; no access to ground truth."""
from docx import Document
from docx.shared import Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.oxml.ns import nsmap
nsmap['v']='urn:schemas-microsoft-com:vml'
from pathlib import Path

def export(path, size, items):
    doc=Document(); sec=doc.sections[0]; w,h=size
    sec.page_width=Pt(max(72,w*.75));sec.page_height=Pt(max(72,h*.75))
    sec.top_margin=sec.bottom_margin=sec.left_margin=sec.right_margin=Pt(0)
    p=doc.add_paragraph();p.paragraph_format.space_after=Pt(0)
    for item in items:
        x,y,x2,y2=item['box']; run=p.add_run();r=run._r
        pict=OxmlElement('w:pict');shape=OxmlElement('v:shape')
        shape.set('style',f'position:absolute;margin-left:{x*.75:.2f}pt;margin-top:{y*.75:.2f}pt;width:{max(1,x2-x)*.75:.2f}pt;height:{max(1,y2-y)*.75:.2f}pt;z-index:1')
        shape.set('type','#_x0000_t202');shape.set('filled','f');shape.set('stroked','f')
        tb=OxmlElement('v:textbox');tb.set('inset','0,0,0,0');content=OxmlElement('w:txbxContent');pp=OxmlElement('w:p');rr=OxmlElement('w:r');rp=OxmlElement('w:rPr')
        sz=OxmlElement('w:sz');sz.set(qn('w:val'),str(max(2,round((y2-y)*1.5))));rp.append(sz)
        color=OxmlElement('w:color');color.set(qn('w:val'),item.get('color','000000').lstrip('#'));rp.append(color);rr.append(rp)
        t=OxmlElement('w:t');t.text=item['text'];rr.append(t);pp.append(rr);content.append(pp);tb.append(content);shape.append(tb);pict.append(shape);r.append(pict)
    doc.save(path)
