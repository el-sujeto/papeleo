[Setup]
AppId=com.santiagoflores97.paperwork
AppName=Papeleo
AppVersion=0.4.0
AppPublisher=Santiago Flores (el sujeto)
#ifdef VerifiedPublisher
SignTool=publisher
SignedUninstaller=yes
#endif
AppPublisherURL=https://github.com/santiagoflores97/papeleo
DefaultDirName={localappdata}\Programs\Papeleo
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
DisableDirPage=yes
WizardStyle=modern
SetupIconFile=..\build\papeleo.ico
UninstallDisplayIcon={app}\Papeleo.exe
OutputDir=..
OutputBaseFilename=Papeleo-Windows-x64-Setup
Compression=lzma2/fast
SolidCompression=yes
CloseApplications=yes

[Files]
Source: "..\dist\Papeleo\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Papeleo"; Filename: "{app}\Papeleo.exe"

[Run]
Filename: "{app}\Papeleo.exe"; Description: "Open Papeleo"; Flags: nowait postinstall skipifsilent
