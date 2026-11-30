$ErrorActionPreference = "Stop"

$apiDirectory = Join-Path $PSScriptRoot "apps\api"
$venvPython = Join-Path $apiDirectory ".venv\Scripts\python.exe"
$requirements = Join-Path $apiDirectory "requirements-dev.txt"
$pythonLauncher = Get-Command py -ErrorAction SilentlyContinue
$pythonCommand = Get-Command python -ErrorAction SilentlyContinue
$pythonVersion = $null

if ($pythonLauncher) {
    $launcherVersions = (& $pythonLauncher.Source --list 2>$null) -join "`n"
    foreach ($candidate in @("3.12", "3.11")) {
        if ($launcherVersions -match "(?m)-V:$([regex]::Escape($candidate))(?:\s|$)") {
            $pythonVersion = $candidate
            break
        }
    }
}

if (-not $pythonVersion -and $pythonCommand) {
    & $pythonCommand.Source -c "import sys; raise SystemExit(0 if sys.version_info[:2] in ((3, 11), (3, 12)) else 1)" 2>$null
    if ($LASTEXITCODE -ne 0) {
        throw "Python 3.12 or 3.11 is required. Install one of these versions and run this script again."
    }
    $pythonVersion = & $pythonCommand.Source -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
}

if (-not $pythonVersion) {
    throw "Python 3.12 or 3.11 is required. Install one of these versions and run this script again."
}

$venvPath = Join-Path $apiDirectory ".venv"
if ($pythonLauncher) {
    & $pythonLauncher.Source "-$pythonVersion" -m venv $venvPath
}
else {
    & $pythonCommand.Source -m venv $venvPath
}
if ($LASTEXITCODE -ne 0) {
    throw "Failed to create the Python virtual environment."
}

& $venvPython -m pip install -r $requirements
if ($LASTEXITCODE -ne 0) {
    throw "Failed to install API dependencies."
}

Write-Host "API environment is ready at apps\api\.venv (Python $pythonVersion)"
