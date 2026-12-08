# Subway existing-condition reconstruction

Native editable, named-component scene derived from the 2013 A-1/A-2/A-3 coordination drawings and existing-condition reference photographs. This is a visualization, not a current field-verified survey or construction document.

## Dimension basis

Independent A-2 witness endpoints calibrate X to 66 ft 8-3/4 in and Y to 27 ft. The coordinate map is recorded in `dimension-ledger.json`; traced plan locations have about 50 mm graphical tolerance. A separate 7 ft restroom-width check has about 31 mm residual. Explicit 7 ft room widths, 5 in partitions, 3 ft by 6 ft 8 in doors, 10 ft ceiling, 13 ft 8 in storefront top, 2 ft ceiling modules, 206 in service equipment run, 96 by 24 in beverage station, table sizes, 6 by 6 ft walk-ins and shelf/worktable footprints override traced spans where available.

## Confidence and appearance

Photographs control green/orange walls, gray wainscot, wood trim, maroon bulkhead, amber pendants, diagonal wood-look dining floor, dark tiled circulation strip, black metal seating, oak/steel service counter and installed Pepsi fountain. Procedural art is only an approximate motif. No people or photographic textures are used.

Equipment heights/depths not explicitly dimensioned, trim profiles, storefront subdivisions, machine/fixture detail and loose inventory are illustrative visual approximations. Lighting and outlets follow the 2013 scheduled categories/positions, not a verified current inventory. No hidden services or unsupported installed exhaust hood are modeled. The separate storage room seen in photographs cannot be fully reconciled to the old permit partition layout, so the supported back-room equipment is shown without asserting an unverified new partition.

`scene.blend` retains the editable complete scene. `model.glb` is the web cutaway, omitting ceiling and selected upper exterior walls for interior inspection. Rendered views are independently reviewable. Rendering lights are preview illumination, not an engineered lighting design.

## Reproduce

Use official Blender 4.5.3 headlessly on a hosted Linux runner. Its distribution SHA-256 is pinned in the workflow. Run `build.py`, reopen `scene.blend` with `audit.py`, and validate `model.glb` using the Khronos glTF validator. No local build dependencies are required.

The public build contains only authored procedural reconstruction. Private source correspondence, plans, photos and source inventories stay private and are not packaged.
