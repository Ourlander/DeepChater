param([switch]$Blender)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$assets = Join-Path $root "assets"
New-Item -ItemType Directory -Force -Path $assets | Out-Null
$manifest = @()
function Fetch-File($entry, $path) {
    New-Item -ItemType Directory -Force -Path (Split-Path $path -Parent) | Out-Null
    if (-not (Test-Path -LiteralPath $path)) {
        Invoke-WebRequest -Uri $entry.url -OutFile $path -UseBasicParsing
    }
    $hash = (Get-FileHash -LiteralPath $path -Algorithm MD5).Hash.ToLowerInvariant()
    if ($hash -ne $entry.md5) { throw "Checksum mismatch: $path" }
}
foreach ($id in @("plastered_stone_wall", "clay_roof_tiles", "medieval_wood", "aerial_grass_rock", "cobblestone_floor_02")) {
    $files = Invoke-RestMethod "https://api.polyhaven.com/files/$id"
    foreach ($pair in @(@("Diffuse", "albedo"), @("nor_gl", "normal"), @("Rough", "roughness"))) {
        $entry = $files.($pair[0]).'1k'.jpg
        $relative = "textures/$id/$($pair[1]).jpg"
        Fetch-File $entry (Join-Path $assets $relative)
        $manifest += [ordered]@{asset=$id; file=$relative; url=$entry.url; md5=$entry.md5; license="CC0-1.0"; provider="Poly Haven"}
    }
}
$id = "tree_small_02"
$files = Invoke-RestMethod "https://api.polyhaven.com/files/$id"
$entry = $files.gltf.'1k'.gltf
$dir = Join-Path $assets "vegetation/$id"
Fetch-File $entry (Join-Path $dir "$id.gltf")
$manifest += [ordered]@{asset=$id; file="vegetation/$id/$id.gltf"; url=$entry.url; md5=$entry.md5; license="CC0-1.0"; provider="Poly Haven"}
foreach ($item in $entry.include.PSObject.Properties) {
    Fetch-File $item.Value (Join-Path $dir $item.Name)
    $manifest += [ordered]@{asset=$id; file="vegetation/$id/$($item.Name)"; url=$item.Value.url; md5=$item.Value.md5; license="CC0-1.0"; provider="Poly Haven"}
}
$manifest | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $assets "sources.json") -Encoding UTF8
if ($Blender) {
    $local = Join-Path $PSScriptRoot "local"
    New-Item -ItemType Directory -Force -Path $local | Out-Null
    $zip = Join-Path $local "blender-4.5.3-windows-x64.zip"
    if (-not (Test-Path -LiteralPath $zip) -or (Get-Item -LiteralPath $zip).Length -ne 400100678) {
        & curl.exe -L --fail --retry 2 -o $zip "https://download.blender.org/release/Blender4.5/blender-4.5.3-windows-x64.zip"
        if ($LASTEXITCODE -ne 0) { throw "Blender download failed" }
    }
    if (-not (Test-Path -LiteralPath (Join-Path $local "blender-4.5.3-windows-x64/blender.exe"))) {
        Expand-Archive -LiteralPath $zip -DestinationPath $local
    }
}
Write-Output "Art assets verified: $($manifest.Count) files"
