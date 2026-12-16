# H13. Windows PowerShell 5.1.
# Not counted: whole-line comments, configuration files (*.json, *.yml, eslint/tsconfig
# and other *.config.* files) and `exit(` in framework entry points (artisan,
# public/index.php, webroot/index.php, Cake *.ini.php guards).
# Skips the hygiene scripts, Markdown, the .specify/ tree, and
# debug_leftovers_exclude from hygiene.yml. Moodle stacks (entrypoint_kind:
# moodle) also skip Moodle core (moodle-core/ and size_excludes) and accept the
# mandatory `defined('MOODLE_INTERNAL') || die();` guard in their own code.
param(
    [string]$Diff = '',
    [string]$Deleted = '',
    [string]$Config = ''
)
$ErrorActionPreference = 'Stop'
function Read-List([string]$Key, [string[]]$Lines) {
    $on = $false
    $items = @()
    foreach ($line in $Lines) {
        if ($line -match "^${Key}:\s*$") { $on = $true; continue }
        if ($on -and $line -match '^[^ \t-]') { $on = $false }
        if ($on -and $line -match '^\s*-\s*(.+)$') { $items += $Matches[1].Trim().Trim('"') }
    }
    return $items
}
function Test-Excluded([string]$Path, [string[]]$Rules) {
    $base = Split-Path -Leaf $Path
    foreach ($rule in $Rules) {
        if ([string]::IsNullOrEmpty($rule)) { continue }
        if ($rule.EndsWith('/')) {
            if ($Path.StartsWith($rule) -or $Path.Contains('/' + $rule)) { return $true }
        } elseif ($base -eq $rule -or $Path -eq $rule -or $Path.StartsWith($rule + '/') -or $Path.Contains('/' + $rule + '/')) {
            return $true
        }
    }
    return $false
}
function Test-DebugSkip([string]$Path, [string[]]$Extra) {
    if ([string]::IsNullOrEmpty($Path)) { return $false }
    $name = Split-Path -Leaf $Path
    if ($name -like '*.md') { return $true }
    if ($Path.StartsWith('moodle-core/') -or $Path.Contains('/moodle-core/')) { return $true }
    if ($Path -eq '.specify' -or $Path.StartsWith('.specify/') -or $Path.EndsWith('/.specify') -or $Path.Contains('/.specify/')) { return $true }
    if ($name -eq 'check-debug-leftovers.sh' -or $name -eq 'check-debug-leftovers.ps1') { return $true }
    if ($name -match '\.(json|jsonc|json5|yml|yaml|toml|ini|cfg|lock)$') { return $true }
    if ($name -match '^(eslint\.config\..+|\.eslintrc.*|.+\.config\.(js|mjs|cjs|ts|mts))$') { return $true }
    if ($Path -match '(^|/)scripts/bash/check-[^/]+\.sh$' -or $Path -match '(^|/)scripts/powershell/check-[^/]+\.ps1$') { return $true }
    if ($Extra.Count -gt 0 -and (Test-Excluded $Path $Extra)) { return $true }
    return $false
}
$extra = @()
$moodle = $false
if ($Config -and (Test-Path -LiteralPath $Config)) {
    $configLines = @(Get-Content -LiteralPath $Config)
    $extra = @(Read-List 'debug_leftovers_exclude' $configLines)
    foreach ($row in $configLines) {
        if ($row -match '^entrypoint_kind:\s*"?moodle"?\s*$') { $moodle = $true }
    }
    if ($moodle) { $extra += @(Read-List 'size_excludes' $configLines) }
}
# Entry points where `exit(` is the framework's own code, not a leftover.
function Test-ExitAllowed([string]$Path) {
    return ($Path -match '(^|/)artisan$' -or $Path -match '(^|/)public/index\.php$' -or $Path -match '(^|/)webroot/index\.php$' -or $Path -match '\.ini\.php$')
}
$moodleGuard = '^\s*defined\s*\(\s*[''"]MOODLE_INTERNAL[''"]\s*\)\s*(\|\||or)\s*die\s*(\(\s*\))?\s*;\s*$'
# A call only counts when the name is not part of a longer word or a
# method/static call: `array(` and `$log->debug(` are not leftovers.
$debugPattern = '(?-i)(^|[^A-Za-z0-9_$>:.\\])(var_dump|print_r|var_export|error_log|dd|dump|debug|pr|ray|die|exit)\s*\(|(^|[^A-Za-z0-9_.])console\.(log|debug|trace)\s*\(|(^|[^A-Za-z0-9_$\-])debugger([^A-Za-z0-9_$]|$)'
$fail = $false
if ($Diff) {
    $file = ''
    foreach ($line in Get-Content -LiteralPath $Diff) {
        if ($line.StartsWith('+++ ')) {
            $file = $line.Substring(4)
            $tab = $file.IndexOf("`t")
            if ($tab -ge 0) { $file = $file.Substring(0, $tab) }
            if ($file.StartsWith('b/')) { $file = $file.Substring(2) }
            if ($file -eq '/dev/null') { $file = '' }
            continue
        }
        if ($line.StartsWith('+++')) { continue }
        if ($line.StartsWith('+') -and $line.Substring(1) -match '^\s*(//|/\*|\*|#)') { continue }
        if ($line.StartsWith('+') -and $moodle -and $line.Substring(1) -match $moodleGuard) { continue }
        if ($line.StartsWith('+') -and -not (Test-DebugSkip $file $extra) -and $line.Substring(1) -match $debugPattern) {
            $hit = (($Matches[0] -replace '^[^A-Za-z_]+', '') -replace '\s+', '') -replace '[^A-Za-z_(.]+$', ''
            if ($hit -eq 'exit(' -and (Test-ExitAllowed $file)) { continue }
            [Console]::Error.WriteLine("MAS-DEBUG $hit $line")
            $fail = $true
        }
    }
}
if ($Deleted) {
    foreach ($path in Get-Content -LiteralPath $Deleted) {
        if ($path -match '(^\.env\.example$|^\.dockerignore$|^\.gitignore$|(^|/)\.github(/|$))') {
            [Console]::Error.WriteLine("INFORMA: se borro un archivo protegido: $path")
        }
    }
}
if ($fail) { exit 1 }
exit 0
