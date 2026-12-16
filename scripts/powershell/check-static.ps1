# Static analysis gates listed in static_gates of .specify/hygiene.yml.
# Windows PowerShell 5.1. Same behaviour as check-static.sh: they block in every
# stack; phpcs only counts the lines a change adds; Larastan has a baseline for
# inherited code that a change may only shrink; tsc --noEmit per tsc_projects,
# where with -Names an error in a file outside the change is HEREDADO (K3).
# A gate that cannot run fails: code that was not analysed is not clean.
param(
    [string]$Config = '',
    [string]$Names = '',
    [string]$Diff = '',
    [string]$Root = '.',
    [string]$Only = ''
)
$ErrorActionPreference = 'Stop'
if (-not $Config) { $Config = Join-Path $Root '.specify/hygiene.yml' }
if (-not (Test-Path -LiteralPath $Config)) {
    [Console]::Error.WriteLine("falta $Config")
    exit 2
}
$configLines = @(Get-Content -LiteralPath $Config)
function Read-List([string]$Key) {
    $on = $false
    $items = @()
    foreach ($row in $configLines) {
        if ($row -match "^${Key}:\s*$") { $on = $true; continue }
        if ($on -and $row -match '^[^ \t-]') { $on = $false }
        if ($on -and $row -match '^\s*-\s*(.+)$') { $items += $Matches[1].Trim().Trim('"') }
    }
    return $items
}
$absRoot = (Resolve-Path -LiteralPath $Root).Path.Replace('\', '/').TrimEnd('/')
$script:failed = $false
$script:summary = @()
$diffRows = @()
if ($Diff) { $diffRows = @(Get-Content -LiteralPath $Diff) }

$gates = @(Read-List 'static_gates')
if ($Only) { $gates = @($gates | Where-Object { $_ -eq $Only }) }
if ($gates.Count -eq 0) {
    Write-Output "INFORMA: static_gates vacio en $Config; no hay gates estaticos que correr"
    exit 0
}

function Add-Note([string]$Text) { $script:summary += $Text }
function Set-GateFailed([string]$Message, [string]$Output = '') {
    [Console]::Error.WriteLine($Message)
    if ($Output) {
        foreach ($row in @($Output -split "`r?`n" | Select-Object -First 30)) { [Console]::Error.WriteLine($row) }
    }
    $script:failed = $true
}
function Resolve-Tool([string]$Name) {
    foreach ($candidate in @("$absRoot/vendor/bin/$Name", "$absRoot/node_modules/.bin/$Name", "$absRoot/vendor/bin/$Name.bat", "$absRoot/node_modules/.bin/$Name.cmd")) {
        if (Test-Path -LiteralPath $candidate -PathType Leaf) { return $candidate }
    }
    $cmd = Get-Command $Name -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    return ''
}
function Invoke-Tool([string]$Exe, [string[]]$Arguments) {
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $here = Get-Location
    try {
        Set-Location -LiteralPath $absRoot
        $text = & $Exe @Arguments 2>&1 | Out-String
        $code = $LASTEXITCODE
    } finally {
        Set-Location $here
        $ErrorActionPreference = $previous
    }
    return @{ Output = $text; Code = $code }
}
function Test-AddedLine([string]$File, [int]$Want) {
    if (-not $Diff) { return $true }
    $current = ''
    $start = 0
    foreach ($row in $diffRows) {
        if ($row.StartsWith('+++ ')) {
            $current = $row.Substring(4).Trim()
            $tab = $current.IndexOf("`t")
            if ($tab -ge 0) { $current = $current.Substring(0, $tab) }
            if ($current.StartsWith('b/')) { $current = $current.Substring(2) }
            continue
        }
        if ($row.StartsWith('@@')) {
            if ($row -match '\+(\d+)') { $start = [int]$Matches[1] }
            continue
        }
        if ($current -ne $File) { continue }
        if ($row.StartsWith('+')) {
            if ($start -eq $Want) { return $true }
            $start++
        } elseif ($row.StartsWith(' ')) {
            $start++
        }
    }
    return $false
}
function Get-Relative([string]$Path) {
    $p = $Path.Replace('\', '/')
    foreach ($prefix in @("$absRoot/", './')) {
        if ($p.StartsWith($prefix)) { $p = $p.Substring($prefix.Length) }
    }
    return $p
}
function Test-Excluded([string]$Path, [string[]]$Rules) {
    $base = ($Path -split '/')[-1]
    foreach ($rule in $Rules) {
        if (-not $rule) { continue }
        if ($rule.EndsWith('/')) {
            if ($Path.StartsWith($rule) -or $Path.Contains("/$rule")) { return $true }
        } else {
            if ($base -eq $rule -or $Path -eq $rule) { return $true }
            if ($Path.StartsWith("$rule/") -or $Path.Contains("/$rule/")) { return $true }
        }
    }
    return $false
}

function Invoke-Phpcs {
    $targets = @()
    if ($Names) {
        $excludes = @(Read-List 'size_excludes')
        foreach ($path in @(Get-Content -LiteralPath $Names)) {
            if (-not $path) { continue }
            if (-not (Test-Path -LiteralPath "$absRoot/$path" -PathType Leaf)) { continue }
            if ($path.EndsWith('.blade.php') -or -not $path.EndsWith('.php')) { continue }
            if ($path -match '(^|/)(moodle-core|vendor)/' -or $path.StartsWith('.specify/') -or $path.StartsWith('.github/') -or $path.StartsWith('node_modules/')) { continue }
            if (Test-Excluded $path $excludes) { continue }
            $targets += "$absRoot/$path"
        }
        if ($targets.Count -eq 0) { Add-Note 'phpcs sin archivos PHP en el cambio'; return }
    } else {
        $targets = @($absRoot)
    }
    $phpcs = Resolve-Tool 'phpcs'
    if (-not $phpcs) {
        Set-GateFailed 'falta phpcs: el gate phpcs es obligatorio (composer require --dev squizlabs/php_codesniffer, o moodlehq/moodle-cs en Moodle)'
        Add-Note 'phpcs no corrio'
        return
    }
    $ruleset = ''
    foreach ($candidate in @('phpcs.xml.dist', 'phpcs.xml', '.phpcs.xml.dist', '.phpcs.xml')) {
        if (Test-Path -LiteralPath "$absRoot/$candidate") { $ruleset = "$absRoot/$candidate"; break }
    }
    if (-not $ruleset) { $ruleset = "$absRoot/.specify/templates/phpcs.xml" }
    if (-not (Test-Path -LiteralPath $ruleset)) {
        Set-GateFailed 'falta el ruleset de phpcs (.specify/templates/phpcs.xml o phpcs.xml.dist)'
        Add-Note 'phpcs no corrio'
        return
    }
    $run = Invoke-Tool $phpcs (@('-q', '-s', '--no-colors', '--report=emacs', "--standard=$ruleset") + $targets)
    # phpcs 3: 0 clean, 1 or 2 findings; phpcs 4 bitmask: 1 fixable, 2 not fixable,
    # 3 both (K10). Above 3, or a ruleset error, did not measure.
    if ($run.Code -gt 3 -or $run.Output -match '(?m)^ERROR: |is not installed|Referenced sniff') {
        Set-GateFailed "phpcs no pudo medir el cambio (exit $($run.Code)):" $run.Output
        Add-Note 'phpcs no corrio'
        return
    }
    $count = 0
    foreach ($row in ($run.Output -split "`r?`n")) {
        # "/abs/file.php:12:5: error - Message (Sniff.Code)"; the path may carry a drive letter.
        if ($row -match '^(.+?\.php):(\d+):(.*)$') {
            $file = Get-Relative $Matches[1]
            $number = [int]$Matches[2]
            if (Test-AddedLine $file $number) {
                [Console]::Error.WriteLine("phpcs: ${file}:${number}:$($Matches[3])")
                $count++
            }
        }
    }
    if ($count -gt 0) { $script:failed = $true; Add-Note "phpcs $count hallazgo(s)" } else { Add-Note 'phpcs ok' }
}

function Get-BaselineGrowth {
    $out = @()
    if (-not $Diff) { return $out }
    $from = ''
    $inBase = $false
    $baseNew = $false
    $lastRemoved = -1
    $added = @{}
    $paths = @{}
    foreach ($row in $diffRows) {
        if ($row.StartsWith('--- ')) { $from = ($row.Substring(4).Trim() -split "`t")[0]; continue }
        if ($row.StartsWith('+++ ')) {
            $cur = ($row.Substring(4).Trim() -split "`t")[0]
            if ($cur.StartsWith('b/')) { $cur = $cur.Substring(2) }
            $isNew = ($from -eq '/dev/null')
            if ($isNew) { $added[$cur] = $true }
            $inBase = ($cur -match '(^|/)phpstan-baseline\.neon$')
            if ($inBase) { $baseNew = $isNew }
            $lastRemoved = -1
            continue
        }
        if (-not $inBase) { continue }
        if ($row -match '^-\s*count:\s*(\d+)') { $lastRemoved = [int]$Matches[1]; continue }
        if ($row.StartsWith('+')) {
            $text = $row.Substring(1)
            if ($baseNew) {
                if ($text -match 'path:\s*(.+)$') { $paths[$Matches[1].Trim().Trim('"').Trim("'")] = $true }
                continue
            }
            if ($text -match 'message:|path:|identifier:') { $out += "entrada nueva: $text"; continue }
            if ($text -match 'count:\s*(\d+)') {
                if ($lastRemoved -lt 0 -or [int]$Matches[1] -gt $lastRemoved) { $out += "count sube: $text" }
                $lastRemoved = -1
            }
        }
    }
    foreach ($p in $paths.Keys) { if ($added.ContainsKey($p)) { $out += "archivo nuevo en la baseline: $p" } }
    return $out
}

function Invoke-Larastan {
    $neon = ''
    foreach ($candidate in @('phpstan.neon.dist', 'phpstan.neon', 'phpstan.dist.neon')) {
        if (Test-Path -LiteralPath "$absRoot/$candidate") { $neon = $candidate; break }
    }
    if (-not $neon) {
        Set-GateFailed 'falta phpstan.neon.dist en la raiz (lo instala specify init); Larastan es obligatorio'
        Add-Note 'larastan no corrio'
        return
    }
    $level = ''
    foreach ($row in @(Get-Content -LiteralPath "$absRoot/$neon")) {
        if ($row -match '^\s*level:\s*(\S+)') { $level = $Matches[1].Trim('"').Trim("'"); break }
    }
    if ($level -ne 'max') {
        if ($level -notmatch '^\d+$') { Set-GateFailed "$neon no declara level; MAS exige level 6 o mayor"; Add-Note 'larastan sin level'; return }
        if ([int]$level -lt 6) { Set-GateFailed "$neon usa level $level; MAS exige level 6 o mayor"; Add-Note "larastan level $level"; return }
    }
    $growth = @(Get-BaselineGrowth)
    if ($growth.Count -gt 0) {
        Set-GateFailed 'phpstan-baseline.neon solo puede achicarse: el codigo nuevo se arregla, no se agrega a la baseline:' ($growth -join "`n")
        Add-Note 'larastan baseline crece'
    }
    $phpstan = Resolve-Tool 'phpstan'
    if (-not $phpstan) {
        Set-GateFailed 'falta vendor/bin/phpstan: composer require --dev larastan/larastan y composer install'
        Add-Note 'larastan no corrio'
        return
    }
    $run = Invoke-Tool $phpstan @('analyse', '--no-progress', '--no-interaction', '--error-format=raw', '--memory-limit=1G', '-c', $neon)
    if ($run.Code -eq 0) { Add-Note "larastan ok (level $level)"; return }
    $rows = @($run.Output -split "`r?`n" | Where-Object { $_ -match '^\S.*:\d+:' })
    if ($run.Code -eq 1 -and $rows.Count -gt 0) {
        foreach ($row in $rows) { [Console]::Error.WriteLine("larastan: $row") }
        $script:failed = $true
        Add-Note "larastan $($rows.Count) error(es)"
        return
    }
    Set-GateFailed "phpstan no pudo analizar (exit $($run.Code)):" $run.Output
    Add-Note 'larastan no corrio'
}

function Invoke-Tsc {
    $tsc = Resolve-Tool 'tsc'
    if (-not $tsc) {
        Set-GateFailed 'falta tsc (typescript en devDependencies y npm ci); el gate tsc es obligatorio'
        Add-Note 'tsc no corrio'
        return
    }
    $projects = @(Read-List 'tsc_projects')
    if ($projects.Count -eq 0) { $projects = @('tsconfig.json') }
    $total = 0
    $inherited = 0
    # With -Names, errors in files the change does not touch are inherited (K3).
    $changedNames = $null
    if ($Names) {
        $changedNames = @{}
        foreach ($path in @(Get-Content -LiteralPath $Names)) { if ($path.Trim()) { $changedNames[$path.Trim().Replace('\', '/')] = $true } }
    }
    foreach ($project in $projects) {
        if (-not (Test-Path -LiteralPath "$absRoot/$project")) {
            Set-GateFailed "falta $project para tsc --noEmit"
            Add-Note 'tsc no corrio'
            return
        }
        $run = Invoke-Tool $tsc @('--noEmit', '--pretty', 'false', '-p', $project)
        $errors = @($run.Output -split "`r?`n" | Where-Object { $_ -match 'error TS' })
        if ($run.Code -ne 0 -and $errors.Count -eq 0) {
            Set-GateFailed "tsc no pudo correr sobre $project (exit $($run.Code)):" $run.Output
            Add-Note 'tsc no corrio'
            return
        }
        foreach ($row in $errors) {
            # "resources/js/app.tsx(3,7): error TS2322: ..."; a global error has no file and counts.
            $file = ''
            if ($row -match '^(.+?)\(\d+,\d+\): error TS') { $file = $Matches[1].Replace('\', '/'); if ($file.StartsWith('./')) { $file = $file.Substring(2) } }
            if ($changedNames -and $file -and -not $changedNames.ContainsKey($file)) {
                [Console]::Error.WriteLine("tsc HEREDADO: $row")
                $inherited++
            } else {
                [Console]::Error.WriteLine("tsc: $row")
                $total++
            }
        }
    }
    $extra = ''
    if ($inherited -gt 0) { $extra = " ($inherited heredado(s) fuera del cambio)" }
    if ($total -gt 0) { $script:failed = $true; Add-Note "tsc $total error(es)$extra" } else { Add-Note "tsc ok$extra" }
}

foreach ($gate in $gates) {
    switch ($gate) {
        'phpcs' { Invoke-Phpcs }
        'larastan' { Invoke-Larastan }
        'tsc' { Invoke-Tsc }
        default { Set-GateFailed "gate estatico desconocido en static_gates: $gate"; Add-Note "$gate desconocido" }
    }
}
Write-Output ("STATIC: " + ($script:summary -join ', ') + '.')
if ($script:failed) { exit 1 }
exit 0
