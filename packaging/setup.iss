[Setup]
AppId=Open-Hardware-Montpellier.TC001-SST
AppName=TC001-SST
AppVersion=1.0.0
AppPublisher=Open Hardware Montpellier
DefaultDirName={localappdata}\Programs\TC001-SST
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
OutputDir=..\release
OutputBaseFilename=TC001-SST-Setup-x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\TC001-SST.exe

[Languages]
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"

[Files]
Source: "..\release\dist\TC001-SST\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\TC001-SST"; Filename: "{app}\TC001-SST.exe"

[Run]
Filename: "{app}\TC001-SST.exe"; Description: "Ouvrir TC001-SST"; Flags: nowait postinstall skipifsilent
