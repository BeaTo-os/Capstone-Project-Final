# Start the project PostgreSQL 16 server on port 5433.
# This is separate from Odoo. Run from any folder in PowerShell.

$bin = Join-Path $env:LOCALAPPDATA "sdrs-postgres\pgsql16\pgsql\bin"
$data = Join-Path $env:LOCALAPPDATA "sdrs-postgres\data16"
$logfile = Join-Path $env:LOCALAPPDATA "sdrs-postgres\logfile16.txt"

if (-not (Test-Path (Join-Path $data "PG_VERSION"))) {
    Write-Host "PostgreSQL data folder not found at $data"
    exit 1
}

& "$bin\pg_ctl.exe" -D $data status | Out-Null
if ($LASTEXITCODE -eq 0) {
    Write-Host "PostgreSQL 16 is already running on port 5433."
    exit 0
}

& "$bin\pg_ctl.exe" -D $data -l $logfile start
if ($LASTEXITCODE -ne 0) {
    Write-Host "Failed to start PostgreSQL. Last log lines:"
    Get-Content $logfile -Tail 20
    exit 1
}

Write-Host "PostgreSQL 16 started on port 5433."
