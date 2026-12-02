import subprocess,json,os,hashlib
from pathlib import Path
P=Path(__file__).resolve().parents[1];R=Path('/Volumes/Frank 1TB/OpenClaw Storage/builds-v1/worktrees/la-vista-canvases-v032-73f9eec45b')
def git(*a,env=None):return subprocess.check_output(['/usr/bin/git','-C',str(R),*a],env=env,text=True).strip()
item=json.loads((P/'staged-item.json').read_text());baseline=json.loads((P/'site-baseline-item.json').read_text());old=git('rev-parse','origin/gh-pages');d=json.loads(git('show',old+':projects.json'));assert next(x for x in d['projects'] if x['slug']==item['slug'])==baseline
assert hashlib.sha256((P/'model.glb').read_bytes()).hexdigest()==item['sha256'];assert json.loads((P/'khronos.json').read_text())['errors']==0
for i,x in enumerate(d['projects']):
 if x['slug']==item['slug']:d['projects'][i]=item
manifest=P/'pages-projects.json';manifest.write_text(json.dumps(d,indent=2)+'\n');env=os.environ.copy();env['GIT_INDEX_FILE']=str(P/'pages.index');git('read-tree',old,env=env)
for path,source in [('projects.json',manifest),(item['asset'],P/'model.glb')]:
 blob=git('hash-object','-w',str(source));git('update-index','--add','--cacheinfo','100644',blob,path,env=env)
tree=git('write-tree',env=env);commit=git('commit-tree',tree,'-p',old,'-m','Correct La Vista canvas placement and midpoint heights');git('update-ref','refs/heads/la-vista-v033-canvas-pages',commit)
changed=git('diff','--name-only',old,commit).splitlines();assert set(changed)=={'projects.json',item['asset']}
proof={'mainCommit':git('rev-parse','origin/main'),'pagesBase':old,'pagesCommit':commit,'changedPaths':changed,'item':item};(P/'publication.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof,indent=2))
