# Rebuild every family (or the ones named) headless in Blender.
#   .\tools\build_all.ps1                    # all generators
#   .\tools\build_all.ps1 gen_bins kit_roof  # only these
# Set $env:BLENDER to override the Blender path.
param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Only)

$root = Split-Path $PSScriptRoot -Parent
$blender = $env:BLENDER
if (-not $blender) {
    $blender = Get-ChildItem "C:\Program Files\Blender Foundation\*\blender.exe" -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending | Select-Object -First 1 -ExpandProperty FullName
}
if (-not $blender) { throw "Blender not found: set `$env:BLENDER to blender.exe" }

# Library families, then misc/ (vehicles, weapons: built to misc/out, kept out of CATALOG.md)
$gens = @(Get-ChildItem "$root\generators\*.py" | Sort-Object Name) +
        @(Get-ChildItem "$root\misc\generators\*.py" -ErrorAction SilentlyContinue | Sort-Object Name)
if ($Only) { $gens = $gens | Where-Object { $Only -contains $_.BaseName } }

$failed = @()
foreach ($g in $gens) {
    Write-Host "== $($g.BaseName)"
    & $blender --background --factory-startup --python $g.FullName | Out-Null
    if ($LASTEXITCODE -ne 0) { $failed += $g.BaseName }
}
# The Windows Store "python" stub exists but fails, so test that python really runs.
$hasPy = $false; try { & python --version *> $null; $hasPy = ($LASTEXITCODE -eq 0) } catch {}
if ($hasPy) { & python "$root\tools\make_catalog.py" }
else { & uv run --no-project python "$root\tools\make_catalog.py" }
# Shrink the new renders to palette PNGs (about 3x smaller) so the repo stays small.
& uv run --no-project --with pillow python "$root\tools\compress_images.py" "$root\out" "$root\misc\out"
if ($failed) { Write-Host "FAILED: $($failed -join ', ')"; exit 1 }
Write-Host "All $($gens.Count) built."
