<#
.SYNOPSIS
    Restores a NDI-CRP PostgreSQL .dump backup file and verifies row counts.
.DESCRIPTION
    Supports restoring into a verification database or schema, or full restore
    into the target database using pg_restore. Reads credentials safely from .env.
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$DumpFile,
    [string]$TargetDb = "",
    [switch]$Clean,
    [string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot),
    [string]$PgBinDir = "C:\Program Files\PostgreSQL\16\bin"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $DumpFile)) {
    throw "Backup file not found: $DumpFile"
}

$envFile = Join-Path $ProjectRoot ".env"
if (-not (Test-Path $envFile)) {
    throw ".env file not found at $envFile."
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
$pgDb   = if ($TargetDb) { $TargetDb } elseif ($envVars["POSTGRES_DB"]) { $envVars["POSTGRES_DB"] } else { "ndicrp_db" }
$pgUser = if ($envVars["POSTGRES_USER"]) { $envVars["POSTGRES_USER"] } else { "ndicrp_user" }
$pgPass = $envVars["POSTGRES_PASSWORD"]

$pgRestore = Join-Path $PgBinDir "pg_restore.exe"
$psql = Join-Path $PgBinDir "psql.exe"

$prevPgPassword = $env:PGPASSWORD
try {
    $env:PGPASSWORD = $pgPass
    $argsList = @("-h", $pgHost, "-p", $pgPort, "-U", $pgUser, "--no-owner", "--no-privileges", "-d", $pgDb)
    if ($Clean) {
        $argsList += @("--clean", "--if-exists")
    }
    $argsList += $DumpFile

    & $pgRestore @argsList
    if ($LASTEXITCODE -ne 0) {
        throw "pg_restore failed with exit code $LASTEXITCODE"
    }

    Write-Output "Restore completed into database '$pgDb'. Verifying restored row counts:"
    & $psql -h $pgHost -p $pgPort -U $pgUser -d $pgDb -c "SELECT 'districts' AS tbl, COUNT(*) FROM districts UNION ALL SELECT 'municipalities', COUNT(*) FROM municipalities UNION ALL SELECT 'disaster_incidents', COUNT(*) FROM disaster_incidents UNION ALL SELECT 'environmental_measurements', COUNT(*) FROM environmental_measurements UNION ALL SELECT 'data_sources', COUNT(*) FROM data_sources;"
}
finally {
    $env:PGPASSWORD = $prevPgPassword
}
