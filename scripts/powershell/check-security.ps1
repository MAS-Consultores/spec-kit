# Security gate (Constitution principle I): Semgrep SAST and gitleaks secret
# scanning. Windows PowerShell 5.1 twin of bash/check-security.sh.
#   check-security.ps1 [-Root DIR] [-Config FILE] [-Base REF] [-ReportOnly]
#                      [-Skip semgrep|gitleaks] [-Offline] [-Changed FILE] [-WriteBaseline]
# Full mode never blocks on inherited code: pairs in .specify/security-baseline.txt
# ("path<TAB>rule", written by -WriteBaseline) and, with -Changed, findings in
# files the PR does not touch are HEREDADO (inform). Diff mode ignores both.
# -Base REF: diff mode (only findings after REF count), always blocking.
# No -Base: full scan; blocking unless security_full_mode is "report".
# Semgrep ERROR/CRITICAL/HIGH and any gitleaks secret block; WARNING informs.
# A required tool that is missing or crashes fails in every mode.
param(
    [string]$Root = '.',
    [string]$Config = '',
    [string]$Base = '',
    [switch]$ReportOnly,
    [string[]]$Skip = @(),
    [switch]$Offline,
    [string]$Changed = '',
    [switch]$WriteBaseline
)
$ErrorActionPreference = 'Stop'
foreach ($item in $Skip) {
    if ($item -ne 'semgrep' -and $item -ne 'gitleaks') {
        [Console]::Error.WriteLine("-Skip acepta semgrep o gitleaks: $item")
        exit 2
    }
}
if ($env:MAS_SEMGREP_OFFLINE -eq '1') { $Offline = $true }
if ($Changed) { $Changed = (Resolve-Path -LiteralPath $Changed).Path }
Set-Location -LiteralPath $Root
if (-not $Config) { $Config = '.specify/hygiene.yml' }
$configLines = @()
if (Test-Path -LiteralPath $Config) { $configLines = @(Get-Content -LiteralPath $Config) }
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
$fullMode = 'block'
foreach ($row in $configLines) {
    if ($row -match '^security_full_mode:\s*(.+)$') { $fullMode = $Matches[1].Trim().Trim('"') }
}
$packs = @(Read-List 'semgrep_packs')
$excludes = @(Read-List 'security_excludes')
if ($Base) { $scan = 'diff'; $gate = 'block' } else { $scan = 'full'; $gate = $fullMode }
if ($ReportOnly) { $gate = 'report' }
if ($WriteBaseline -and $Base) {
    [Console]::Error.WriteLine('-WriteBaseline solo vale en modo completo (sin -Base)')
    exit 2
}
$baselineFile = '.specify/security-baseline.txt'
$known = @{}
if ($scan -eq 'full' -and -not $WriteBaseline -and (Test-Path -LiteralPath $baselineFile)) {
    foreach ($row in Get-Content -LiteralPath $baselineFile -Encoding UTF8) {
        $row = $row.Trim()
        if ($row -and -not $row.StartsWith('#') -and $row.Contains("`t")) { $known[$row] = $true }
    }
}
$changedSet = $null
if ($scan -eq 'full' -and $Changed) {
    $changedSet = @{}
    foreach ($row in Get-Content -LiteralPath $Changed -Encoding UTF8) {
        $row = $row.Trim().Replace('\', '/')
        if ($row) { $changedSet[$row] = $true }
    }
}
$pairs = @{}
$inherited = 0

$work = Join-Path ([IO.Path]::GetTempPath()) ("mas-security-" + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $work | Out-Null
$toolError = $false
$blocking = 0
$warnings = 0
$leaks = 0
function Fail([string]$Message) {
    [Console]::Error.WriteLine("FALLA: $Message")
    $script:toolError = $true
}
function Invoke-Native([string]$Exe, [string[]]$Arguments, [string]$Log) {
    # Start-Process keeps native stderr from turning into terminating errors.
    $proc = Start-Process -FilePath $Exe -ArgumentList ($Arguments | ForEach-Object {
            if ($_ -match '[\s"]') { '"' + ($_ -replace '"', '\"') + '"' } else { $_ }
        }) -NoNewWindow -Wait -PassThru -RedirectStandardOutput $Log -RedirectStandardError "$Log.err"
    return $proc.ExitCode
}
try {
    if ($Skip -notcontains 'semgrep') {
        $semgrep = Get-Command semgrep -ErrorAction SilentlyContinue
        if (-not $semgrep) {
            Fail 'semgrep no esta instalado (pipx install semgrep==1.186.0).'
        } else {
            $arguments = @('scan', '--metrics=off', '--disable-version-check', '--quiet')
            $rules = @()
            if (Test-Path -LiteralPath '.specify/semgrep') {
                $rules += @(Get-ChildItem -LiteralPath '.specify/semgrep' -Filter '*.yml' -File | Sort-Object Name |
                        ForEach-Object { '.specify/semgrep/' + $_.Name })
            }
            if (Test-Path -LiteralPath '.semgrep.yml') { $rules += '.semgrep.yml' }
            foreach ($rule in $rules) { $arguments += @('--config', $rule) }
            if (-not $Offline) { foreach ($pack in $packs) { $arguments += @('--config', $pack) } }
            foreach ($pattern in $excludes) { $arguments += @('--exclude', $pattern) }
            if ($scan -eq 'diff') { $arguments += @('--baseline-commit', $Base) }
            $json = Join-Path $work 'semgrep.json'
            $arguments += @('--json-output', $json, '.')
            if ($rules.Count -eq 0) {
                Fail 'no hay reglas en .specify/semgrep ni .semgrep.yml.'
            } else {
                $log = Join-Path $work 'semgrep.txt'
                $rc = Invoke-Native $semgrep.Source $arguments $log
                if ($rc -ne 0 -or -not (Test-Path -LiteralPath $json) -or (Get-Item -LiteralPath $json).Length -eq 0) {
                    foreach ($file in @($log, "$log.err")) {
                        if (Test-Path -LiteralPath $file) { Get-Content -LiteralPath $file -Tail 20 | ForEach-Object { [Console]::Error.WriteLine($_) } }
                    }
                    Fail "semgrep termino con codigo $rc sin resultado legible."
                } else {
                    $data = Get-Content -LiteralPath $json -Raw -Encoding UTF8 | ConvertFrom-Json
                    foreach ($result in @($data.results)) {
                        if ($null -eq $result) { continue }
                        $severity = ([string]$result.extra.severity).ToUpperInvariant()
                        $rule = ([string]$result.check_id).Split('.')[-1]
                        $message = (([string]$result.extra.message) -split '\s+' -join ' ').Trim()
                        if ($message.Length -gt 160) { $message = $message.Substring(0, 160) }
                        $path = ([string]$result.path).Replace('\', '/')
                        if ($path.StartsWith('./')) { $path = $path.Substring(2) }
                        $where = "${path}:$($result.start.line)"
                        if (@('ERROR', 'CRITICAL', 'HIGH') -contains $severity) {
                            $pair = "$path`t$rule"
                            $pairs[$pair] = $true
                            if ($known.ContainsKey($pair)) {
                                $inherited++
                                [Console]::Error.WriteLine("HEREDADO $where $rule (security-baseline): $message")
                            } elseif ($null -ne $changedSet -and -not $changedSet.ContainsKey($path)) {
                                $inherited++
                                [Console]::Error.WriteLine("HEREDADO $where $rule (archivo fuera del PR): $message")
                            } else {
                                $blocking++
                                [Console]::Error.WriteLine("BLOQUEA $where ${rule}: $message")
                            }
                        } else {
                            $warnings++
                            [Console]::Error.WriteLine("AVISO $where ${rule}: $message")
                        }
                    }
                    $errors = @(@($data.errors) | Where-Object { $_ -and ([string]$_.level).ToLowerInvariant() -eq 'error' })
                    foreach ($item in $errors) {
                        $text = [string]$item.message
                        if ($text.Length -gt 200) { $text = $text.Substring(0, 200) }
                        [Console]::Error.WriteLine("ERROR semgrep: $text")
                    }
                    if ($errors.Count -gt 0) { Fail "semgrep reporto $($errors.Count) error(es) de analisis." }
                    elseif ($WriteBaseline) {
                        $lines = @('# Hallazgos heredados (path<TAB>regla) que el escaneo completo informa sin bloquear.',
                            '# Lo escribe check-security.sh --write-baseline; el diff del PR los sigue bloqueando.')
                        $lines += @($pairs.Keys | Sort-Object { $_ } -CaseSensitive)
                        [IO.File]::WriteAllText((Join-Path (Get-Location) $baselineFile), (($lines -join "`n") + "`n"), (New-Object Text.UTF8Encoding($false)))
                        [Console]::Error.WriteLine("INFORMA: $($pairs.Count) par(es) escritos en $baselineFile")
                        $inherited += $blocking
                        $blocking = 0
                    }
                }
            }
        }
    }

    if ($Skip -notcontains 'gitleaks') {
        $gitleaks = Get-Command gitleaks -ErrorAction SilentlyContinue
        if (-not $gitleaks) {
            Fail 'gitleaks no esta instalado (v8.24.3).'
        } else {
            $leaksConfig = '.specify/templates/gitleaks.toml'
            if (Test-Path -LiteralPath '.gitleaks.toml') { $leaksConfig = '.gitleaks.toml' }
            if (-not (Test-Path -LiteralPath $leaksConfig)) {
                Fail "falta la configuracion de gitleaks ($leaksConfig)."
            } else {
                $report = Join-Path $work 'gitleaks.json'
                $common = @('--no-banner', '--redact', '--exit-code', '1', '--config', $leaksConfig,
                    '--report-format', 'json', '--report-path', $report)
                if ($scan -eq 'diff') {
                    $arguments = @('git') + $common + @("--log-opts=$Base..HEAD", '.')
                } else {
                    $arguments = @('dir') + $common + @('.')
                }
                $log = Join-Path $work 'gitleaks.log'
                $rc = Invoke-Native $gitleaks.Source $arguments $log
                if ($rc -eq 1) {
                    $found = @()
                    if (Test-Path -LiteralPath $report) {
                        $found = @(Get-Content -LiteralPath $report -Raw -Encoding UTF8 | ConvertFrom-Json)
                    }
                    $found = @($found | Where-Object { $_ })
                    foreach ($leak in $found) { [Console]::Error.WriteLine("SECRETO $($leak.File):$($leak.StartLine) $($leak.RuleID)") }
                    $leaks = [Math]::Max(1, $found.Count)
                } elseif ($rc -ne 0) {
                    foreach ($file in @($log, "$log.err")) {
                        if (Test-Path -LiteralPath $file) { Get-Content -LiteralPath $file | ForEach-Object { [Console]::Error.WriteLine($_) } }
                    }
                    Fail "gitleaks termino con codigo $rc."
                }
            }
        }
    }
} finally {
    Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue
}

[Console]::Error.WriteLine("SECURITY ($scan, $gate): semgrep $blocking bloqueante(s), $warnings aviso(s) y $inherited heredado(s); gitleaks $leaks secreto(s).")
if ($toolError) { exit 1 }
if ($gate -eq 'block' -and ($blocking -gt 0 -or $leaks -gt 0)) {
    [Console]::Error.WriteLine("FALLA: corrige los hallazgos o marcalos con 'nosemgrep: <regla> -- <motivo>' / 'gitleaks:allow' justificados en el PR.")
    exit 1
}
exit 0
