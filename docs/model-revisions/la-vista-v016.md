# La Vista production v016

Live route: https://models.ronismacbar.com/roll-em-up-la-vista-floorplan-v001/

## Authorized revision

All work performed in headless Blender 5.2.1 using a preserved copy of production v015. Existing verified drawing scale and dimensions retained. Coordinates below are inches, X east, Y north, Z above finished floor.

- Cookline: Front_AG307_01, all five Front_DIC20DC burners, Wall_DewellHook_01/02 and Wall_Yooyist_01 moved north by 215.120634695 inches as one rigid translation. Table bounds now X0..30, Y464.280609..548.280618, Z0..35.5. Native sizes, relative placements, rotations and X/Z unchanged.
- Cooler Back_AUR_01 moves south by 174.229971067 inches. Bounds X0..29.5, Y255.410014..326.910019. Centered in the former table footprint under the unchanged hood. Hot hold Front_Mainstreet_01 and every descendant remain exactly unchanged.
- Rear shelf NorthAUR_Steelton_04 translates east by 136.841251625 inches only. New bounds X136.841245..154.560007, Y518.405644..565.655626. Right face touches the bathroom west-wall face; original rotation, Y/Z, dimensions and materials unchanged. The shelf's northward overrun past the wall end is retained because the user explicitly requested a straight sideways translation with no reorientation. It clears the retained three-compartment sink by about 4.25 inches in Y.
- EntryScreenPartition and BoothNorthPartition reduced from 120 to exactly 36 inches. XY footprints and base elevations retained. Original wall finishes retained, with solid white source-material top caps. Only corresponding yellow trim sections moved from 36..37 to 35..36 inches to avoid floating above the new wall height; unrelated trim unchanged.
- Single glass replaced by five 43.438-inch clear panes, six 1-inch-wide black metal mullions, small mounting feet and paired clamps. All glass retains original 3/8-inch thickness and 36.75..60-inch AFF range. Mullions stop at 60 inches, exactly the glass top. Combined run remains 224.440004 inches, identical to the old outer span. Hardware sizes are explicit visualization design details for this requested revision, not inferred manufacturer measurements.

## Placement decision

The user did not specify a final cookline northing. The 84-inch table was centered in the source-measured freed west-wall interval between the back-room south partition (Y429.64) and retained rear shelves (Y582.9213). This places the cooking assembly fully in the sink room, overlaps the former cooler/shelf footprint as described, and leaves about 34.64 inches at either interval end. No other fixtures were moved to make it fit.

## Verification

- 2,801 object-preservation and rigid-movement checks passed; 2,187 unrelated objects exactly unchanged. Exact hot-hold preservation independently asserted.
- Reopened native file; both wall heights and full solid top-cap areas verified. No moved-assembly external mesh intersections under evaluated AABB/SAT plus triangle-BVH checks at 0.00002m contact tolerance.
- 2,802 exported mesh placements; roundtrip maximum world-bounds error 0.000000953674m. Khronos validation: zero errors, zero warnings.
- All six final PNG views inspected: entry wall, drink wall, rear room, glass/cooler, top plan, isometric. First-pass open caps were caught visually and repaired before release. Diagnostic images are retained separately, not published.
- Prior v015 scene hash remains unchanged. All earlier scenes and immutable web assets remain available.

## Reusable cap repair note

Existing wall finish geometry splits faces at 36 inches and may have disconnected vertices. Simple bisect plus boundary holes-fill did not create a closed cap. The verified correction welds coincident vertices, clips only above the target elevation, removes any coplanar fragments, then adds one source-footprint rectangular face using the original FullWall material. Reopening checks cap area (285 and 270 square inches respectively) and target elevation, plus final rendered inspection. No footprint or lower tile UV rescaling is used.

## Files and rollback

Native scene: scene.blend. Build and verification: scripts/, verification/. Final views: renders/*.png. Separate web export: ../roll-em-up-la-vista-web-export-v016/{scene.blend,model.glb,evidence/}.

Publication changes only this project's catalog entry, new immutable GLB/thumbnail, and this revision note. No viewer bundle, equipment catalog, DNS, or other project changed. Rollback restores only the prior project entry from evidence/deploy-record.json to asset models/roll-em-up-la-vista-floorplan-v001/462218a7d227.glb and its previous thumbnail, preserving any later unrelated changes. Fresh trivia preflight required before rollback publication.
