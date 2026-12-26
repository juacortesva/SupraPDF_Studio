# Packaging, Build & Release Distribution Architecture
## SupraPDF Studio — End-to-End Windows Release Pipeline

**Document Identifier:** `ARCH-PKG-1.1.2`  
**Version:** `v1.1.2 "Onyx"`  
**Publication Date:** December 26, 2026  
**Author / Chief Architect:** Juan David Cortés Vaca (`juacortesva`)  
**License:** `GNU AGPL-3.0-only` ([`LICENSE`](../../LICENSE), [`THIRD_PARTY_NOTICES.md`](../../THIRD_PARTY_NOTICES.md))  
**Related ADRs:** [`ADR-003`](../adr/ADR-003-inno-setup-distribution.md), [`ADR-021`](../adr/ADR-021-seleccion-tema-instalador.md), [`ADR-023`](../adr/ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md)  

---

## 1. Distribution Topology Overview

SupraPDF Studio follows a **two-repository + package-manager distribution model** designed for reproducibility, cryptographic verification (`SHA-256`), and transparent open-source licensing:

- **Source Repository (`SupraPDF_Studio` — public):** Contains application code, tests, PyInstaller spec, Inno Setup script, and localized legal documentation (`docs/legal/`).
- **Releases Repository (`suprapdf-studio-releases` — public):** Hosts official GitHub Releases, Windows installer `.exe`, portable `.zip`, and `SHA256SUMS_vX.Y.Z.txt`.
- **Official Website (`https://suprapdf.studio` — `suprapdf-studio-web`, private static Astro/Cloudflare Workers site):** Publishes localized download pages (6 languages), version history, legal notices, and WinGet install instructions.
- **Windows Package Manager (`microsoft/winget-pkgs` — `JuanCortes.SupraPDFStudio`):** Distributes official manifests verified by SHA-256 and published into Microsoft's `source2.msix` WinGet catalog.

---

## 2. End-to-End Build & Release Pipeline

```mermaid
flowchart LR
    subgraph SourceStage ["1. Source & Quality Gate (SupraPDF_Studio)"]
        Tag["Git Tag v1.1.2 on master (9f73775)\nVersion synced in core/config.py,\nversion_info.txt, setup.iss, spec, docs"]
        Tests["Automated QA Gate\nQT_QPA_PLATFORM=offscreen pytest\n(334+ passed, 0 failed)"]
    end

    subgraph BuildStage ["2. Binary Packaging (Windows x64)"]
        PyInst["PyInstaller onedir\nSupraPDF_Studio.spec + version_info.txt\nBundles core/, ui/, utils/, docs/, assets/, locales/,\nLICENSE, PRIVACY.md, THIRD_PARTY_NOTICES.md\n+ .dist-info license metadata"]
        DistDir["dist/SupraPDF_Studio/\nSupraPDF_Studio.exe (100% Offline)"]
        PortableZip["Portable Archive\nSupraPDF_Studio_v1.1.2_Onyx_Portable.zip"]
        Inno["Inno Setup 6 (iscc installer/setup.iss)\nLZMA2 Ultra64, PrivilegesRequired=lowest,\n6-language wizard using ../docs/legal/LICENSE_*.txt"]
        SetupExe["Official Windows Installer\nSupraPDF_Studio_Setup_v1.1.2_Onyx.exe"]
    end

    subgraph VerifyPublish ["3. Verification & Distribution Channels"]
        Hashes["Cryptographic Checksums\nSHA256SUMS_v1.1.2.txt"]
        GHRel["GitHub Release (Latest)\njuacortesva/suprapdf-studio-releases"]
        Web["suprapdf.studio (/descargas/)\n6-language Astro site on Cloudflare Workers"]
        WinGetPR["microsoft/winget-pkgs PR\nJuanCortes.SupraPDFStudio\n(License: AGPL-3.0, InstallerSha256)"]
        WinGetCat["WinGet Catalog (source2.msix)\nwinget install JuanCortes.SupraPDFStudio"]
    end

    Tag --> Tests --> PyInst --> DistDir
    DistDir --> PortableZip
    DistDir --> Inno --> SetupExe
    PortableZip & SetupExe --> Hashes --> GHRel
    GHRel --> Web
    GHRel --> WinGetPR --> WinGetCat
```

---

## 3. Packaging Artifacts & Compliance Checklist

### 3.1 PyInstaller Specification ([`SupraPDF_Studio.spec`](../../SupraPDF_Studio.spec))
- **Mode:** `onedir` (`exclude_binaries=True` + `COLLECT`) with `console=False`, `upx=False`, icon `assets/icon.ico`, and PE metadata from [`version_info.txt`](../../version_info.txt).
- **Bundled Legal & Compliance Data:**
  - Root legal files: `LICENSE`, `PRIVACY.md`, `THIRD_PARTY_NOTICES.md`.
  - Localized legal notices & terms: bundled automatically inside `docs/` (`docs/legal/LICENSE_*.txt`, `docs/legal/TERMS_AND_PRIVACY*.md`).
  - Third-party `.dist-info` metadata via `copy_metadata(...)` for all key distributed packages (`pymupdf`, `PySide6`, `pikepdf`, `pdf2docx`, `QtAwesome`, `pillow`, `img2pdf`, `winsdk`, etc.).
- **QtAwesome Font Integrity Note:** `collect_data_files('qtawesome')` is preserved intact because `qtawesome._instance()` validates bundled font MD5 hashes at startup.

### 3.2 Inno Setup Script ([`installer/setup.iss`](../../installer/setup.iss))
- **Compression:** `lzma2/ultra64` with `SolidCompression=yes`.
- **Privilege Model:** `PrivilegesRequired=lowest` (`PrivilegesRequiredOverridesAllowed=dialog`) enabling non-admin corporate installations.
- **Wizard Languages (6):** Spanish, English, French, Portuguese, Chinese Simplified (`installer/ChineseSimplified.isl`), Russian — each bound to `..\docs\legal\LICENSE_<lang>.txt`.
- **Windows Integration:** `AppUserModelID = "juacortesva.suprapdfstudio.desktop.v110"`, Start Menu & optional Desktop shortcuts, optional `.pdf` file association (`SupraPDF.AssocFile.PDF`), and Explorer *"Abrir con SupraPDF Studio"* context menu.

### 3.3 Explicit Separation: Offline Application vs. Installer

| Dimension | `SupraPDF_Studio.exe` (Installed / Portable App) | `SupraPDF_Studio_Setup_v1.1.2_Onyx.exe` (Installer) |
| :--- | :--- | :--- |
| **Network Calls** | **Zero** (100% air-gapped runtime) | Single async HTTPS `POST` (`installer_completed`) at `ssPostInstall` |
| **Personal Data / PII** | None | None (ephemeral random UUIDv4 + version + codename + `"Windows"`) |
| **Offline Failure Mode** | Full feature parity without Internet | `1.5 s` timeout, silent exception handling, install completes normally |
| **Governing Policy** | [`PRIVACY.md`](../../PRIVACY.md), [`RNF-001`](../requirements/non-functional/RNF-001-air-gapped-isolation.md) | [`ADR-023`](../adr/ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md), [`PRIVACY.md`](../../PRIVACY.md) |

---

## 4. Local & CI Build Commands

- **Local PyInstaller build:** `scripts\build.bat` (or `python -m PyInstaller SupraPDF_Studio.spec --noconfirm --clean`).
- **Local Inno Setup build:** `& "C:\Program Files (x86)\Inno Setup 6\iscc.exe" installer\setup.iss`.
- **Automated CI Workflow:** [`.github/workflows/build.yml`](../../.github/workflows/build.yml) triggers on `v*` tags and `workflow_dispatch` on `windows-latest` with Python `3.11`, Inno Setup 6, and `FORCE_JAVASCRIPT_ACTIONS_TO_NODE24=true`.
