<#
.SYNOPSIS
    Creates a timestamped ZIP snapshot backup of NDI-CRP outside the main project directory.
.DESCRIPTION
    Safely backs up source code, docs, configs (.env.example, NOT .env), processed data,
    and ML artifacts while excluding virtual environments, node_modules, and secrets.
#>
param(
    [string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot),
    [string]$BackupRoot = "C:\Users\dell\.gemini\antigravity\backups\ndi-crp",
    [string]$Label = "snapshot"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $ProjectRoot)) {
    throw "Project root not found: $ProjectRoot"
}

New-Item -ItemType Directory -Force -Path $BackupRoot | Out-Null

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$safeLabel = ($Label -replace '[^a-zA-Z0-9_-]', '_')
$zipName = "ndi-crp_${timestamp}_${safeLabel}.zip"
$zipPath = Join-Path $BackupRoot $zipName
$stagingDir = Join-Path $BackupRoot "_staging_${timestamp}"

$excludeDirs = @(".venv", "venv", "node_modules", "__pycache__", ".pytest_cache", ".git", "backups")
$excludeFiles = @(".env")

try {
    New-Item -ItemType Directory -Force -Path $stagingDir | Out-Null

    Get-ChildItem -Path $ProjectRoot -Force | ForEach-Object {
        $item = $_
        if ($item.PSIsContainer -and ($excludeDirs -contains $item.Name)) {
            return
        }
        if (-not $item.PSIsContainer -and ($excludeFiles -contains $item.Name)) {
            return
        }
        # Skip nested .env.* files except .env.example
        if (-not $item.PSIsContainer -and ($item.Name -like ".env.*" -and $item.Name -ne ".env.example")) {
            return
        }

        $dest = Join-Path $stagingDir $item.Name
        if ($item.PSIsContainer) {
            # Copy directory while filtering excluded nested directories/files
            $robocopyArgs = @(
                $item.FullName, $dest, "/E",
                "/XD", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache", "dist", ".vite",
                "/XF", ".env", ".env.local", ".env.production", "*.pyc",
                "/NFL", "/NDL", "/NJH", "/NJS", "/NC", "/NS"
            )
            & robocopy @robocopyArgs | Out-Null
            if ($LASTEXITCODE -ge 8) {
                throw "Robocopy failed for $($item.FullName) with exit code $LASTEXITCODE"
            }
        } else {
            Copy-Item -Path $item.FullName -Destination $dest -Force
        }
    }

    Compress-Archive -Path (Join-Path $stagingDir "*") -DestinationPath $zipPath -CompressionLevel Optimal -Force
    $zipInfo = Get-Item $zipPath
    Write-Output "Backup created successfully: $($zipInfo.FullName) ($([Math]::Round($zipInfo.Length / 1KB, 2)) KB)"
}
finally {
    if (Test-Path $stagingDir) {
        Remove-Item -Path $stagingDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}
