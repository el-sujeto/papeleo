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
foreach ($exe in @('Paperwork.exe', 'paperwork-cli.exe')) {
    if ((Get-Item "dist\Paperwork\$exe").VersionInfo.CompanyName -ne $publisher) {
        throw "Missing developer name on $exe"
    }
}
if ($Signed) {
    if ($thumbprint -notmatch '^[a-fA-F0-9]{40}$') { throw 'Set PAPERWORK_WINDOWS_THUMBPRINT to your certificate thumbprint' }
    $stamp = 'http://timestamp.digicert.com'
    foreach ($binary in @('Paperwork.exe', 'paperwork-cli.exe')) {
        $path = "dist\Paperwork\$binary"
        signtool.exe sign /sha1 $thumbprint /fd SHA256 /tr $stamp /td SHA256 $path
        if ($LASTEXITCODE) { throw "Signing failed on $path" }
        Assert-Publisher $path
    }
    # Inno substitutes the quoted target filename for $f on both setup and uninstall.
    $flags += '/DVerifiedPublisher'
    $flags += "/Spublisher=signtool.exe sign /sha1 $thumbprint /fd SHA256 /tr $stamp /td SHA256 `$f"
}
python -m zipfile -c Paperwork-Windows-x64.zip dist/Paperwork
if ($LASTEXITCODE) { throw 'ZIP failed' }
& $compiler @flags packaging\installer.iss
if ($LASTEXITCODE) { throw 'Inno Setup failed' }
$setup = '.\Paperwork-Windows-x64-Setup.exe'
if ($Signed) { Assert-Publisher $setup }
$process = Start-Process $setup -ArgumentList '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART' -PassThru -Wait
if ($process.ExitCode) { throw 'Installation failed' }
$install = "$env:LOCALAPPDATA\Programs\Paperwork"
if (!(Test-Path "$install\Paperwork.exe")) { throw 'Missing application' }
if ($Signed) {
    foreach ($binary in @('Paperwork.exe', 'paperwork-cli.exe', 'unins000.exe')) {
        Assert-Publisher "$install\$binary"
    }
}
python packaging/check_console.py "$install\paperwork-cli.exe"
if ($LASTEXITCODE) { throw 'Installed console tests failed' }
$remove = Start-Process "$install\unins000.exe" -ArgumentList '/VERYSILENT /NORESTART' -PassThru -Wait
if ($remove.ExitCode) { throw 'Uninstall failed' }
