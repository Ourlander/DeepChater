# Strategic Map Preview

Open `Scenes/StrategicMap.unity` in Unity 6000.3.29f1 and press Play.
Windows preview: `Build/MapPreview/NewEra.exe` at the project root.

Click a settlement to select a destination. Wheel zooms; right drag pans.
Travel can be paused. Mid-edge rerouting is deferred until the next settlement.
Save/load uses Unity's persistent data directory, not the source repository.

The approved epoch is 1450-03-25, using Julian calendar dates and midnight
day boundaries. This prototype does not implement the full dual-calendar design.
The supplied 1500 ZIP remains historical reference only.

Geography: Natural Earth 1:50m, public domain, via the shared source dataset.
Projection and normalized coordinates are inherited unchanged from DSH.
Rebuild resources with `python tools/map/build_game_map.py`.
The relief symbols are schematic, not measured elevation.
Polity colors identify settlements only; they do not claim territorial borders.
Roads are straight strategic corridors; distances, days and danger are gameplay
parameters. Sea paths may cross land until the data owner supplies waypoints.

This is a strategic map prototype, not local 3D towns or the complete game.
No political accuracy audit of the shared dataset has been performed here.
