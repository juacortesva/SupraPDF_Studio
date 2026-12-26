# 使用条款与隐私政策 — SupraPDF Studio

**SupraPDF Studio v1.1.2 Onyx (2026) - Copyright (c) 2026 Juan David Cortés Vaca**  
**许可证：** GNU Affero General Public License v3.0（`GNU AGPL-3.0-only`）

---

## 1. 100% 离线桌面应用（零使用遥测）
- **零云端调用：** 桌面应用程序 `SupraPDF Studio`（`SupraPDF_Studio.exe`）**100% 离线运行**。所有文档处理均完全在本地内存与存储中完成，您的文件或元数据绝不会离开您的设备。
- **零运行时遥测：** 应用程序绝不发送您的文档、使用统计、点击行为或设备标识符。
- **本地原生引擎：** `PyMuPDF`、`pikepdf`（`qpdf`）与 Windows 原生 OCR（`Windows.Media.Ocr`）均完全在本地执行。

## 2. Windows 安装程序透明说明
- 与 100% 离线运行的应用程序不同，**Windows 安装程序在安装完成时会通过 Google Analytics 4 Measurement Protocol 发送一次匿名安装事件（`installer_completed`），仅用于统计安装数量**。
- 请求负载仅包含临时随机 UUID、版本号（`1.1.2`）、版本代号（`Onyx`）及平台（`Windows`），不包含任何个人数据或持久化设备标识；该请求为异步非阻塞调用，在无网络环境下静默忽略，不影响安装。

## 3. 文档主权与自由软件许可
- 用户对所有处理后的文件享有 100% 的版权、所有权与隐私权。
- SupraPDF Studio 依据 **GNU AGPL-3.0-only** 许可证发布（详见 `LICENSE` 与 `THIRD_PARTY_NOTICES.md`）。

## 4. 官方发布与联系
- 官方发布仓库：https://github.com/juacortesva/suprapdf-studio-releases
- 官方网站：https://suprapdf.studio
- 联系邮箱：juacortesva@unal.edu.co
