; Script de Inno Setup para SupraPDF Studio (v1.0.2 Verdant)
; Generador oficial de instalador profesional para Windows (100% Offline)
; Autor: Juan Cortés

#define MyAppName "SupraPDF Studio"
#define MyAppVersion "1.0.2"
#define MyAppPublisher "Juan Cortés"
#define MyAppURL "https://github.com/juacortesva/suprapdf-studio-releases"
#define MyAppExeName "SupraPDF_Studio.exe"

[Setup]
; Identificador de aplicación único para upgrades y desinstalaciones limpias
AppId={{C6B5E86E-A2E8-49A4-BD8C-8D4C868C697F}
AppName=SupraPDF Studio
AppVerName=SupraPDF Studio
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppCopyright=Copyright © 2026 Juan Cortés
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}

; Rutas de instalación por defecto
DefaultDirName={autopf}\SupraPDF Studio
DefaultGroupName=SupraPDF Studio
DisableProgramGroupPage=yes

; Activos e Iconos oficiales
SetupIconFile=..\assets\installer_setup.ico
UninstallDisplayIcon={app}\installer_setup.ico

; Parámetros de salida y compresión ultra
OutputDir=Output
OutputBaseFilename=SupraPDF_Studio_Setup_v1.0.2
Compression=lzma2/ultra64
SolidCompression=yes

; Privilegios y permisos (lowest instala sin requerir elevación si el usuario no es admin)
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesInstallIn64BitMode=x64compatible

; Estilo visual moderno Fluent y selector de idioma
WizardStyle=modern dark
ShowLanguageDialog=yes
LicenseFile=terms_es.txt

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"; LicenseFile: "terms_es.txt"
Name: "english"; MessagesFile: "compiler:Default.isl"; LicenseFile: "terms_en.txt"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"; LicenseFile: "terms_fr.txt"
Name: "portuguese"; MessagesFile: "compiler:Languages\Portuguese.isl"; LicenseFile: "terms_pt.txt"
Name: "chinesesimplified"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"; LicenseFile: "terms_zh.txt"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"; LicenseFile: "terms_ru.txt"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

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
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\icon.ico"; AppUserModelID: "juacortesva.suprapdfstudio.desktop.v102"
; Acceso directo en la carpeta del grupo
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\icon.ico"; AppUserModelID: "juacortesva.suprapdfstudio.desktop.v102"
; Acceso directo para desinstalar
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"; IconFilename: "{app}\installer_setup.ico"
; Acceso directo opcional en el Escritorio
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\icon.ico"; Tasks: desktopicon; AppUserModelID: "juacortesva.suprapdfstudio.desktop.v102"

[Registry]
Root: HKA; Subkey: "Software\Classes\Applications\SupraPDF_Studio.exe"; ValueType: string; ValueName: "FriendlyAppName"; ValueData: "SupraPDF Studio"; Flags: uninsdeletekey

[Run]
; Casilla opcional para iniciar la suite inmediatamente tras finalizar la instalación
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
