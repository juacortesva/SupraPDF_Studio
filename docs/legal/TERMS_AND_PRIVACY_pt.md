# Termos de Uso e Privacidade — SupraPDF Studio

**SupraPDF Studio v1.1.2 Onyx (2026) - Copyright (c) 2026 Juan David Cortés Vaca**  
**Licença:** GNU Affero General Public License v3.0 (`GNU AGPL-3.0-only`)

---

## 1. Aplicativo 100% Offline (Zero Telemetria de Uso)
- **Zero Chamadas na Nuvem:** O aplicativo desktop `SupraPDF Studio` (`SupraPDF_Studio.exe`) funciona **100% offline**. Todas as operações ocorrem localmente em memória RAM e disco local; nenhum documento ou metadado jamais sai do seu computador.
- **Zero Telemetria em Tempo de Execução:** O aplicativo nunca envia seus documentos, estatísticas de uso ou identificadores do dispositivo.
- **Motores Nativos Locais:** `PyMuPDF`, `pikepdf` (`qpdf`) e o OCR nativo do Windows (`Windows.Media.Ocr`) operam totalmente no seu dispositivo.

## 2. Transparência do Instalador do Windows
- Ao contrário do aplicativo (100% offline), **o instalador do Windows envia um único evento anônimo de instalação (`installer_completed`) via Google Analytics 4 Measurement Protocol exclusivamente para contabilizar instalações**.
- O payload contém apenas um UUID aleatório efêmero, a versão (`1.1.2`), o codinome (`Onyx`) e a plataforma (`Windows`), sem dados pessoais ou identificadores persistentes. A chamada é assíncrona, não bloqueante e falha silenciosamente em ambientes offline.

## 3. Soberania Documental e Software Livre
- O usuário mantém 100% da propriedade e privacidade sobre todos os arquivos processados.
- SupraPDF Studio é licenciado sob **GNU AGPL-3.0-only** (consulte `LICENSE` e `THIRD_PARTY_NOTICES.md`).

## 4. Repositório e Contato
- Repositório Oficial de Releases: https://github.com/juacortesva/suprapdf-studio-releases
- Site Oficial: https://suprapdf.studio
- Contato: juacortesva@unal.edu.co
