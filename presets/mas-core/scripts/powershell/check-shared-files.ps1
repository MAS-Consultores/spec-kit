# Modularization hygiene (warning only, never fails). Lists the shared starter
# files a PR modifies (shared_globs in .specify/hygiene.yml). Windows PowerShell
# 5.1 twin of bash/check-shared-files.sh.
#   check-shared-files.ps1 -Config .specify/hygiene.yml -Modified modified.txt
param(
    [string]$Config = '.specify/hygiene.yml',
    [string]$Modified = ''
)
$ErrorActionPreference = 'Stop'
if (-not $Modified -or -not (Test-Path -LiteralPath $Modified)) {
    [Console]::Error.WriteLine('uso: check-shared-files.ps1 -Config .specify/hygiene.yml -Modified modified.txt')
    exit 2
}
$globs = @()
if (Test-Path -LiteralPath $Config) {
    $on = $false
    foreach ($row in Get-Content -LiteralPath $Config) {
        if ($row -match '^shared_globs:\s*$') { $on = $true; continue }
        if ($on -and $row -match '^[^ \t-]') { $on = $false }
        if ($on -and $row -match '^\s*-\s*(.+)$') { $globs += $Matches[1].Trim().Trim('"') }
    }
}
if ($globs.Count -eq 0) {
    Write-Output 'INFORMA: shared_globs vacio; no se revisan archivos compartidos'
    exit 0
}
$hits = @()
foreach ($path in Get-Content -LiteralPath $Modified) {
    $path = $path.Trim()
    if (-not $path) { continue }
    foreach ($glob in $globs) {
        # -like: * matches any characters, "/" included, as in the bash case pattern.
        if ($path -clike $glob) { $hits += $path; break }
    }
}
if ($hits.Count -eq 0) {
    Write-Output 'OK: el PR no modifica archivos compartidos del starter'
    exit 0
}
Write-Output "AVISO: el PR modifica $($hits.Count) archivo(s) compartido(s) del starter (no bloquea):"
foreach ($hit in $hits) { Write-Output "  - $hit" }
Write-Output '  Deja la logica nueva en el modulo de la feature; en estos archivos solo el cableado que pide el spec, y explica el porque en el cuerpo del PR.'
exit 0
