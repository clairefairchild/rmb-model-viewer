from PIL import Image
import numpy as np,json
from pathlib import Path
out=Path(__file__).resolve().parents[1]
a=np.asarray(Image.open('/tmp/totb-reference-full.png').convert('RGB'));mask=(a[:,:,0]>170)&(a[:,:,1]>100)&(a[:,:,2]<90)
mask[:,1002:]=False
seen=set();comps=[]
for y,x in zip(*np.where(mask)):
 p=(int(x),int(y))
 if p in seen:continue
 stack=[p];seen.add(p);c=set()
 while stack:
  q=stack.pop();c.add(q)
  for r in [(q[0]+1,q[1]),(q[0]-1,q[1]),(q[0],q[1]+1),(q[0],q[1]-1)]:
   if r not in seen and 0<=r[0]<mask.shape[1] and 0<=r[1]<mask.shape[0] and mask[r[1],r[0]]:seen.add(r);stack.append(r)
 if len(c)>25:comps.append(c)
comps.sort(key=lambda c:min(x for x,y in c));assert len(comps)==18,len(comps)
def rdp(ps,eps=.55):
 if len(ps)<3:return ps
 a=np.array(ps[0]);b=np.array(ps[-1]);ab=b-a;den=np.dot(ab,ab)
 ds=[np.linalg.norm(np.array(p)-a-ab*np.clip(np.dot(np.array(p)-a,ab)/den,0,1)) if den else np.linalg.norm(np.array(p)-a) for p in ps]
 i=int(np.argmax(ds))
 return rdp(ps[:i+1],eps)[:-1]+rdp(ps[i:],eps) if ds[i]>eps else [ps[0],ps[-1]]
glyphs=[]
for char,c in zip('THINKOUTSIDETHEBOX',comps):
 edges={}
 for x,y in c:
  for neighbor,start,end in [((x,y-1),(x,y),(x+1,y)),((x+1,y),(x+1,y),(x+1,y+1)),((x,y+1),(x+1,y+1),(x,y+1)),((x-1,y),(x,y+1),(x,y))]:
   if neighbor not in c:edges[start]=end
 loops=[]
 while edges:
  start=next(iter(edges));p=start;loop=[]
  while p in edges:loop.append(p);p=edges.pop(p)
  assert p==start
  half=len(loop)//2;simple=rdp(loop[:half+1])[:-1]+rdp(loop[half:]+[loop[0]])[:-1];loops.append(simple)
 glyphs.append({'char':char,'bounds':[min(x for x,y in c),min(y for x,y in c),max(x for x,y in c)+1,max(y for x,y in c)+1],'loops':loops})
(out/'letter-contours.json').write_text(json.dumps(glyphs));Image.open('/tmp/totb-reference-full.png').save(out/'reference.png')
print([(g['char'],g['bounds']) for g in glyphs])
