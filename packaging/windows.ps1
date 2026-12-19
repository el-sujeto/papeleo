param([switch]$Signed)
$ErrorActionPreference = 'Stop'
$compiler = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
$flags = @()
$thumbprint = $env:PAPERWORK_WINDOWS_THUMBPRINT
function Assert-Publisher($path) {
    $signature = Get-AuthenticodeSignature -FilePath $path
    if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Thumbprint -ne $thumbprint -or !$signature.TimeStamperCertificate) {
        throw "Unexpected publisher or missing timestamp on $path"
    }
}
$publisher = python -c "import tomllib; print(tomllib.load(open('pyproject.toml','rb'))['project']['authors'][0]['name'])"
foreach ($exe in @('Papeleo.exe', 'papeleo-cli.exe')) {
    if ((Get-Item "dist\Papeleo\$exe").VersionInfo.CompanyName -ne $publisher) {
        throw "Missing developer name on $exe"
    }
}
if ($Signed) {
    if ($thumbprint -notmatch '^[a-fA-F0-9]{40}$') { throw 'Set PAPERWORK_WINDOWS_THUMBPRINT to your certificate thumbprint' }
    $stamp = 'http://timestamp.digicert.com'
    foreach ($binary in @('Papeleo.exe', 'papeleo-cli.exe')) {
        $path = "dist\Papeleo\$binary"
        signtool.exe sign /sha1 $thumbprint /fd SHA256 /tr $stamp /td SHA256 $path
        if ($LASTEXITCODE) { throw "Signing failed on $path" }
        Assert-Publisher $path
    }
    # Inno substitutes the quoted target filename for $f on both setup and uninstall.
    $flags += '/DVerifiedPublisher'
    $flags += "/Spublisher=signtool.exe sign /sha1 $thumbprint /fd SHA256 /tr $stamp /td SHA256 `$f"
}
python -m zipfile -c Papeleo-Windows-x64.zip dist/Papeleo
if ($LASTEXITCODE) { throw 'ZIP failed' }
& $compiler @flags packaging\installer.iss
if ($LASTEXITCODE) { throw 'Inno Setup failed' }
$setup = '.\Papeleo-Windows-x64-Setup.exe'
if ($Signed) { Assert-Publisher $setup }
$process = Start-Process $setup -ArgumentList '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /TASKS=desktopicon' -PassThru -Wait
if ($process.ExitCode) { throw 'Installation failed' }
$install = "$env:LOCALAPPDATA\Programs\Papeleo"
if (!(Test-Path "$install\Papeleo.exe")) { throw 'Missing application' }
if ($Signed) {
    foreach ($binary in @('Papeleo.exe', 'papeleo-cli.exe', 'unins000.exe')) {
        Assert-Publisher "$install\$binary"
    }
}
$links = @(
    (Join-Path ([Environment]::GetFolderPath('Programs')) 'Papeleo.lnk'),
    (Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) 'Papeleo.lnk')
)
$shell = New-Object -ComObject WScript.Shell
foreach ($link in $links) {
    if (!(Test-Path $link) -or $shell.CreateShortcut($link).TargetPath -ne "$install\Papeleo.exe") {
        throw "Invalid shortcut $link"
    }
}
python packaging/check.py "$install\Papeleo.exe"
if ($LASTEXITCODE) { throw 'Installed desktop tests failed' }
python packaging/check_console.py "$install\papeleo-cli.exe"
if ($LASTEXITCODE) { throw 'Installed console tests failed' }
$remove = Start-Process "$install\unins000.exe" -ArgumentList '/VERYSILENT /NORESTART' -PassThru -Wait
if ($remove.ExitCode) { throw 'Uninstall failed' }
foreach ($link in $links) { if (Test-Path $link) { throw "Shortcut left behind at $link" } }
