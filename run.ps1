$ErrorActionPreference = "Stop"
$projectRoot = $PSScriptRoot
$env:PYTHONPATH = Join-Path $projectRoot "src"

Push-Location $projectRoot
try {
    & python -m bond_engine.cli "examples\sample_bonds.json"
    if ($LASTEXITCODE -ne 0) {
        throw "Bond pricing sample failed with exit code $LASTEXITCODE"
    }
}
finally {
    Pop-Location
}
