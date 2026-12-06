# Strategic Map Preview

Open `Scenes/StrategicMap.unity` in Unity 6000.3.29f1 and press Play.
Windows preview: `Build/MapPreview/NewEra.exe` at the project root.

Click a settlement to select a destination. Wheel zooms; right drag pans.
Travel can be paused. Mid-edge rerouting is deferred until the next settlement.
Save/load uses Unity's persistent data directory, not the source repository.

The clock uses the shared `Scripts/Time` implementation with Julian dates and
midnight boundaries. Modern-style dates are shown by default; the panel toggle
enables Florentine year numbering. The epoch comes from the time library.
Travel still advances 0.12 game days per real second at 1x (5x/20x supported);
it does not use the library's default real-time rate. Pausing travel stops time.

Saves now write version 2 with one authoritative clock snapshot. The existing
`strategic-map-v1.json` filename is retained so version 1 saves remain discoverable.
Version 1 `elapsedDays * 1440` migrates to whole minutes plus a fractional minute,
preserving route and progress. Loading pauses travel. Version 2 restores the
saved 1x/5x/20x rate; version 1 defaults to 1x. Unsupported or invalid saves
are rejected without changing memory or overwriting the file.
The prototype retains its existing 100000-day limit.

Build: Unity batchmode `-executeMethod MapBuild.Build -mapBuildPlayer`.
Runtime regression: `NewEra.exe -mapSmoke <absolute-screenshot-path> -logFile <path>`.
Look for `MAP_RUNTIME_PASS`; assertions cover v2, repeatable v1 migration,
invalid-save memory/disk preservation, travel rate, calendar boundaries and arrival.
Time-library tests run separately via `tools/time-lib/NewEra.Time.Tests`.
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
