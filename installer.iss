; installer.iss — Inno Setup script για PDF-Tsopy 1.7.2

#define MyAppName "PDF-Tsopy"
#define MyAppVersion "1.7.2"
#define MyAppPublisher "Tsopy"
#define MyCopyright "Copyright © 2026 By Tsopy"
#define MyAppURL "https://github.com/tsopy274-coder/PDF-Tsopy"
#define MyAppExeName "PDF-Tsopy.exe"

#define MySourceDir     "E:\web\Qnap-PDF\PDF-Qnap-264-1.7.2\dist\PDF-Tsopy"
#define MyIconFile      "E:\web\Qnap-PDF\PDF-Qnap-264-1.7.2\assets\logo\PDF-by-tsopy.ico"
#define MyLicenseFile   "E:\web\Qnap-PDF\PDF-Qnap-264-1.7.2\LICENSE.txt"
#define MyReadmeFile    "E:\web\Qnap-PDF\PDF-Qnap-264-1.7.2\README.txt"
#define MyChangelogFile "E:\web\Qnap-PDF\PDF-Qnap-264-1.7.2\CHANGELOG.txt"
#define MyThirdPartyFile "E:\web\Qnap-PDF\PDF-Qnap-264-1.7.2\THIRD_PARTY_NOTICES.txt"

; Ο κωδικός εγκατάστασης ΔΕΝ γράφεται εδώ (το installer.iss ανεβαίνει στο GitHub).
; Φτιάξε τοπικά το installer_secret.iss (δες installer_secret.iss.example).
#include "installer_secret.iss"

[Setup]
AppId={{B8F4E1A2-3C5D-4E6F-9A1B-2C3D4E5F6A7B}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppCopyright={#MyCopyright}
VersionInfoVersion=1.7.2.0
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
Password={#MyInstallPassword}

WizardImageFile=E:\web\Qnap-PDF\PDF-Qnap-264-1.7.2\assets\installer\wizard_banner.bmp
WizardSmallImageFile=E:\web\Qnap-PDF\PDF-Qnap-264-1.7.2\assets\installer\wizard_header.bmp

LicenseFile={#MyLicenseFile}
InfoBeforeFile={#MyReadmeFile}
InfoAfterFile={#MyChangelogFile}

[Languages]
Name: "greek";   MessagesFile: "compiler:Languages\Greek.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "french";  MessagesFile: "compiler:Languages\French.isl"
Name: "german";  MessagesFile: "compiler:Languages\German.isl"

[CustomMessages]
; Ελληνικά
greek.DesktopIcon=Δημιουργία εικονιδίου στην Επιφάνεια Εργασίας
greek.StartMenuIcon=Δημιουργία συντόμευσης στο Μενού Έναρξη
greek.ExtraIconsGroup=Επιπλέον εικονίδια:
greek.LaunchApp=Άνοιγμα του PDF-Tsopy τώρα
greek.ShowPassword=Εμφάνιση κωδικού

; Αγγλικά
english.DesktopIcon=Create a desktop icon
english.StartMenuIcon=Create a Start Menu shortcut
english.ExtraIconsGroup=Additional icons:
english.LaunchApp=Launch PDF-Tsopy now
english.ShowPassword=Show password

; Γαλλικά
french.DesktopIcon=Créer une icône sur le Bureau
french.StartMenuIcon=Créer un raccourci dans le menu Démarrer
french.ExtraIconsGroup=Icônes supplémentaires :
french.LaunchApp=Lancer PDF-Tsopy maintenant
french.ShowPassword=Afficher le mot de passe

; Γερμανικά
german.DesktopIcon=Desktopsymbol erstellen
german.StartMenuIcon=Verknüpfung im Startmenü erstellen
german.ExtraIconsGroup=Zusätzliche Symbole:
german.LaunchApp=PDF-Tsopy jetzt starten
german.ShowPassword=Passwort anzeigen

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
  ShowPasswordCheckBox: TNewCheckBox;
  TasksDefaultsInitialized: Boolean;

const
  EM_SETPASSWORDCHAR = $00CC;

procedure ShowPasswordCheckBoxClick(Sender: TObject);
begin
  if ShowPasswordCheckBox.Checked then
    SendMessage(WizardForm.PasswordEdit.Handle, EM_SETPASSWORDCHAR, 0, 0)
  else
    SendMessage(WizardForm.PasswordEdit.Handle, EM_SETPASSWORDCHAR, Ord('*'), 0);
  WizardForm.PasswordEdit.Invalidate();
end;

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

procedure InitializeWizard();
begin
  ShowPasswordCheckBox := TNewCheckBox.Create(WizardForm);
  ShowPasswordCheckBox.Parent := WizardForm.PasswordPage;
  ShowPasswordCheckBox.Left := WizardForm.PasswordEdit.Left;
  ShowPasswordCheckBox.Top := WizardForm.PasswordEdit.Top + WizardForm.PasswordEdit.Height + 12;
  ShowPasswordCheckBox.Width := WizardForm.PasswordEdit.Width;
  ShowPasswordCheckBox.Height := 17;
  ShowPasswordCheckBox.Caption := ExpandConstant('{cm:ShowPassword}');
  ShowPasswordCheckBox.Checked := False;
  ShowPasswordCheckBox.OnClick := @ShowPasswordCheckBoxClick;
end;
