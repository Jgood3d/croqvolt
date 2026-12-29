; Installateur Windows de Croq'Volt (Inno Setup 6.3 ou plus récent).
; Compiler d'abord avec PyInstaller (dist\CroqVolt), puis : iscc /DAppVersion=1.0.0 packaging\windows\setup.iss
; build.bat et .github/workflows/version.yml le font. Chemins relatifs au dossier de ce script.
#ifndef AppVersion
  #error Version absente : iscc /DAppVersion=1.0.0 packaging\windows\setup.iss
#endif

[Setup]
; Ne jamais changer AppId : c'est lui qui fait qu'une nouvelle version remplace l'ancienne.
AppId={{8E4C2B7A-5D13-4F69-9A0E-C1B27F64D3A8}
AppName=Croq'Volt
AppVersion={#AppVersion}
AppVerName=Croq'Volt {#AppVersion}
AppPublisher=Julien (Jgood3d)
AppPublisherURL=https://github.com/Jgood3d/croqvolt
AppSupportURL=https://github.com/Jgood3d/croqvolt/issues
AppUpdatesURL=https://github.com/Jgood3d/croqvolt/releases
VersionInfoVersion={#AppVersion}
; Installation pour l'utilisateur courant : pas besoin des droits administrateur.
PrivilegesRequired=lowest
DefaultDirName={autopf}\CroqVolt
DisableDirPage=no
DisableProgramGroupPage=yes
InfoBeforeFile=avertissement.txt
SetupIconFile=..\..\plan_elec\ressources\croqvolt.ico
UninstallDisplayIcon={app}\CroqVolt.exe
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Windows 10 1809 : minimum demandé par Qt 6.
MinVersion=10.0.17763
OutputDir=..\..\dist
OutputBaseFilename=CroqVolt_Setup-{#AppVersion}-Windows
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
; Mise à jour : ne pas mélanger les bibliothèques de deux versions.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\..\dist\CroqVolt\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Croq'Volt"; Filename: "{app}\CroqVolt.exe"
Name: "{autodesktop}\Croq'Volt"; Filename: "{app}\CroqVolt.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\CroqVolt.exe"; Description: "{cm:LaunchProgram,Croq'Volt}"; Flags: nowait postinstall skipifsilent
