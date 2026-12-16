[CmdletBinding()]
param(
    [string]$Source,
    [string]$Runtime,
    [string]$Python,
    [int]$Port,
    [switch]$NoBrowser,
    [switch]$Demo
)
& "$PSScriptRoot\SETUP.ps1" -Action Setup @PSBoundParameters
exit $LASTEXITCODE
