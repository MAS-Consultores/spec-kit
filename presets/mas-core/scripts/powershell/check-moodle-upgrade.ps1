# H15. Windows PowerShell 5.1. A Moodle plugin that already exists needs a
# db/upgrade.php step when the PR changes its db/install.xml and bumps
# version.php. Same behaviour as check-moodle-upgrade.sh.
param(
    [Parameter(Mandatory = $true)][string]$Names,
    [string]$Added = '',
    [string]$Root = '.'
)
$ErrorActionPreference = 'Stop'
function Read-Names([string]$Path) {
    if (-not $Path -or -not (Test-Path -LiteralPath $Path)) { return @() }
    return @(Get-Content -LiteralPath $Path | ForEach-Object { $_.TrimEnd("`r") } | Where-Object { $_ })
}
$changed = Read-Names $Names
$new = Read-Names $Added
$fail = $false
foreach ($path in $changed) {
    $slashed = '/' + $path
    if (-not $slashed.EndsWith('/db/install.xml')) { continue }
    if ($slashed -match '/(vendor|node_modules)/' -or $slashed.StartsWith('/moodle-core/') -or $slashed -match '/\.[^/]+/') { continue }
    $dir = $path.Substring(0, $path.Length - 'db/install.xml'.Length)
    $versionRel = $dir + 'version.php'
    $upgradeRel = $dir + 'db/upgrade.php'
    $label = $dir.TrimEnd('/')
    if (-not $label) { $label = '(raiz)' }
    if ($new -contains $versionRel) {
        [Console]::Error.WriteLine("INFORMA: ${label}: plugin nuevo, install.xml basta")
        continue
    }
    if (-not ($changed -contains $versionRel)) {
        [Console]::Error.WriteLine("AVISO: $path cambio sin subir $versionRel; si el cambio toca tablas o campos, sube la version y agrega el paso en $upgradeRel")
        continue
    }
    $versionFile = Join-Path $Root $versionRel
    $version = ''
    $versionText = ''
    if (Test-Path -LiteralPath $versionFile) {
        $versionText = Get-Content -LiteralPath $versionFile -Raw
        $m = [regex]::Match($versionText, '(?m)^\s*\$plugin->version\s*=\s*([0-9][0-9.]*)')
        if ($m.Success) { $version = $m.Groups[1].Value }
    }
    if ($versionText -match 'mas-hygiene: sin-upgrade') {
        [Console]::Error.WriteLine("INFORMA: ${label}: sin paso de upgrade por marcador mas-hygiene: sin-upgrade en $versionRel")
        continue
    }
    $upgradeFile = Join-Path $Root $upgradeRel
    $shown = if ($version) { $version } else { '<version>' }
    if (-not ($changed -contains $upgradeRel) -or -not (Test-Path -LiteralPath $upgradeFile)) {
        [Console]::Error.WriteLine("BLOQUEA: $path y $versionRel cambiaron sin paso en ${upgradeRel}: en un sitio con el plugin ya instalado la tabla o el campo nuevo no se crea. Agrega xmldb_*_upgrade() con `$dbman y upgrade_plugin_savepoint(true, $shown, ...)")
        $fail = $true
        continue
    }
    if ($version -and -not (Get-Content -LiteralPath $upgradeFile -Raw).Contains($version)) {
        [Console]::Error.WriteLine("BLOQUEA: $upgradeRel no tiene un paso para la version $version de $versionRel (upgrade_plugin_savepoint(true, $version, ...))")
        $fail = $true
        continue
    }
    [Console]::Error.WriteLine("OK: ${label}: install.xml, version.php y db/upgrade.php ($shown) van juntos")
}
if ($fail) { exit 1 }
exit 0
