import json,os,shutil,subprocess
from pathlib import Path
P=Path(__file__).resolve().parents[1];R=Path('/Volumes/Frank 1TB/OpenClaw Storage/builds-v1/worktrees/la-vista-canvases-v032-73f9eec45b');slug='roll-em-up-la-vista-floorplan-v001'
proof=json.loads((P/'merge-proof.json').read_text());v=json.loads((P/'khronos.json').read_text());assert v['errors']==v['warnings']==0;assert json.loads((P/'reopen-proof.json').read_text())['passed']
asset=f'models/{slug}/{proof["sha256"][:12]}.glb'
for prefix in ['public','site']:
 dest=R/prefix/asset
 if not dest.exists():os.link(P/'model.glb',dest)
 manifest=R/prefix/'projects.json';d=json.loads(manifest.read_text());original=json.loads(json.dumps(d));item=next(x for x in d['projects'] if x['slug']==slug)
 assert item['sha256']=='952d33397903be0e217952089b2356a33029867dcb4bb2324ed69371ffa05ddf';(P/(prefix+'-baseline-item.json')).write_text(json.dumps(item,indent=2))
 item.update(asset=asset,sizeBytes=proof['sizeBytes'],sha256=proof['sha256'],revision='Production v033 · gallery-wrapped canvases')
 assert [x for x in d['projects'] if x['slug']!=slug]==[x for x in original['projects'] if x['slug']!=slug]
 manifest.write_text(json.dumps(d,indent=2)+'\n')
release=R/'releases/la-vista-v033';release.mkdir(parents=True,exist_ok=True)
for f in ['build-report.json','merge-proof.json','wall-mapping.json','art-provenance.json','canvas-preservation.json','reopen-proof.json','khronos.json']:shutil.copy2(P/f,release/f)
shutil.copytree(P/'scripts',release/'scripts',dirs_exist_ok=True)
(release/'README.md').write_text("""# La Vista v033 canvas placement correction

Mary confirmed the cheesecake wall and corrected the cheese-pull location. Cheesecake stays on the recessed east wall. Cheese pull now faces the actual bathroom opening from the north face of BeverageNorthPartition. A headless scene ray cast from the existing bathroom doorway proves the opposing wall. The former drink-station soffit is clear again.

Both canvas centers are lowered to the exact midpoint between the existing 192-inch wall tops and 37-inch yellow-strip tops: 114.5 inches AFF (2.9083 meters). Each 36-inch-high canvas has 59.5 inches clear above and below within that span. No architecture or new architectural dimensions were inferred.

Both prints retain exact 24 x 36 x 1.5 inch physical gallery-wrap dimensions, quarter-inch wall offset, matte woven materials, beveled corners, full front photographs and printed edge returns. The v032 canvas geometry, UVs, materials, image bytes and binary are byte-for-byte identical; only node transforms and placement metadata change. All 2,946 pre-canvas scene objects, including all 19 sign letter and period meshes, are unchanged.

Main source and gh-pages publication are separately scoped. Viewer code, other catalog entries and all historical assets remain unchanged.

Rollback after a fresh trivia preflight: restore only the saved v032 catalog entry, asset 952d33397903.glb, in main public/site catalogs and gh-pages projects.json. The corrected v033 catalog may instead be restored from staged-item.json in the checkpoint.
""")
(P/'staged-item.json').write_text(json.dumps(item,indent=2));print(asset)
