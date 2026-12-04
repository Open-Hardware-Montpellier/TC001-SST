param(
    [string]$Python = '.venv/Scripts/python.exe',
    [string]$Model = 'vosk-model-small-fr-0.22',
    [string]$Compiler = "$env:LOCALAPPDATA/Programs/Inno Setup 6/ISCC.exe"
)

$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    $Model = (Resolve-Path $Model).Path
    & $Python -m pip install -r requirements.txt PyInstaller==6.22.3
    if ($LASTEXITCODE -ne 0) { throw 'Installation des dépendances impossible.' }
    & $Python -m PyInstaller --noconfirm --clean --windowed --name TC001-SST `
        --distpath release/dist --workpath release/work --specpath release `
        --collect-all vosk --collect-all _sounddevice_data `
        --add-data "${Model}:vosk-model-small-fr-0.22" 'Interface sous-titres.pyw'
    if ($LASTEXITCODE -ne 0) { throw 'Échec de PyInstaller.' }

    $licenses = New-Item 'release/dist/TC001-SST/Licences' -ItemType Directory -Force
    Copy-Item packaging/licenses/*.txt -Destination $licenses.FullName
    $sitePackages = & $Python -c 'import sysconfig; print(sysconfig.get_path("purelib"))'
    foreach ($metadata in Get-ChildItem $sitePackages -Filter '*.dist-info' -Directory) {
        $notices = Get-ChildItem $metadata.FullName -Recurse -File |
            Where-Object { $_.Name -match '^(LICENSE|COPYING|NOTICE)' -or $_.DirectoryName -match '[\\/]licenses([\\/]|$)' }
        foreach ($notice in $notices) {
            $relative = $notice.FullName.Substring($metadata.FullName.Length + 1)
            $destination = Join-Path (Join-Path $licenses.FullName $metadata.BaseName) $relative
            New-Item (Split-Path $destination -Parent) -ItemType Directory -Force | Out-Null
            Copy-Item -LiteralPath $notice.FullName -Destination $destination
        }
    }
    $pythonLicense = & $Python -c 'import pathlib, sys; print(pathlib.Path(sys.base_prefix) / "LICENSE.txt")'
    if (Test-Path $pythonLicense) { Copy-Item $pythonLicense (Join-Path $licenses.FullName 'Python.txt') }
    Copy-Item README.md (Join-Path $licenses.FullName '..')
    & $Compiler packaging/setup.iss
    if ($LASTEXITCODE -ne 0) { throw "Échec de la création de l’installeur." }
} finally {
    Pop-Location
}
