[CmdletBinding()]
param(
    [ValidateSet('Setup', 'Start', 'Stop', 'Etl', 'Test', 'Parquet')]
    [string]$Action = 'Setup',
    [string]$Source,
    [string]$Runtime,
    [string]$Python,
    [int]$Port = 0,
    [switch]$NoBrowser,
    [switch]$Demo
)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

if ($Demo) { $env:ABO_DEMO = "1" }
if ($Source) { $env:ABO_SOURCE = $Source }
if ($Runtime) { $env:ABO_RUNTIME = $Runtime }
if ($Port) { $env:ABO_PORT = [string]$Port }

$venvPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$pythonCommand = Get-Command python.exe -ErrorAction SilentlyContinue
$pyCommand = Get-Command py.exe -ErrorAction SilentlyContinue
if ($Python) {
    $pythonExe = (Resolve-Path -LiteralPath $Python).Path
    $pythonArgs = @()
} elseif (Test-Path -LiteralPath $venvPython) {
    $pythonExe = $venvPython
    $pythonArgs = @()
} elseif ($pythonCommand) {
    $pythonExe = $pythonCommand.Source
    $pythonArgs = @()
} elseif ($pyCommand) {
    $pythonExe = $pyCommand.Source
    $pythonArgs = @('-3')
} else {
    throw 'Install Python 3.11 or newer and make it available on PATH.'
}
& $pythonExe @pythonArgs -c "import sys; sys.exit(sys.version_info < (3, 11))"
if ($LASTEXITCODE) { throw 'Python 3.11 or newer is required.' }

if ($Action -in 'Setup','Start','Etl','Test','Parquet') {
    & $pythonExe @pythonArgs -c "import fastapi, uvicorn, pydantic, httpx, pytest, pyarrow, sklearn, reportlab, openpyxl" 2>$null
    if ($LASTEXITCODE) {
        if ($Python) { throw 'The environment selected with -Python must already contain the project dependencies.' }
        if (-not (Test-Path -LiteralPath $venvPython)) {
            & $pythonExe @pythonArgs -m venv .venv
            if ($LASTEXITCODE) { throw 'Python could not create the project environment.' }
        }
        & $venvPython -m pip install --disable-pip-version-check --retries 2 -r requirements.lock
        if ($LASTEXITCODE) { throw 'Dependency installation failed. Check access to Python packages and rerun setup.' }
        $pythonExe = $venvPython
        $pythonArgs = @()
    }
}

if ($Action -in 'Setup','Start','Test') {
    $node = Get-Command node.exe -ErrorAction SilentlyContinue
    if (-not $node -and $Action -ne 'Test' -and (Test-Path -LiteralPath 'frontend\dist\index.html')) {
        Write-Host 'Using bundled frontend assets (Node.js is optional for launch).'
    } elseif (-not $node) { throw 'Install Node.js 18 or newer and make it available on PATH.' } else {
    & $node.Source -e "process.exit(Number(process.versions.node.split('.')[0]) < 18 ? 1 : 0)"
    if ($LASTEXITCODE) { throw 'Node.js 18 or newer is required.' }
    $npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if (-not $npm) { throw 'npm is required to prepare the frontend.' }
    & $npm.Source --prefix frontend run build
    if ($LASTEXITCODE) { throw 'The frontend build failed.' }
    }
}

$command = $Action.ToLowerInvariant()
$arguments = @('-m', 'scripts.operate', $command)
if ($NoBrowser -and $Action -in 'Setup','Start') { $arguments += '--no-browser' }
& $pythonExe @pythonArgs @arguments
exit $LASTEXITCODE
