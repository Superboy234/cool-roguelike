param([string]$Python = "$PSScriptRoot\..\.venv\Scripts\python.exe")

$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Push-Location $projectRoot
try {
    & $Python -m PyInstaller --noconfirm --clean --onefile --console --name CoolRoguelike --distpath artifacts/windows --workpath artifacts/build --specpath artifacts/build windows_entry.py
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller build failed.' }
    $outputDir = Join-Path $projectRoot 'artifacts/windows'
    $executable = Join-Path $outputDir 'CoolRoguelike.exe'
    $archive = Join-Path $outputDir 'cool-roguelike-windows-x64.zip'
    Compress-Archive -LiteralPath $executable, (Join-Path $projectRoot 'docs/WINDOWS_README.txt') -DestinationPath $archive -Force
    $checksums = foreach ($file in @($executable, $archive)) {
        $hash = Get-FileHash -LiteralPath $file -Algorithm SHA256
        "$($hash.Hash.ToLowerInvariant())  $([IO.Path]::GetFileName($file))"
    }
    $checksums | Set-Content -LiteralPath (Join-Path $outputDir 'SHA256SUMS.txt') -Encoding ascii
    Write-Output "Built $executable"
    Write-Output "Packaged $archive"
} finally {
    Pop-Location
}
