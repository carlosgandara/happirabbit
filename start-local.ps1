$ErrorActionPreference = 'Stop'
$dir = Join-Path $env:LOCALAPPDATA 'HappiRabbit'
$python = Join-Path $dir 'runtime\Scripts\python.exe'
Set-Location -LiteralPath $PSScriptRoot
if (Get-NetTCPConnection -LocalPort 5250 -State Listen -ErrorAction SilentlyContinue) {
    throw 'Port 5250 is already in use.'
}
try {
    $env:LOCAL_SETUP_PASSWORD = (Import-Clixml -LiteralPath "$dir\postgres18-local.xml").GetNetworkCredential().Password
    & $python -B -m scripts.local_tables
    if ($LASTEXITCODE) { throw 'Local table setup failed. Startup stopped.' }
} finally {
    Remove-Item Env:LOCAL_SETUP_PASSWORD -ErrorAction SilentlyContinue
}
$env:AUTO_CREATE_TABLES='0'
$cred=Import-Clixml -LiteralPath "$dir\local-app.xml"
$env:PGPASSWORD=$cred.GetNetworkCredential().Password
$env:DATABASE_URL='postgresql://happirabbit_local_app@127.0.0.1:5432/happirabbit_local'
$env:REQUIRE_EXISTING_DATABASE='1'
$env:INITIALIZE_DATABASE='0'
$env:REMINDER_WORKER='0'
$env:BASE_URL='http://127.0.0.1:5250'
$env:PORT='5250'
$env:COOKIE_SECURE='0'

try { & $python -B app.py } finally { Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue }
