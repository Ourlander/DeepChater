# Art Sources

## Original Model

`models/tuscan_cottage.glb` is created for this project using
`tools/build_village_assets.py`. Editable source:
`../../art-source/tuscan_cottage.blend`, with packed texture images.

The house is an original prototype, not a reconstruction of a documented
15th-century building. Curved coppi, wall thickness, timber joinery details,
stone surrounds, chimney and basic furniture are modeled geometry.
No Assassin's Creed or Red Dead Redemption assets are used.

## Poly Haven Assets

Provider: Poly Haven. License: CC0 1.0.
Provider license page: https://polyhaven.com/license
License text: https://creativecommons.org/publicdomain/zero/1.0/legalcode

| ID | Use |
| --- | --- |
| `plastered_stone_wall` | Masonry, stone surrounds |
| `medieval_wood` | Timber, shutters, furniture and stall |
| `aerial_grass_rock` | Terrain |
| `cobblestone_floor_02` | Village paths and square |
| `clay_roof_tiles` | Available reference texture, not currently assigned |
| `tree_small_02` | Reduced botanical mesh used as field vegetation |

Exact download URLs and MD5 hashes are in `sources.json`.
`tools/fetch_art.ps1` downloads and verifies the sources.
The original tree download is in `vegetation/`, excluded from Godot import;
`models/field_tree.glb` is the reduced runtime export. The tree is visual
reference vegetation, not a verified Tuscan historical species assignment.

Exported GLB textures are also extracted by Godot into `models/` on import.
These are derived from the same CC0 source textures.

## Tools

Portable Blender 4.5.3 is downloaded from the official Blender release server
into ignored `tools/local/`. It is not a game dependency and is not committed.
The game runs from the exported GLBs without Blender.

No paid service or generated-image API was used.
