# UI Shell, Theme Engine & Reactive i18n Architecture
## SupraPDF Studio — PySide6 Presentation Layer Specification

**Document Identifier:** `ARCH-UI-1.1.2`  
**Version:** `v1.1.2 "Onyx"`  
**Publication Date:** December 26, 2026  
**Author / Chief Architect:** Juan David Cortés Vaca (`juacortesva`)  
**Related ADRs:** [`ADR-001`](../adr/ADR-001-pyside6-frameless-ui.md), [`ADR-006`](../adr/ADR-006-reactive-i18n-framework.md), [`ADR-020`](../adr/ADR-020-optimizacion-arranque-lazy-loading.md), [`ADR-021`](../adr/ADR-021-seleccion-tema-instalador.md), [`ADR-024`](../adr/ADR-024-popup-vectorial-onyx-combo-popup.md), [`ADR-033`](../adr/ADR-033-arquitectura-i18n-hexagonal-reactividad-en-caliente.md)  

---

## 1. Presentation Shell & Lazy Panel Architecture

SupraPDF Studio implements a **frameless Windows 11 Fluent shell** (`MainWindow`) with native Win32 `WM_NCHITTEST` border resizing and Aero Snap, paired with lazy panel instantiation (`LazyPanelFactory`, [`ADR-020`](../adr/ADR-020-optimizacion-arranque-lazy-loading.md)) so cold startup mounts only `HomePanel` (`index=0`) and defers heavy panels (`ViewerPanel`, `EditorPanel`, `AIChatPanel`, `ComparePanel`, `OCRPanel`, etc.) until first navigation.

```mermaid
flowchart TD
    App["QApplication (main.py)\nFusion style applied ONCE at startup\nGlobal ComboBoxWheelGuard installed"]

    subgraph Shell ["MainWindow (ui/main_window.py)"]
        Header["Top Frameless Bar\nGlobal Search (Ctrl+K), Theme/Window Controls"]
        Sidebar["Sidebar (ui/sidebar.py)\nQScrollArea with 15 Consolidated + 1 BETA (OCR)\nFooter: Settings Gear (index 16) + Brand Card (AboutDialog)"]
        Stack["QStackedWidget (slots 0..16)\nManaged by LazyPanelFactory + LazyPanelList"]
    end

    subgraph LazyPanels ["LazyPanelFactory (ui/lazy_panel_factory.py)"]
        Placeholders["Lightweight QWidget Placeholders\n(unvisited slots consume near-zero RAM)"]
        Instantiated["Cached BasePanel Subclasses\n(HomePanel at boot; others created on demand)"]
    end

    subgraph CrossCutting ["Cross-Cutting UI Engines"]
        ThemeMgr["ThemeManager (utils/theme.py)\nDARK_TOKENS / LIGHT_TOKENS + QSS & Icon Cache"]
        I18nMgr["I18nManager (core/i18n.py)\n6 Symmetric JSON Locales (es, en, fr, pt, ru, zh)"]
        ComboSystem["OnyxComboPopup + ComboBoxWheelGuard\n(ui/widgets/onyx_combo_popup.py, utils/wheel_guard.py)"]
    end

    App --> Shell
    App --> ComboSystem
    Sidebar -->|"tool_changed(idx)"| Stack
    Stack <--> LazyPanels
    Placeholders -.->|"First navigation:\nget_or_create(id)"| Instantiated
    ThemeMgr -->|"theme_changed(mode)"| Shell
    ThemeMgr -->|"theme_changed(mode)"| Instantiated
    I18nMgr -->|"language_changed(lang)"| Shell
    I18nMgr -->|"retranslate_ui()"| Instantiated
```

---

## 2. High-Performance Theme Switching (`BasePanel._theme_dirty`)

In `v1.1.2 Onyx` (Wave B4.2–B4.3), theme switching latency was reduced from **`~7.1–9.7 s` down to `~1.2 s`** (with 7 instantiated panels) and **`~0.4 s`** on a fresh boot via five coordinated mechanisms:

1. **Single `Fusion` style initialization:** `app.setStyle("Fusion")` is applied once rather than re-initialized on every toggle.
2. **Deferred off-screen panel repaint (`BasePanel._theme_dirty`):** When `theme_manager.theme_changed` fires, [`BasePanel._on_theme_changed_base()`](../../ui/panels/base_panel.py) immediately repaints only the **currently visible panel** (or top-level test widgets). Hidden panels mounted in `QStackedWidget` mark `_theme_dirty = True` and synchronize lazily inside `showEvent()` via `ensure_theme_synced()`.
3. **Single dispatch contract:** `BasePanel._apply_theme_now()` calls either `apply_theme(mode, tokens)` or legacy `update_theme(mode)` — never both.
4. **QSS & Icon Caching + Event-Filter Suspension:** Generated QSS stylesheets and themed `qtawesome` icons are cached, and global event filters are suspended briefly while `app.setStyleSheet()` propagates.
5. **Memory-leak elimination:** `QMenu` instances in `HistoryPanel` are properly cleaned up instead of accumulating across theme toggles.

### Semantic Design Tokens (`ThemeTokens` in [`utils/theme.py`](../../utils/theme.py))

| Token | Onyx Dark (`DARK_TOKENS`) | Onyx Light (`LIGHT_TOKENS`) | Role |
| :--- | :---: | :---: | :--- |
| `bg_app` | `#121215` | `#F8FAFC` | Root window background |
| `bg_card` | `#18181B` | `#FFFFFF` | Cards, panels, sidebar surface |
| `bg_input` | `#18181B` | `#FFFFFF` | Inputs, comboboxes, spinboxes |
| `bg_table_alt` | `#1E1E22` | `#F1F5F9` | Alternating table rows |
| `bg_table_header` | `#27272A` | `#E2E8F0` | Table headers & subtle dividers |
| `text_primary` | `#F8FAFC` | `#0F172A` | Headings & primary body copy |
| `text_secondary` | `#94A3B8` | `#475569` | Secondary labels & metadata |
| `border_subtle` | `#27272A` | `#E2E8F0` | Card/control borders |
| `accent` | `#22C55E` | `#16A34A` | Verdant Green corporate accent |

---

## 3. Vector Controls: `OnyxComboPopup` & `ComboBoxWheelGuard` ([`ADR-024`](../adr/ADR-024-popup-vectorial-onyx-combo-popup.md))

To eliminate jagged `setMask` corners, opaque native rectangular popups, and accidental scroll changes on Windows 11 Qt 6 `Fusion`:

- **`ComboBoxWheelGuard` (`utils/wheel_guard.py`):** Installed globally on `QApplication`. Intercepts `Wheel` events when a `QComboBox` popup is closed (preventing accidental value changes while scrolling panels) and intercepts open/press/key events on non-editable `QComboBox` widgets to delegate popup rendering to `OnyxComboPopup`.
- **`OnyxComboPopup` (`ui/widgets/onyx_combo_popup.py`):** Floating translucent widget painted directly with `QPainter` (`Antialiasing`), `8 px` rounded card corners (`CARD_RADIUS_PX = 8.0`), `1 px` crisp border, and `4 px` vertical separation (`POPUP_GAP_PX = 4`), reusing the `QComboBox`'s native `model()` and selection signals seamlessly.
- **Global Arrow Assets (`assets/icons/chevron_*.png`):** Crisp PNG chevrons styled globally for `QComboBox`, `QSpinBox`, and `QDoubleSpinBox` in both Dark and Light themes, with seamless transparent `QComboBox::drop-down`.

---

## 4. Reactive 6-Language i18n Lifecycle (`retranslate_ui`)

SupraPDF Studio guarantees **100% key parity** across `locales/{es,en,fr,pt,ru,zh}.json` (`es.json` is the canonical base).

```mermaid
sequenceDiagram
    actor User
    participant Settings as SettingsPanel / FirstRunDialog
    participant I18n as I18nManager (core/i18n.py)
    participant Locales as locales/<lang>.json
    participant MainWin as MainWindow + Sidebar + Header
    participant Panels as Instantiated Panels & Open Dialogs

    User->>Settings: Selects language (es / en / fr / pt / ru / zh)
    Settings->>I18n: set_language(lang_code)
    I18n->>Locales: Load JSON dictionary (with hierarchical fallback to es.json)
    I18n-->>MainWin: emit language_changed(lang_code)
    I18n-->>Panels: emit language_changed(lang_code)
    MainWin->>MainWin: retranslate_ui() (search placeholder, sidebar tools, footer)
    Panels->>Panels: retranslate_ui() (labels, buttons, table headers, tooltips, chips)
    Note over Panels: Uninstantiated lazy panels automatically render<br/>in the active language upon first creation.
```

### Verification Invariants
- Zero hardcoded user-facing strings in UI modules (`tests/ui/test_comprehensive_i18n.py` and `tests/ui/test_multilingual_i18n_sweep.py`).
- Localized legal files resolved dynamically by `AboutDialog` from `docs/legal/LICENSE_<lang>.txt` and `docs/legal/TERMS_AND_PRIVACY_<lang>.md` with automatic fallback (`tests/ui/test_about_dialog.py`).
- Unvisited panels never pay translation cost until `LazyPanelFactory.get_or_create()` instantiates them.
