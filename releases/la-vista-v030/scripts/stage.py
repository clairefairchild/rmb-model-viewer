import json,os,shutil,hashlib
from pathlib import Path
P=Path(__file__).resolve().parents[1];R=Path('/Volumes/Frank 1TB/OpenClaw Storage/builds-v1/worktrees/la-vista-wall-letters-33244da164');slug='roll-em-up-la-vista-floorplan-v001'
proof=json.loads((P/'merge-proof.json').read_text());asset=f'models/{slug}/{proof["sha256"][:12]}.glb'
for prefix in ['public','site']:
 dest=R/prefix/asset
 if not dest.exists():os.link(P/'model.glb',dest)
 manifest=R/prefix/'projects.json';d=json.loads(manifest.read_text());item=next(x for x in d['projects'] if x['slug']==slug)
 assert item['sha256']==proof['baseSha256'];(P/(prefix+'-baseline-item.json')).write_text(json.dumps(item,indent=2))
 item.update(asset=asset,sizeBytes=proof['sizeBytes'],sha256=proof['sha256'],revision='Production v030 · stacked wall lettering')
 manifest.write_text(json.dumps(d,indent=2)+'\n')
release=R/'releases/la-vista-v030';release.mkdir(parents=True,exist_ok=True)
for f in ['build-report.json','merge-proof.json','letter-contours.json']:shutil.copy2(P/f,release/f)
shutil.copytree(P/'scripts',release/'scripts',dirs_exist_ok=True)
(release/'README.md').write_text('''# La Vista v030 wall lettering\n\nAdds THINK / OUTSIDE / THE BOX to the central wall identified in the request. The manufacturer specifies painted MDF, Roni yellow satin, straight edges, 8.38-inch height and 3/4-inch thickness. Exact rounded letter silhouettes were traced from its artwork, stacked and centered, with the period omitted as requested. The product\'s 128.9-inch width describes its original single-line arrangement, not this stacked layout.\n\nThe existing KitchenRestroomSouth wall face is at Y=10.785855293m. The sign centers at X=4.039615989m, between the existing kitchen soffit and beverage partition. Top is 3.5m, three-inch interline gaps. These are reversible design placement choices in the existing measured model, not new building measurements. Flush rear faces are 0.5mm off the wall.\n\nAll 2,927 original native objects are retained without transform/data edits. The original GLB binary, original geometry, hierarchy, materials, textures and image records are preserved byte-for-byte by appending only the 18 letter meshes. Viewer code and navigation are unchanged. Native source and renders remain in the external v030 checkpoint.\n\nReference: https://www.woodlandmanufacturing.com/ronis-totb.html\n\nRollback: restore only the v029 La Vista catalog item (asset 241db7721a2f.glb, SHA256 241db7721a2f05bb4044a64a05369d28f5cdf307de5bc70e4f148176cf313c91) on current main and gh-pages after fresh trivia preflight. Historical assets are retained.\n''')
(P/'staged-item.json').write_text(json.dumps(item,indent=2));print(asset)
