<#
.SYNOPSIS
    Creates and verifies a PostgreSQL custom-format backup (.dump) for NDI-CRP.
.DESCRIPTION
    Reads database connection settings from .env (never hardcoding credentials),
    executes pg_dump -Fc outside the project directory, and verifies the archive
    contents using pg_restore --list.
#>
param(
    [string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot),
    [string]$BackupDir = "C:\Users\dell\.gemini\antigravity\backups\ndi-crp\db",
    [string]$PgBinDir = "C:\Program Files\PostgreSQL\16\bin"
)

$ErrorActionPreference = "Stop"

$envFile = Join-Path $ProjectRoot ".env"
if (-not (Test-Path $envFile)) {
    throw ".env file not found at $envFile. Copy .env.example to .env first."
}

$envVars = @{}
Get-Content $envFile | ForEach-Object {
    if ($_ -match '^\s*([^#][^=]+?)\s*=\s*(.*)\s*$') {
        $k = $matches[1].Trim()
        $v = $matches[2].Trim().Trim('"').Trim("'")
        $envVars[$k] = $v
    }
}

$pgHost = if ($envVars["POSTGRES_HOST"]) { $envVars["POSTGRES_HOST"] } else { "localhost" }
$pgPort = if ($envVars["POSTGRES_PORT"]) { $envVars["POSTGRES_PORT"] } else { "5432" }
$pgDb   = if ($envVars["POSTGRES_DB"])   { $envVars["POSTGRES_DB"] }   else { "ndicrp_db" }
$pgUser = if ($envVars["POSTGRES_USER"]) { $envVars["POSTGRES_USER"] } else { "ndicrp_user" }
$pgPass = $envVars["POSTGRES_PASSWORD"]

if (-not $pgPass) {
    throw "POSTGRES_PASSWORD is missing in .env"
}

$pgDump = Join-Path $PgBinDir "pg_dump.exe"
$pgRestore = Join-Path $PgBinDir "pg_restore.exe"
if (-not (Test-Path $pgDump)) {
    throw "pg_dump.exe not found at $pgDump"
}

New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$dumpFile = Join-Path $BackupDir "${pgDb}_${timestamp}.dump"

$prevPgPassword = $env:PGPASSWORD
try {
    $env:PGPASSWORD = $pgPass
    & $pgDump -h $pgHost -p $pgPort -U $pgUser -Fc -f $dumpFile $pgDb
    if ($LASTEXITCODE -ne 0) {
        throw "pg_dump failed with exit code $LASTEXITCODE"
    }

    # Verify archive readability and object table of contents
    $toc = & $pgRestore --list $dumpFile
    if ($LASTEXITCODE -ne 0) {
        throw "pg_restore --list verification failed for $dumpFile"
    }
    $tableCount = ($toc | Select-String "TABLE DATA").Count
    $info = Get-Item $dumpFile
    Write-Output "Database backup created & verified: $($info.FullName) ($([Math]::Round($info.Length / 1KB, 2)) KB, $tableCount table data entries)"
}
finally {
    $env:PGPASSWORD = $prevPgPassword
}
