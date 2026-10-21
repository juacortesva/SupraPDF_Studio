; Script de Inno Setup para PrivatePDF Pro (v0.9.1)
; Generador oficial de instalador profesional para Windows (100% Offline)
; Autor: Juan Cortés

#define MyAppName "PrivatePDF Pro"
#define MyAppVersion "0.9.1"
#define MyAppPublisher "Juan Cortés"
#define MyAppURL "https://github.com/juacortesva/pdf-suite"
#define MyAppExeName "PrivatePDF_Pro.exe"

[Setup]
; Identificador de aplicación único para upgrades y desinstalaciones limpias
AppId={{C6B5E86E-A2E8-49A4-BD8C-8D4C868C697F}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}

; Rutas de instalación por defecto
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes

; Activos e Iconos oficiales
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\icon.ico

; Parámetros de salida y compresión ultra
OutputDir=Output
OutputBaseFilename=PrivatePDF_Pro_Setup_v0.9.1
Compression=lzma2/ultra64
SolidCompression=yes

; Privilegios y permisos (lowest instala sin requerir elevación si el usuario no es admin)
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesInstallIn64BitMode=x64compatible

; Estilo visual moderno Fluent
WizardStyle=modern

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Archivos empaquetados de la distribución compilada por PyInstaller
Source: "..\dist\PrivatePDF_Pro\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; Icono de la aplicación para el desinstalador y accesos directos
Source: "..\assets\icon.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
; Acceso directo en el Menú Inicio
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\icon.ico"
; Acceso directo para desinstalar
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
; Acceso directo opcional en el Escritorio
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\icon.ico"; Tasks: desktopicon

[Run]
; Casilla opcional para iniciar la suite inmediatamente tras finalizar la instalación
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
