$ErrorActionPreference = 'Stop'
foreach ($line in Get-Content -LiteralPath (Join-Path $PSScriptRoot 'SHA256SUMS.txt')) {
    if ($line -notmatch '^([0-9a-f]{64})  (Junfei-[A-Za-z0-9-]+\.zip)$') { throw 'Invalid checksum entry' }
    $expected = $Matches[1]; $name = $Matches[2]
    $actual = (Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $PSScriptRoot $name)).Hash.ToLowerInvariant()
    if ($actual -ne $expected) { throw ('Checksum mismatch: ' + $name) }
    Write-Host ('OK ' + $name)
}
Write-Host 'All downloads verified. Extract all five ZIPs into the same NEW folder before Setup.cmd.'
