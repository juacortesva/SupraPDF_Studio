; Script de Inno Setup para SupraPDF Studio (v1.1.2 Onyx)
; Generador oficial de instalador profesional para Windows (100% Offline)
; Autor: Juan David Cortés Vaca

#define MyAppName "SupraPDF Studio"
#define MyAppVersion "1.1.2"
#define MyAppYear "2026"
#define MyAppCodename "Onyx"
#define MyAppPublisher "Juan David Cortés Vaca"
#define MyAppURL "https://github.com/juacortesva/suprapdf-studio-releases"
#define MyAppSupportURL "https://github.com/juacortesva/suprapdf-studio-releases"
#define MyAppUpdatesURL "https://github.com/juacortesva/suprapdf-studio-releases"
#define MyAppFeedbackURL "https://github.com/juacortesva/suprapdf-studio-releases/issues"
#define MyAppExeName "SupraPDF_Studio.exe"
#define GA4MeasurementId "G-CZQPY904NN"
#define GA4ApiSecret "OnyxInstall2026"

[Setup]
; Identificador de aplicación único para upgrades y desinstalaciones limpias
AppId={{C6B5E86E-A2E8-49A4-BD8C-8D4C868C697F}
AppName={#MyAppName}
AppVerName={#MyAppName} v{#MyAppVersion} ({#MyAppYear})
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppCopyright=Copyright (c) {#MyAppYear} {#MyAppPublisher}. Licensed under GNU AGPL-3.0.
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppSupportURL}
AppUpdatesURL={#MyAppUpdatesURL}

; Rutas de instalación por defecto
DefaultDirName={autopf}\SupraPDF Studio
DefaultGroupName=SupraPDF Studio
DisableProgramGroupPage=yes

; Activos e Iconos oficiales
SetupIconFile=..\assets\installer_setup.ico
UninstallDisplayIcon={app}\installer_setup.ico

; Parámetros de salida y compresión ultra
OutputDir=Output
OutputBaseFilename=SupraPDF_Studio_Setup_v1.1.2_Onyx
Compression=lzma2/ultra64
SolidCompression=yes

; Privilegios y permisos (lowest instala sin requerir elevación si el usuario no es admin)
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesInstallIn64BitMode=x64compatible
ChangesAssociations=yes

; Estilo visual moderno Fluent y selector de idioma
WizardStyle=modern dark
ShowLanguageDialog=yes
LicenseFile=..\docs\legal\LICENSE_es.txt

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"; LicenseFile: "..\docs\legal\LICENSE_es.txt"
Name: "english"; MessagesFile: "compiler:Default.isl"; LicenseFile: "..\docs\legal\LICENSE_en.txt"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"; LicenseFile: "..\docs\legal\LICENSE_fr.txt"
Name: "portuguese"; MessagesFile: "compiler:Languages\Portuguese.isl"; LicenseFile: "..\docs\legal\LICENSE_pt.txt"
Name: "chinesesimplified"; MessagesFile: "ChineseSimplified.isl"; LicenseFile: "..\docs\legal\LICENSE_zh.txt"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"; LicenseFile: "..\docs\legal\LICENSE_ru.txt"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "associate_pdf"; Description: "Asociar archivos PDF con SupraPDF Studio"; Flags: unchecked

[Files]
; Archivos empaquetados de la distribución compilada por PyInstaller
Source: "..\dist\SupraPDF_Studio\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; Iconos de la aplicación y del instalador/desinstalador
Source: "..\assets\icon.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\assets\installer_setup.ico"; DestDir: "{app}"; Flags: ignoreversion
; Iconos individuales para tareas JumpList nativas
Source: "..\assets\icons\*"; DestDir: "{app}\assets\icons"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
; Acceso directo en el Menú Inicio (Programas)
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\icon.ico"; AppUserModelID: "juacortesva.suprapdfstudio.desktop.v110"
; Acceso directo en la carpeta del grupo
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\icon.ico"; AppUserModelID: "juacortesva.suprapdfstudio.desktop.v110"
; Acceso directo para desinstalar
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"; IconFilename: "{app}\installer_setup.ico"
; Acceso directo opcional en el Escritorio
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\icon.ico"; Tasks: desktopicon; AppUserModelID: "juacortesva.suprapdfstudio.desktop.v110"

[Registry]
Root: HKA; Subkey: "Software\Classes\Applications\SupraPDF_Studio.exe"; ValueType: string; ValueName: "FriendlyAppName"; ValueData: "SupraPDF Studio"; Flags: uninsdeletekey

; Asociación de archivos .pdf y soporte «Abrir con»
Root: HKA; Subkey: "Software\Classes\.pdf\OpenWithProgids"; ValueType: string; ValueName: "SupraPDF.AssocFile.PDF"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\SupraPDF.AssocFile.PDF"; ValueType: string; ValueName: ""; ValueData: "Documento PDF (SupraPDF Studio)"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\SupraPDF.AssocFile.PDF\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\icon.ico,0"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\SupraPDF.AssocFile.PDF\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\.pdf"; ValueType: string; ValueName: ""; ValueData: "SupraPDF.AssocFile.PDF"; Flags: uninsdeletevalue; Tasks: associate_pdf

; Menú contextual del explorador «Abrir con SupraPDF Studio»
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\SupraPDFStudio"; ValueType: string; ValueName: ""; ValueData: "Abrir con SupraPDF Studio"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\SupraPDFStudio"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\icon.ico"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\SupraPDFStudio\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Flags: uninsdeletekey

[Run]
; Casilla opcional para iniciar la suite inmediatamente tras finalizar la instalación
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[Code]
// Telemetría Anónima de Instalación Segura y No Bloqueante (ADR-023)

function GetRandomHex(const Len: Integer): string;
var
  I: Integer;
  HexDigits: string;
begin
  HexDigits := '0123456789abcdef';
  Result := '';
  for I := 1 to Len do
    Result := Result + HexDigits[Random(16) + 1];
end;

function GenerateEphemeralUUID(): string;
begin
  Result := GetRandomHex(8) + '-' + GetRandomHex(4) + '-4' + GetRandomHex(3) +
            '-a' + GetRandomHex(3) + '-' + GetRandomHex(12);
end;

procedure SendAnonymousInstallPing();
var
  WinHttpReq: Variant;
  ClientId: string;
  EndpointUrl: string;
  Payload: string;
begin
  try
    ClientId := GenerateEphemeralUUID();
    EndpointUrl := 'https://www.google-analytics.com/mp/collect?measurement_id=' +
                   '{#GA4MeasurementId}' + '&api_secret=' + '{#GA4ApiSecret}';

    Payload := '{"client_id":"' + ClientId + '",' +
               '"events":[{"name":"installer_completed",' +
               '"params":{"app_version":"{#MyAppVersion}",' +
               '"app_codename":"{#MyAppCodename}",' +
               '"os_platform":"Windows"}}]}';

    WinHttpReq := CreateOleObject('WinHttp.WinHttpRequest.5.1');
    // SetTimeouts(resolveTimeout, connectTimeout, sendTimeout, receiveTimeout) en ms: máximo 1500 ms
    WinHttpReq.SetTimeouts(500, 1500, 1500, 1500);
    // Asynchronous = True (petición HTTP asíncrona no bloqueante)
    WinHttpReq.Open('POST', EndpointUrl, True);
    WinHttpReq.SetRequestHeader('Content-Type', 'application/json');
    WinHttpReq.Send(Payload);
  except
    // Manejo estricto de fallos: Falla silenciosa con cero impacto en la experiencia de instalación
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    SendAnonymousInstallPing();
  end;
end;
