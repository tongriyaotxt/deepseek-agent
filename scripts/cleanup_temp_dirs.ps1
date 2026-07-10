#Requires -Version 5.1
<#
.SYNOPSIS
    Remove temporary directories created by DTA-Bench or the agent.
.DESCRIPTION
    Scans $env:TEMP and the project .deepdesk/temp directory for folders
    matching the dta_* prefix and removes them. Errors are suppressed so
    the script can continue when files are locked.
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param()

$prefixes = @('dta_*', 'tmp*')
$projectTemp = [System.IO.Path]::Combine($PSScriptRoot, '..', '.deepdesk', 'temp')
$locations = @($env:TEMP, $projectTemp) | Where-Object { $_ -and (Test-Path $_) }

$removed = 0
$failed = 0

foreach ($location in $locations) {
    $resolved = Resolve-Path -Path $location -ErrorAction SilentlyContinue
    if (-not $resolved) { continue }

    foreach ($prefix in $prefixes) {
        $pattern = Join-Path $resolved $prefix
        Get-ChildItem -Path $pattern -Directory -ErrorAction SilentlyContinue | ForEach-Object {
            try {
                if ($PSCmdlet.ShouldProcess($_.FullName, 'Remove directory')) {
                    Remove-Item -Path $_.FullName -Recurse -Force -ErrorAction Stop
                    Write-Host "Removed: $($_.FullName)"
                    $removed++
                }
            }
            catch {
                Write-Warning "Failed to remove $($_.FullName): $_"
                $failed++
            }
        }
    }
}

Write-Host "Cleanup complete. Removed $removed directory(s); failed $failed."
