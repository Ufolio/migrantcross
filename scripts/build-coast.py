"""Draws the coastline on the homepage map: writes the path with id="coast" in index.html. Run by hand, only if it ever needs redoing.

The shoreline is GSHHG at full resolution (Wessel and Smith, LGPL), as packed in the conda-forge package
basemap-data-hires: take gshhs_f.dat and gshhsmeta_f.dat out of it and pass the folder they're in:

    pip install numpy shapely
    python scripts/build-coast.py path/to/folder

It's kept to about 60 metres through the Strait and made simpler further out, so the page stays light. Units are the map's own (AREA in index.html).
"""
import sys
from pathlib import Path
import numpy as np,math,re
from shapely.geometry import Polygon,box
from shapely.ops import unary_union
from shapely.validation import make_valid

SRC = Path(sys.argv[1])
A=((50.5796,.7),(51.4002,2.6004));mer=lambda la:np.log(np.tan(np.pi/4+np.radians(la)/2))
T,B=mer(A[1][0]),mer(A[0][0])
X=lambda lo:(lo-A[0][1])/(A[1][1]-A[0][1])*1000;Y=lambda la:(T-mer(la))/(T-B)*686
FR=box(-1841.7,-1199.2,2683.6,2610.2); lon0,lon1=-2.9,5.9
polys=[]
f=open(SRC / 'gshhs_f.dat','rb')
for l in open(SRC / 'gshhsmeta_f.dat'):
    p=l.split();lev=int(p[0]);area=float(p[1]);s,n=float(p[3]),float(p[4]);st,nb=int(p[5]),int(p[6])
    if lev!=1 or n<48 or s>53 or area<.15: continue
    f.seek(st);a=np.frombuffer(f.read(nb),'<f4').reshape(-1,2).astype(float)
    lo=a[:,0]
    if lo.min()>180: lo=lo-360
    if lo.max()<lon0 or lo.min()>lon1: continue
    la=np.clip(a[:,1],-80,80);g=Polygon(np.c_[X(lo),Y(la)])
    g=make_valid(g).intersection(FR)
    if not g.is_empty: polys.append(g)
land=unary_union(polys)
near=box(-250,-330,1500,1000)
mid=box(-900,-700,2100,1500)
def simp(g,t,mn):
    g=g.simplify(t); gs=[q for q in getattr(g,'geoms',[g]) if q.geom_type=='Polygon' and q.area>mn]; return unary_union(gs)
out=unary_union([simp(land.intersection(near),.45,1.2).buffer(.02),simp(land.intersection(mid).difference(near),1.5,12).buffer(.02),simp(land.difference(mid),5,80).buffer(.02)]).simplify(.12)
d='';n=0
for q in sorted((q for q in getattr(out,'geoms',[out]) if q.geom_type=='Polygon'),key=lambda q:-q.area):
    for r in [q.exterior,*[i for i in q.interiors if Polygon(i).area>3]]:
        c=[(round(x,1),round(y,1)) for x,y in r.coords[:-1]];c=[p for i,p in enumerate(c) if i==0 or p!=c[i-1]]
        # relative steps: about half the size
        px,py=c[0];d+=f'M{px:g} {py:g}l';out2=[]
        for x,y in c[1:]:
            dx,dy=round(x-px,1),round(y-py,1);px,py=round(px+dx,1),round(py+dy,1)
            out2.append(re.sub(r'(?<![\d])0\.','.',f'{dx:g}')+(' ' if dy>=0 else '')+re.sub(r'(?<![\d])0\.','.',f'{dy:g}'));n+=1
        d+=re.sub(r' (?=-)','',' '.join(out2))+'z'
page=Path(__file__).resolve().parent.parent/'index.html'
s,k=re.subn(r'(<path id="coast" d=")[^"]*"',lambda m:m.group(1)+d+'"',page.read_text())
assert k==1
page.write_text(s);print(n,'points,',len(d),'bytes')
