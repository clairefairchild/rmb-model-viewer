import json,os,shutil,subprocess
from pathlib import Path
P=Path(__file__).resolve().parents[1];R=Path('/Volumes/Frank 1TB/OpenClaw Storage/builds-v1/worktrees/la-vista-canvases-v032-73f9eec45b');slug='roll-em-up-la-vista-floorplan-v001'
proof=json.loads((P/'merge-proof.json').read_text());v=json.loads((P/'khronos.json').read_text());assert v['errors']==v['warnings']==0;assert json.loads((P/'reopen-proof.json').read_text())['passed']
asset=f'models/{slug}/{proof["sha256"][:12]}.glb'
for prefix in ['public','site']:
 dest=R/prefix/asset
 if not dest.exists():os.link(P/'model.glb',dest)
 manifest=R/prefix/'projects.json';d=json.loads(manifest.read_text());original=json.loads(json.dumps(d));item=next(x for x in d['projects'] if x['slug']==slug)
 assert item['sha256']==proof['baseSha256'];(P/(prefix+'-baseline-item.json')).write_text(json.dumps(item,indent=2))
 item.update(asset=asset,sizeBytes=proof['sizeBytes'],sha256=proof['sha256'],revision='Production v032 · gallery-wrapped canvases')
 assert [x for x in d['projects'] if x['slug']!=slug]==[x for x in original['projects'] if x['slug']!=slug]
 manifest.write_text(json.dumps(d,indent=2)+'\n')
release=R/'releases/la-vista-v032';release.mkdir(parents=True,exist_ok=True)
for f in ['build-report.json','merge-proof.json','wall-mapping.json','art-provenance.json','reopen-proof.json','khronos.json']:shutil.copy2(P/f,release/f)
shutil.copytree(P/'scripts',release/'scripts',dirs_exist_ok=True)
(release/'README.md').write_text('''# La Vista v032 gallery-wrapped canvases

Two portrait canvas prints, each 24 inches wide, 36 inches tall and 1.5 inches deep, with mirrored printed edges, 0.8 mm tensioned corner rounding, matte woven material and a quarter-inch wall gap. Cheesecake is on the recessed center wall (EastMainWall west face between the rear return and beverage partition). Cheese pull is on the wall to its right above the beverage station (drink-station soffit west face). Native geometry and camera matching resolved the screenshot wall assignments. Both center elevations are a reversible visualization placement at 3.5 meters, not an inferred building dimension.

The full supplied photographs are retained on the fronts with under 0.5 percent aspect adjustment to fit the requested exact 2:3 portrait size. Mirrored image strips continue onto all four canvas edges. No new architecture or architectural dimensions are introduced.

All 2,946 original native objects, including all 19 THINK / OUTSIDE / THE BOX. letter/period meshes, retain exact transforms, geometry, UVs and material assignments. The final GLB is an append-only merge retaining the complete prior binary and every original node, mesh, material, texture, image and sampler. Viewer source, navigation, other catalog entries and historical assets are unchanged.

Native source and complete verification artifacts are retained in the task checkpoint. Source main and GitHub Pages gh-pages are separate scoped publications under the established hosting contract.

Rollback: after fresh authoritative trivia preflight, restore only the saved v031 La Vista catalog entry (asset 21053c28a385.glb) on main public/site catalogs and gh-pages projects.json. Leave all other entries and historical assets intact.
''')
(P/'staged-item.json').write_text(json.dumps(item,indent=2));print(asset)
