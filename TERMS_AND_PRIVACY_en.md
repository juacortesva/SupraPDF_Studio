# Terms of Use & Privacy Policy — SupraPDF Studio

**SupraPDF Studio v1.1.0 Onyx (2026) - Copyright (c) 2026 Juan David Cortés Vaca**  
**License:** GNU Affero General Public License v3.0 (`GNU AGPL-3.0-only`)

---

## 1. 100% Offline Application (Zero Usage Telemetry)
- **Zero Cloud Calls:** The `SupraPDF Studio` desktop application (`SupraPDF_Studio.exe`) operates **100% offline**. All document operations execute strictly in local RAM and storage; no document or metadata ever leaves your machine.
- **Zero Runtime Telemetry:** The application never sends your documents, usage analytics, click tracking, or hardware identifiers.
- **Local Native Engines:** `PyMuPDF`, `pikepdf` (`qpdf`), and Windows Native OCR (`Windows.Media.Ocr`) process files locally at full speed.

## 2. Windows Installer Transparency
- Unlike the desktop application (which is 100% offline), **the Windows installer sends a single anonymous installation event (`installer_completed`) via the Google Analytics 4 Measurement Protocol solely to count installations**.
- The payload contains only an ephemeral random UUID, app version (`1.1.0`), codename (`Onyx`), and platform (`Windows`), with zero personal data or persistent identifiers. It is non-blocking and fails silently in offline environments.

## 3. Document Sovereignty & Free Software License
- You retain 100% full legal ownership, privacy, and copyright over all processed files.
- SupraPDF Studio is licensed under **GNU AGPL-3.0-only** (see `LICENSE` and `THIRD_PARTY_NOTICES.md`).

## 4. Official Releases & Contact
- Official Releases Repository: https://github.com/juacortesva/suprapdf-studio-releases
- Official Website: https://suprapdf.studio
- Contact: juacortesva@unal.edu.co
