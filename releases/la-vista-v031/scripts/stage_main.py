import json,os,shutil,subprocess
from pathlib import Path
P=Path(__file__).resolve().parents[1];R=Path('/Volumes/Frank 1TB/OpenClaw Storage/builds-v1/worktrees/la-vista-wall-letters-33244da164');slug='roll-em-up-la-vista-floorplan-v001'
proof=json.loads((P/'merge-proof.json').read_text());assert json.loads((P/'khronos.json').read_text())['errors']==0;assert 'REOPEN_OK 19 2946' in (P/'reopen.log').read_text()
asset=f'models/{slug}/{proof["sha256"][:12]}.glb'
for prefix in ['public','site']:
 dest=R/prefix/asset
 if not dest.exists():os.link(P/'model.glb',dest)
 manifest=R/prefix/'projects.json';d=json.loads(manifest.read_text());item=next(x for x in d['projects'] if x['slug']==slug)
 assert item['sha256']==proof['baseSha256'];(P/(prefix+'-baseline-item.json')).write_text(json.dumps(item,indent=2))
 item.update(asset=asset,sizeBytes=proof['sizeBytes'],sha256=proof['sha256'],revision='Production v031 · stacked wall lettering')
 manifest.write_text(json.dumps(d,indent=2)+'\n')
release=R/'releases/la-vista-v031';release.mkdir(parents=True,exist_ok=True)
for f in ['build-report.json','merge-proof.json','letter-contours.json','khronos.json']:shutil.copy2(P/f,release/f)
shutil.copytree(P/'scripts',release/'scripts',dirs_exist_ok=True)
(release/'README.md').write_text('''# La Vista v031 punctuation correction\n\nAdds the final period to THINK / OUTSIDE / THE BOX. The manufacturer artwork and product text include this punctuation. The small mark is traced from the same reference and uses the existing yellow satin-painted MDF material, 3/4-inch thickness and flush wall mounting. All 18 existing letters retain their exact transforms and geometry. All 2,945 original v030 native objects and the complete v030 GLB binary and original JSON object arrays are preserved.\n\nThe main source branch contains the corrected model and catalog. Publication still requires the separate gh-pages branch under the existing GitHub Pages contract; pushing main alone does not publish this asset.\n\nRollback: restore only the previous v030 La Vista catalog entry, asset d037b8ea326c.glb, with fresh trivia preflight for any live write.\n''')
(P/'staged-item.json').write_text(json.dumps(item,indent=2));print(asset)
