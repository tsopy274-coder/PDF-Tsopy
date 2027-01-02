; installer.iss — Inno Setup script για PDF-Tsopy 1.7.4

#define MyAppName "PDF-Tsopy"
#define MyAppVersion "1.7.4"
#define MyAppPublisher "Tsopy"
#define MyCopyright "Copyright © 2026 By Tsopy"
#define MyAppURL "https://github.com/tsopy274-coder/PDF-Tsopy"
#define MyAppExeName "PDF-Tsopy.exe"

#define MySourceDir     "E:\web\Qnap-PDF\PDF-Qnap-264-1.7.4\dist\PDF-Tsopy"
#define MyIconFile      "E:\web\Qnap-PDF\PDF-Qnap-264-1.7.4\assets\logo\PDF-by-tsopy.ico"
#define MyLicenseFile   "E:\web\Qnap-PDF\PDF-Qnap-264-1.7.4\LICENSE.txt"
#define MyReadmeFile    "E:\web\Qnap-PDF\PDF-Qnap-264-1.7.4\README.txt"
#define MyChangelogFile "E:\web\Qnap-PDF\PDF-Qnap-264-1.7.4\CHANGELOG.txt"
#define MyThirdPartyFile "E:\web\Qnap-PDF\PDF-Qnap-264-1.7.4\THIRD_PARTY_NOTICES.txt"

; Από 1/1/2027 ο installer ΔΕΝ ζητάει κωδικό εγκατάστασης. Μένει μόνο η ενεργοποίηση μέσα στο πρόγραμμα.

[Setup]
AppId={{B8F4E1A2-3C5D-4E6F-9A1B-2C3D4E5F6A7B}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppCopyright={#MyCopyright}
VersionInfoVersion=1.7.4.0
VersionInfoCompany={#MyAppPublisher}
VersionInfoCopyright={#MyCopyright}
VersionInfoProductName={#MyAppName}
VersionInfoDescription={#MyAppName} Setup
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=installer_output
OutputBaseFilename=PDF-Tsopy-Setup-{#MyAppVersion}
SetupIconFile={#MyIconFile}
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64compatible
ChangesAssociations=yes

WizardImageFile=E:\web\Qnap-PDF\PDF-Qnap-264-1.7.4\assets\installer\wizard_banner.bmp
WizardSmallImageFile=E:\web\Qnap-PDF\PDF-Qnap-264-1.7.4\assets\installer\wizard_header.bmp

LicenseFile={#MyLicenseFile}
InfoBeforeFile={#MyReadmeFile}
InfoAfterFile={#MyChangelogFile}

[Languages]
Name: "greek";   MessagesFile: "compiler:Languages\Greek.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "french";  MessagesFile: "compiler:Languages\French.isl"
Name: "german";  MessagesFile: "compiler:Languages\German.isl"
Name: "italian"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[CustomMessages]
; Ελληνικά
greek.DesktopIcon=Δημιουργία εικονιδίου στην Επιφάνεια Εργασίας
greek.StartMenuIcon=Δημιουργία συντόμευσης στο Μενού Έναρξη
greek.ExtraIconsGroup=Επιπλέον εικονίδια:
greek.LaunchApp=Άνοιγμα του PDF-Tsopy τώρα

; Αγγλικά
english.DesktopIcon=Create a desktop icon
english.StartMenuIcon=Create a Start Menu shortcut
english.ExtraIconsGroup=Additional icons:
english.LaunchApp=Launch PDF-Tsopy now

; Γαλλικά
french.DesktopIcon=Créer une icône sur le Bureau
french.StartMenuIcon=Créer un raccourci dans le menu Démarrer
french.ExtraIconsGroup=Icônes supplémentaires :
french.LaunchApp=Lancer PDF-Tsopy maintenant

; Γερμανικά
german.DesktopIcon=Desktopsymbol erstellen
german.StartMenuIcon=Verknüpfung im Startmenü erstellen
german.ExtraIconsGroup=Zusätzliche Symbole:
german.LaunchApp=PDF-Tsopy jetzt starten

; Ιταλικά
italian.DesktopIcon=Crea un'icona sul desktop
italian.StartMenuIcon=Crea un collegamento nel menu Start
italian.ExtraIconsGroup=Icone aggiuntive:
italian.LaunchApp=Avvia PDF-Tsopy adesso

; Ισπανικά
spanish.DesktopIcon=Crear un icono en el escritorio
spanish.StartMenuIcon=Crear un acceso directo en el menú Inicio
spanish.ExtraIconsGroup=Iconos adicionales:
spanish.LaunchApp=Abrir PDF-Tsopy ahora

[Tasks]
Name: "desktopicon"; Description: "{cm:DesktopIcon}"; GroupDescription: "{cm:ExtraIconsGroup}"
Name: "startmenuicon"; Description: "{cm:StartMenuIcon}"; GroupDescription: "{cm:ExtraIconsGroup}"

[Files]
Source: "{#MySourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; Η άδεια GPL και οι σημειώσεις συνοδεύουν το πρόγραμμα
Source: "{#MyLicenseFile}";    DestDir: "{app}"; DestName: "LICENSE.txt";   Flags: ignoreversion
Source: "{#MyReadmeFile}";     DestDir: "{app}"; DestName: "README.txt";    Flags: ignoreversion
Source: "{#MyChangelogFile}";  DestDir: "{app}"; DestName: "CHANGELOG.txt"; Flags: ignoreversion
Source: "{#MyThirdPartyFile}"; DestDir: "{app}"; DestName: "THIRD_PARTY_NOTICES.txt"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: startmenuicon
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchApp}"; Flags: nowait postinstall skipifsilent

[Code]
var
  TasksDefaultsInitialized: Boolean;

procedure CurPageChanged(CurPageID: Integer);
begin
  if (CurPageID = wpSelectTasks) and not TasksDefaultsInitialized then
  begin
    TasksDefaultsInitialized := True;
    if WizardForm.TasksList.Items.Count > 0 then
      WizardForm.TasksList.Checked[0] := True;
    if WizardForm.TasksList.Items.Count > 1 then
      WizardForm.TasksList.Checked[1] := True;
  end;
end;
