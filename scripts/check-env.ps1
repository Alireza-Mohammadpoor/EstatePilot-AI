<#
.SYNOPSIS
  Validates .env before "docker compose up". Never prints secret values and never writes files.
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\scripts\check-env.ps1
#>
param([string]$Path = (Join-Path (Split-Path -Parent $PSScriptRoot) ".env"))

$script:errors = 0
function Fail($text) { Write-Host "[ERROR] $text" -ForegroundColor Red; $script:errors++ }
function Warn($text) { Write-Host "[WARN]  $text" -ForegroundColor Yellow }

if (-not (Test-Path -LiteralPath $Path)) {
    Fail ".env not found. Run: Copy-Item .env.example .env"
    exit 1
}

$bytes = [System.IO.File]::ReadAllBytes((Resolve-Path -LiteralPath $Path).Path)
if ($bytes.Length -ge 2 -and (($bytes[0] -eq 0xFF -and $bytes[1] -eq 0xFE) -or ($bytes[0] -eq 0xFE -and $bytes[1] -eq 0xFF))) {
    Fail ".env is saved as UTF-16. Save it as UTF-8 (Notepad or VS Code: Save with encoding)."
    exit 1
}

$values = @{}
foreach ($line in (Get-Content -LiteralPath $Path -Encoding UTF8)) {
    if ($line -match '^\s*(#|$)') { continue }
    if ($line -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$') {
        $name = $Matches[1]
        $value = $Matches[2].Trim()
        if ($value.Length -ge 2 -and (($value.StartsWith('"') -and $value.EndsWith('"')) -or ($value.StartsWith("'") -and $value.EndsWith("'")))) {
            $value = $value.Substring(1, $value.Length - 2)
        }
        $values[$name] = $value
    }
}
function Get-Value($name) { if ($values.ContainsKey($name)) { $values[$name] } else { "" } }

foreach ($name in $values.Keys) {
    if ($values[$name].Contains('$')) { Fail "$name contains '`$', which Docker Compose treats as a variable. Use a different value." }
}

$password = Get-Value "POSTGRES_PASSWORD"
if (-not $password) { Fail "POSTGRES_PASSWORD is empty." }
elseif ($password -notmatch '^[A-Za-z0-9._~-]+$') { Fail "POSTGRES_PASSWORD may only contain letters, digits and . _ ~ - (it is part of a URL)." }

foreach ($name in "POSTGRES_USER", "POSTGRES_DB") {
    $item = Get-Value $name
    if ($item -and $item -notmatch '^[A-Za-z_][A-Za-z0-9_]*$') { Fail "$name may only contain letters, digits and underscores." }
}

if ((Get-Value "SECRET_KEY").Length -lt 32) { Fail "SECRET_KEY must be at least 32 characters." }

$email = Get-Value "FIRST_ADMIN_EMAIL"
$adminPassword = Get-Value "FIRST_ADMIN_PASSWORD"
if (-not $email -and -not $adminPassword) { Warn "FIRST_ADMIN_* not set: the seed script will create roles but no login." }
elseif (-not $email -or -not $adminPassword) { Fail "Set both FIRST_ADMIN_EMAIL and FIRST_ADMIN_PASSWORD, or neither." }
else {
    if ($email -notmatch '^[^@\s]+@[^@\s]+\.[^@\s]+$' -or $email -match '\.(local|localhost|test|invalid)$') {
        Fail "FIRST_ADMIN_EMAIL will be rejected by login (needs a normal domain, not .local/.test)."
    }
    if ($adminPassword.Length -lt 10 -or [System.Text.Encoding]::UTF8.GetByteCount($adminPassword) -gt 72) {
        Fail "FIRST_ADMIN_PASSWORD needs 10+ characters and at most 72 bytes."
    }
}

$environment = Get-Value "ENVIRONMENT"
if ($environment -and @("development", "test", "production") -cnotcontains $environment) { Fail "ENVIRONMENT must be development, test or production." }

$dimension = Get-Value "EMBEDDING_DIM"
if ($dimension -and $dimension -ne "1536") { Fail "EMBEDDING_DIM must stay 1536 unless you add a migration (see docs/database/schema.md)." }

foreach ($prefix in "LLM", "EMBEDDING") {
    $provider = Get-Value "${prefix}_PROVIDER"
    if ($provider -and $provider -ne "none") {
        if ($provider -cne "openai_compatible") { Fail "${prefix}_PROVIDER must be none or openai_compatible." }
        foreach ($suffix in "BASE_URL", "API_KEY", "MODEL") {
            if (-not (Get-Value "${prefix}_$suffix")) { Warn "${prefix}_$suffix is empty; AI requests will fail." }
        }
    }
}

$chatId = Get-Value "TELEGRAM_STAFF_CHAT_ID"
if ($chatId -and $chatId -notmatch '^-?\d+$') { Fail "TELEGRAM_STAFF_CHAT_ID must be a number." }
if ((Get-Value "TELEGRAM_WEBHOOK_URL") -and -not (Get-Value "TELEGRAM_WEBHOOK_SECRET")) { Fail "TELEGRAM_WEBHOOK_SECRET is required with a webhook URL." }

foreach ($name in "DB_PORT", "BACKEND_PORT", "FRONTEND_PORT", "N8N_PORT") {
    $port = Get-Value $name
    if ($port -and $port -notmatch '^\d{1,5}$') { Fail "$name must be a port number." }
}

if ($script:errors -gt 0) { Write-Host "$($script:errors) problem(s) found."; exit 1 }
Write-Host "[OK] .env passed the checks." -ForegroundColor Green
exit 0
