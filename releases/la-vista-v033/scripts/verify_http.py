import json,urllib.request,hashlib,time
from pathlib import Path
P=Path(__file__).resolve().parents[1];item=json.loads((P/'staged-item.json').read_text());base='https://models.ronismacbar.com/'
req=urllib.request.Request(base+'projects.json?verify='+str(time.time()),headers={'Cache-Control':'no-cache'})
with urllib.request.urlopen(req,timeout=60) as r:d=json.load(r)
assert next(x for x in d['projects'] if x['slug']==item['slug'])==item
h=hashlib.sha256();size=0
with urllib.request.urlopen(base+item['asset'],timeout=120) as r:
 contenttype=r.headers.get('Content-Type')
 while True:
  b=r.read(1024*1024)
  if not b:break
  h.update(b);size+=len(b)
assert h.hexdigest()==item['sha256'];assert size==item['sizeBytes']
with urllib.request.urlopen(base+item['slug']+'/',timeout=60) as r:assert r.status==200
proof={'catalogMatches':True,'modelSha256':h.hexdigest(),'modelBytes':size,'contentType':contenttype,'url':base+item['slug']+'/','checkedAt':time.time()};(P/'live-http-proof.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof))
