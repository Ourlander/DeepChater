# Editable Art Source

`tuscan_cottage.blend` contains individually editable cottage parts and packed
texture images. Runtime meshes are in `LivingVillage/assets/models/`.

Rebuild from the shared project root:

```powershell
& LivingVillage/tools/local/blender-4.5.3-windows-x64/blender.exe --background --python LivingVillage/tools/build_village_assets.py
```

Append `-- --cottage-only` to skip the tree re-export.
The script rebuilds the source model; manual changes to the blend should be
saved as a new version before regeneration.

Source textures and their license are listed in
`LivingVillage/assets/ART_SOURCES.md` and `sources.json`.
