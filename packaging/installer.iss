[Setup]
AppId=com.santiagoflores97.paperwork
AppName=Paperwork
AppVersion=0.3.0
AppPublisher=Santiago Flores (el sujeto)
#ifdef VerifiedPublisher
SignTool=publisher
SignedUninstaller=yes
#endif
AppPublisherURL=https://github.com/santiagoflores97/tools
DefaultDirName={localappdata}\Programs\Paperwork
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
DisableDirPage=yes
WizardStyle=modern
SetupIconFile=..\build\paperwork.ico
UninstallDisplayIcon={app}\Paperwork.exe
OutputDir=..
OutputBaseFilename=Paperwork-Windows-x64-Setup
Compression=lzma2/fast
SolidCompression=yes
CloseApplications=yes

[Files]
Source: "..\dist\Paperwork\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Paperwork"; Filename: "{app}\Paperwork.exe"

[Run]
Filename: "{app}\Paperwork.exe"; Description: "Open Paperwork"; Flags: nowait postinstall skipifsilent
