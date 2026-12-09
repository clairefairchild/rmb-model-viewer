# Subway Metro Centre After v001

Removal-only copy of the deployed PDF-aligned v008 source. Original GLB and native scene hashes are pinned in build.py. Native editing runs headlessly on the exact copied source, then reopens and verifies each retained object's geometry, transforms, parent, material assignments, modifiers and visibility against its baseline.

Removed: freestanding chairs, tables, racks, worktable, bottle cooler, chips/stock, baking appliances, POS, service pans/guards, beverage machines and menu panels. Built-in counters remain. All architecture, electrical, utilities, plumbing and safety equipment remain.

The source groups two undifferentiated walk-in enclosures under WalkIns. Both are retained, with all doors and hardware, to avoid guessing which enclosure the requested cooler refers to.

The web export prunes removed object nodes from the original GLB. It preserves the original binary geometry, materials, root transforms and cutaway visibility. No independent recentering or scaling occurs. The exact object list and preservation proof are generated in removal-manifest.json. Existing source dimensional limitations remain unchanged. No Roni's design is added.

Local build admission was refused below the internal emergency floor. The manual GitHub-hosted workflow builds without publishing. Review the artifact and run a fresh authoritative trivia preflight before any separately authorized publication.

## Comparison viewer and release

The existing project record's `asset` remains Before. Add `comparison.after` with its immutable GLB path/hash/size and approved native source and removal manifest paths/hashes. All variants must be authored in the same coordinate frame. The original bounds stay authoritative for Home, orbit limits and walkthrough limits. The loader preloads After and enables the always-visible Before/After button when ready. E toggles without repeated-key, editable-field or modifier conflicts. Toggling changes only visibility, the active raycast root and button state. It does not call camera fitting, navigation, pointer-lock or walk setup. An After loading error leaves Before usable.

Use the manual Deploy model viewer workflow with `publish=false` for a review bundle. After a fresh authoritative trivia preflight, use `publish=true` and `comparison_slug=subway-metro-centre-existing-v001`. Publication overlays the shared viewer on the latest Pages branch, verifies the Before identity still matches, copies only the three hash-verified new assets, and adds only the selected record's comparison field. Other model records, source files, historical assets and equipment catalog remain untouched.

The legacy brand test prohibited every native source even though Subway's original source files were already published. The scoped update permits only explicit catalog native downloads and the two known historical Subway sources; unrelated/equipment source files remain prohibited.

Rollback: run a fresh trivia preflight, make a normal scoped revert of the comparison Pages publication if it is still the latest relevant release, and verify the old viewer and Before asset. Preserve content-hashed assets and newer unrelated work. To disable only this comparison, remove only the target record's comparison field in a forward change; do not remove or rewrite Before.
