#Requires -Version 5.1
<#
.SYNOPSIS
    Run the full local quality toolchain using the project virtual environment.
.DESCRIPTION
    This script ensures the .venv interpreter is used (avoiding any global
    `dta` shim that may point at a different Python) and runs:
      - black --check
      - ruff check
      - mypy
      - pytest
#>
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$python = [System.IO.Path]::Combine($repoRoot, '.venv', 'Scripts', 'python.exe')

if (-not (Test-Path $python)) {
    Write-Error "Virtual environment not found at $python. Run: python -m venv .venv"
    exit 1
}

Push-Location $repoRoot
try {
    Write-Host "Running quality checks with $python ..." -ForegroundColor Cyan

    & $python -m black --check src tests
    if ($LASTEXITCODE -ne 0) { throw 'black --check failed' }

    & $python -m ruff check src tests
    if ($LASTEXITCODE -ne 0) { throw 'ruff check failed' }

    & $python -m mypy src
    if ($LASTEXITCODE -ne 0) { throw 'mypy failed' }

    & $python -m pytest tests -q
    if ($LASTEXITCODE -ne 0) { throw 'pytest failed' }

    Write-Host "`nAll quality checks passed!" -ForegroundColor Green
}
catch {
    Write-Host "`nQuality check failed: $_" -ForegroundColor Red
    exit 1
}
finally {
    Pop-Location
}
