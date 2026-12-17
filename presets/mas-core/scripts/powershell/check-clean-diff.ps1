# Clean code on the changed files. Windows PowerShell 5.1.
# PHPMD for PHP, ESLint (sonarjs) for JS/TS, jscpd for duplication; only
# findings on added lines count. info warns and block fails on new findings.
# A tool that clean_langs needs and that cannot run fails in both modes.
param(
    [string]$Config = '',
    [string]$Findings = '',
    [string]$Baseline = '',
    [string]$Mode = '',
    [string]$Names = '',
    [string]$Diff = '',
    [string]$Root = '.'
)
$ErrorActionPreference = 'Stop'
$configLines = @()
if ($Config) { $configLines = @(Get-Content -LiteralPath $Config) }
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
if (-not $Mode) {
    foreach ($row in $configLines) {
        if ($row -match '^clean_code_mode:\s*(.+)$') { $Mode = $Matches[1].Trim().Trim('"') }
    }
}
if (-not $Mode) { $Mode = 'info' }
$absRoot = (Resolve-Path -LiteralPath $Root).Path.Replace('\', '/').TrimEnd('/')
$script:toolError = $false
$script:extra = @()

$diffRows = @()
if ($Diff) { $diffRows = @(Get-Content -LiteralPath $Diff) }
function Test-AddedRange([string]$File, [int]$First, [int]$Last) {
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
            if ($start -ge $First -and $start -le $Last) { return $true }
            $start++
        } elseif ($row.StartsWith(' ')) {
            $start++
        }
    }
    return $false
}
function Get-Relative([string]$Path) {
    $p = $Path.Replace('\', '/')
    $rootPrefix = $Root.Replace('\', '/').TrimEnd('/') + '/'
    foreach ($prefix in @("$absRoot/", $rootPrefix, './')) {
        if ($p.StartsWith($prefix)) { $p = $p.Substring($prefix.Length) }
    }
    return $p
}
function Resolve-Tool([string]$Name) {
    foreach ($candidate in @("$absRoot/vendor/bin/$Name", "$absRoot/node_modules/.bin/$Name", "$absRoot/vendor/bin/$Name.bat", "$absRoot/node_modules/.bin/$Name.cmd")) {
        if (Test-Path -LiteralPath $candidate -PathType Leaf) { return $candidate }
    }
    $cmd = Get-Command $Name -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    return ''
}
function Set-ToolFailed([string]$Message, [string]$Output = '') {
    [Console]::Error.WriteLine($Message)
    if ($Output) {
        $rows = @($Output -split "`r?`n" | Select-Object -First 20)
        foreach ($row in $rows) { [Console]::Error.WriteLine($row) }
    }
    $script:toolError = $true
}
function Invoke-Tool([string]$Exe, [string[]]$Arguments, [string]$WorkDir = '') {
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $here = Get-Location
    try {
        if ($WorkDir) { Set-Location -LiteralPath $WorkDir }
        $text = & $Exe @Arguments 2>&1 | Out-String
        $code = $LASTEXITCODE
    } finally {
        Set-Location $here
        $ErrorActionPreference = $previous
    }
    return @{ Output = $text; Code = $code }
}
function Add-Locations([string]$Output) {
    foreach ($row in ($Output -split "`r?`n")) {
        # "file:line<sep>rest": ":" for fake tools, blanks for phpmd text.
        if ($row -match '^(.+?):(\d+)(?:[:\s]+(.*))?$') {
            $file = Get-Relative $Matches[1]
            $number = [int]$Matches[2]
            $rest = ''
            if ($Matches[3]) { $rest = ($Matches[3] -replace '\s+', ' ').Trim() }
            if (Test-AddedRange $file $number $number) { $script:extra += "${file}:${number} $rest" }
        }
    }
}
function Invoke-Phpmd([string[]]$Paths) {
    $phpmd = Resolve-Tool 'phpmd'
    if (-not $phpmd) {
        Set-ToolFailed 'falta phpmd: es obligatorio para los archivos PHP del diff (instalalo o usa el job pr-hygiene)'
        return
    }
    $rules = Join-Path $Root '.specify/templates/phpmd.xml'
    if (-not (Test-Path -LiteralPath $rules)) { $rules = Join-Path $PSScriptRoot '../../templates/phpmd.xml' }
    $targets = ($Paths | ForEach-Object { "$absRoot/$_" }) -join ','
    # --suffixes: phpmd skips any other suffix without a word, so CakePHP views
    # (.ctp, PHP with inline HTML) would pass unmeasured.
    $run = Invoke-Tool $phpmd @($targets, 'text', $rules, '--suffixes', 'php,ctp')
    # 0 clean, 2 violations. 1 is an exception and 3 a file phpmd could not parse.
    if ($run.Code -ne 0 -and $run.Code -ne 2) {
        Set-ToolFailed "phpmd no pudo medir el diff (exit $($run.Code)):" $run.Output
        return
    }
    Add-Locations $run.Output
}
# clean_prerequisites in hygiene.yml: "path => command". Typed ESLint
# (nestjs-react) needs generated code such as the Prisma client and the built
# @demo/contracts; without it ESLint reports false no-unsafe-* findings. A
# missing path is built first; if that fails the gate fails with the reason.
# MAS_CLEAN_NO_BUILD=1 only checks.
function Test-CleanPrerequisites {
    $ready = $true
    foreach ($prereq in @(Read-List 'clean_prerequisites')) {
        if (-not $prereq) { continue }
        $at = $prereq.IndexOf(' => ')
        $prPath = $prereq
        $prCmd = ''
        if ($at -ge 0) { $prPath = $prereq.Substring(0, $at); $prCmd = $prereq.Substring($at + 4) }
        if (Test-Path -LiteralPath (Join-Path $absRoot $prPath)) { continue }
        if (-not $prCmd -or $env:MAS_CLEAN_NO_BUILD -eq '1') {
            $how = $prCmd
            if (-not $how) { $how = 'ver hygiene.yml' }
            Set-ToolFailed "falta $prPath, que ESLint tipado necesita (generalo con: $how); sin eso da hallazgos no-unsafe-* falsos y el gate no mide JS/TS"
            $ready = $false
            continue
        }
        [Console]::Error.WriteLine("clean-code: falta $prPath; se genera con: $prCmd")
        $shell = 'sh'
        $shellArgs = @('-c', $prCmd)
        if (-not (Get-Command 'sh' -ErrorAction SilentlyContinue)) { $shell = 'cmd'; $shellArgs = @('/c', $prCmd) }
        $run = Invoke-Tool $shell $shellArgs $absRoot
        if ($run.Code -ne 0 -or -not (Test-Path -LiteralPath (Join-Path $absRoot $prPath))) {
            Set-ToolFailed "no se pudo generar $prPath con '$prCmd' (exit $($run.Code)); sin eso ESLint tipado da hallazgos falsos y el gate no mide JS/TS:" $run.Output
            $ready = $false
        }
    }
    return $ready
}
function Invoke-Eslint([string[]]$Paths) {
    if (-not (Test-CleanPrerequisites)) { return }
    $eslint = Resolve-Tool 'eslint'
    if (-not $eslint) {
        Set-ToolFailed 'falta eslint: es obligatorio para los archivos JS/TS del diff (corre la instalacion del proyecto)'
        return
    }
    $configFile = "$absRoot/eslint.clean.config.mjs"
    if (-not (Test-Path -LiteralPath $configFile)) {
        Set-ToolFailed 'falta eslint.clean.config.mjs en la raiz del proyecto; el gate no puede medir JS/TS'
        return
    }
    $arguments = @('--no-config-lookup', '-c', $configFile, '--format', 'json') + @($Paths | ForEach-Object { "$absRoot/$_" })
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $here = Get-Location
    try {
        Set-Location -LiteralPath $absRoot
        $json = & $eslint @arguments 2>$null | Out-String
        $code = $LASTEXITCODE
    } finally {
        Set-Location $here
        $ErrorActionPreference = $previous
    }
    # 2 means the config or a plugin did not load. That is not "0 findings".
    if ($code -ge 2) {
        Set-ToolFailed "eslint no pudo cargar la configuracion o un plugin (exit $code); el gate no midio JS/TS:" $json
        return
    }
    try {
        $results = @($json | ConvertFrom-Json)
    } catch {
        Set-ToolFailed 'no se pudo leer la salida de eslint:' $json
        return
    }
    foreach ($result in $results) {
        $file = Get-Relative ([string]$result.filePath)
        foreach ($message in @($result.messages)) {
            if ($null -eq $message) { continue }
            $line = 0
            if ($message.line) { $line = [int]$message.line }
            $text = ([string]$message.message -replace '\s+', ' ').Trim()
            # A file no `files` block matches is skipped by ESLint with a
            # warning: say so instead of counting it as clean.
            if (-not $message.ruleId -and -not $message.fatal -and $text.StartsWith('File ignored')) {
                if ($text.Contains('no matching configuration')) {
                    [Console]::Error.WriteLine("AVISO: eslint no mide ${file}: ningun bloque `"files`" de eslint.clean.config.mjs lo cubre")
                }
                continue
            }
            if ($message.fatal) {
                Set-ToolFailed "eslint no pudo analizar ${file}:${line}: $text"
                continue
            }
            if (Test-AddedRange $file $line $line) { $script:extra += "${file}:${line} $($message.ruleId) $text" }
        }
    }
}
function Invoke-Jscpd([string[]]$Paths) {
    $jscpd = Resolve-Tool 'jscpd'
    if (-not $jscpd) {
        Set-ToolFailed 'falta jscpd: es obligatorio para medir duplicacion en el diff'
        return
    }
    $arguments = @('--reporters', 'console', '--min-lines=8', '--min-tokens=50') + @($Paths | ForEach-Object { "$absRoot/$_" })
    $run = Invoke-Tool $jscpd $arguments
    if ($run.Code -ne 0) {
        Set-ToolFailed "jscpd no pudo medir el diff (exit $($run.Code)):" $run.Output
        return
    }
    $first = $null
    foreach ($row in (($run.Output -replace "\x1b\[[0-9;]*m", '') -split "`r?`n")) {
        if ($row -match '^\s+(- )?(\S.*?) \[(\d+):\d+ - (\d+):\d+\]') {
            $fragment = @{ File = (Get-Relative $Matches[2]); First = [int]$Matches[3]; Last = [int]$Matches[4] }
            if ($Matches[1]) { $first = $fragment; continue }
            if ($first) {
                if ((Test-AddedRange $first.File $first.First $first.Last) -or (Test-AddedRange $fragment.File $fragment.First $fragment.Last)) {
                    $script:extra += "$($first.File):$($first.First)-$($first.Last) duplicado en $($fragment.File):$($fragment.First)-$($fragment.Last) (jscpd)"
                }
                $first = $null
            }
        }
    }
}

if ($Names) {
    $langs = @(Read-List 'clean_langs')
    $excludes = @(Read-List 'size_excludes')
    $php = @()
    $js = @()
    $all = @()
    foreach ($path in Get-Content -LiteralPath $Names) {
        if (-not $path) { continue }
        # A deleted file is not measured (deleting dead code must not fail).
        if (-not (Test-Path -LiteralPath (Join-Path $Root $path))) { continue }
        # Vendored code, Moodle core and the kit itself are not the project's code.
        if ($path.StartsWith('moodle-core/') -or $path.Contains('/moodle-core/') -or $path.StartsWith('.specify/')) { continue }
        $skip = $false
        $base = Split-Path -Leaf $path
        foreach ($rule in $excludes) {
            if (-not $rule) { continue }
            if ($rule.EndsWith('/')) {
                if ($path.StartsWith($rule) -or $path.Contains('/' + $rule)) { $skip = $true }
            } elseif ($base -eq $rule -or $path -eq $rule -or $path.StartsWith($rule + '/') -or $path.Contains('/' + $rule + '/')) {
                $skip = $true
            }
        }
        if ($skip) { continue }
        # Blade templates are not PHP classes; phpmd cannot parse them.
        if ($path.EndsWith('.blade.php')) { continue }
        if ($langs -contains 'php' -and ($path.EndsWith('.php') -or $path.EndsWith('.ctp'))) { $php += $path }
        if (($langs -contains 'js' -or $langs -contains 'ts') -and $path -match '\.(js|jsx|ts|tsx|mjs|cjs)$') { $js += $path }
        if ($path -match '\.(php|js|jsx|ts|tsx|mjs|cjs|vue|css|scss)$') { $all += $path }
    }
    if ($php.Count -gt 0) { Invoke-Phpmd $php }
    if ($js.Count -gt 0) { Invoke-Eslint $js }
    if ($all.Count -gt 0) { Invoke-Jscpd $all }
}
if (-not $Findings -and -not $Names) {
    [Console]::Error.WriteLine('falta la lista de archivos del diff')
    exit 1
}
$known = @()
if ($Baseline -and (Test-Path -LiteralPath $Baseline)) {
    $known = @(Get-Content -LiteralPath $Baseline)
}
$lines = @()
if ($Findings) { $lines = @(Get-Content -LiteralPath $Findings) }
$lines += $script:extra
$new = 0
foreach ($line in $lines) {
    if ([string]::IsNullOrWhiteSpace($line)) { continue }
    if ($known -contains $line) { continue }
    [Console]::Error.WriteLine("clean-code: $line")
    $new++
}
if ($script:toolError) {
    [Console]::Error.WriteLine('clean-code: una herramienta obligatoria no corrio; el diff no esta medido')
    exit 1
}
if ($new -eq 0) { exit 0 }
if ($Mode -eq 'block') {
    [Console]::Error.WriteLine("$new hallazgos nuevos de clean code")
    exit 1
}
[Console]::Error.WriteLine("INFORMA: $new hallazgos de clean code (modo info)")
exit 0
