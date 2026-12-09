# H9. Windows PowerShell 5.1. Same rules as check-moodle-entrypoints.sh:
# classes/, db/, lang/, tests/, amd/, templates/, backup/, vendor/,
# node_modules/ and dot directories (at any depth, including the repo root), MOODLE_INTERNAL-guarded includes that do not load
# config.php, lib.php / locallib.php that do not load config.php (moodle-cs rejects a guard in a
# declaration-only file), and CLI_SCRIPT files are not web entrypoints.
param(
    [Parameter(Mandatory = $true)][string]$Names,
    [string]$Root = ''
)
$ErrorActionPreference = 'Stop'
$guardRe = 'defined\s*\(\s*[''"]MOODLE_INTERNAL[''"]\s*\)\s*(\|\||or)\s*die'
$configRe = 'require(_once)?[\s(]*.*config\.php'
$cliRe = 'define\s*\(\s*[''"]CLI_SCRIPT[''"]'
$fail = $false
foreach ($line in Get-Content -LiteralPath $Names) {
    $path = $line.TrimEnd("`r")
    if (-not $path) { continue }
    if ($path -notmatch '\.php$') { continue }
    if (('/' + $path) -match '/(classes|db|lang|tests|amd|templates|backup|vendor|node_modules|\.[^/]+)/') { continue }
    $file = $path
    if ($Root) { $file = Join-Path $Root $path }
    if (-not (Test-Path -LiteralPath $file)) {
        [Console]::Error.WriteLine("no se puede leer $path")
        $fail = $true
        continue
    }
    $text = Get-Content -LiteralPath $file -Raw
    if ($null -eq $text) { $text = '' }
    if ($text -match 'require_login\s*\(|require_capability\s*\(|mas-hygiene: public') { continue }
    if ($text -match $cliRe) { continue }
    if (($text -match $guardRe) -and ($text -notmatch $configRe)) { continue }
    $base = Split-Path -Leaf $path
    if ((@('lib.php', 'locallib.php') -contains $base) -and ($text -notmatch $configRe)) { continue }
    [Console]::Error.WriteLine("entrypoint sin require_login ni declaracion publica: $path")
    $fail = $true
}
if ($fail) { exit 1 }
exit 0
