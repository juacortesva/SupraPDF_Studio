# Guía de Contribución a SupraPDF Studio

¡Gracias por tu interés en contribuir a **SupraPDF Studio**! Esta suite empresarial de ingeniería documental y manipulación de archivos PDF se rige por principios inquebrantables de **soberanía de datos, privacidad 100% desconectada (Zero-Exfiltration), rendimiento nativo y experiencia de usuario Fluent de primer nivel**.

Para garantizar la integridad y confiabilidad del software, te pedimos seguir las siguientes pautas.

---

## 1. Principios Fundamentales de la Arquitectura

Cualquier cambio o contribución al código fuente debe respetar estrictamente estos cuatro pilares:

1. **Aislamiento 100% Offline (Zero-Exfiltration Guarantee):**
   - **Bajo ninguna circunstancia** se permiten llamadas a APIs externas en la nube, SDKs de analítica, telemetría saliente ni apertura de sockets de red.
   - Todo el procesamiento de documentos, transformaciones, búsquedas y compresión de lenguaje natural (NLU) debe ocurrir en la memoria RAM y CPU del equipo local.
2. **Estética y Paleta Oficial Onyx (Oscuro / Claro):**
   - Paleta corporativa unificada en [`utils/theme.py`](utils/theme.py): Grafito neutro Onyx (`#121215` / `#18181B` / `#27272A` en oscuro; `#F8FAFC` / `#FFFFFF` / `#E2E8F0` en claro) con acento oficial **Verde Verdant (`#22C55E` / `#16A34A`)**.
   - Mantener paridad visual en ambos temas, respetar `BasePanel._theme_dirty` y usar `OnyxComboPopup` + `ComboBoxWheelGuard` ([`ADR-024`](docs/adr/ADR-024-popup-vectorial-onyx-combo-popup.md)).
3. **Iconografía Vectorial Exclusiva (`qtawesome`):**
   - **Prohibido el uso de emojis de texto plano** (ej: 📄, ✂️, ⚙️, 🚀) en botones, menús o barras de herramientas.
   - Todos los iconos deben ser vectoriales nítidos generados mediante `qtawesome` (`fa5s.*`, `fa5b.*`) adaptados a la paleta del tema.
4. **Soporte Permanente Multi-Idioma (i18n):**
   - Nunca incluir cadenas de texto visibles "hardcoded" en el código de interfaz.
   - Todas las etiquetas, tooltips, títulos y mensajes de error deben registrarse en `locales/*.json` en los 6 idiomas oficiales (`es`, `en`, `fr`, `pt`, `zh`, `ru`) e invocarse con `tr("seccion.clave")`.

---

## 2. Cómo Reportar Errores o Sugerir Funciones

### Reporte de Errores (Bug Reports)
Si encuentras un fallo o comportamiento inesperado:
1. Comprueba si el error ya ha sido reportado en los [Issues de GitHub](https://github.com/juacortesva/suprapdf-studio-releases/issues).
2. Si es un problema nuevo, abre un issue detallando:
   - **Descripción clara del problema**.
   - **Pasos exactos para reproducirlo**.
   - **Comportamiento esperado vs. obtenido**.
   - **Versión de Windows** (ej: Windows 11 Pro 23H2 x64) y versión de SupraPDF Studio (ej: `v1.1.2 Onyx`).
   - *Nota de privacidad:* Nunca adjuntes documentos PDF confidenciales o con datos personales en un reporte público.

### Sugerencias de Nuevas Funciones
- Abre una discusión o issue en GitHub etiquetado como `enhancement` describiendo el caso de uso y su compatibilidad 100% offline.

---

## 3. Entorno de Desarrollo y Estándares de Código

### Configuración del Entorno Local y Estándar de Estilo
Consulta la guía técnica en [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md) y el estándar formal obligatorio en [`docs/CODE_STYLE.md`](docs/CODE_STYLE.md).

```bash
# 1. Clonar el repositorio
git clone https://github.com/juacortesva/suprapdf-studio-releases.git
cd SupraPDF_Studio

# 2. Crear y activar entorno virtual
python -m venv venv
.\venv\Scripts\Activate.ps1

# 3. Instalar dependencias
pip install -r requirements.txt
```

### Estándares de Código Python y PySide6
- **Python 3.11+:** Respetar guías de estilo PEP 8.
- **Tipado Estático:** Utilizar anotaciones de tipo (`type hints`) en métodos públicos y funciones de lógica central (`typing.Optional`, `typing.List`, etc.).
- **Concurrencia con `QThread`:** Toda operación de lectura pesada, compresión, renderizado o conversión que tome más de 50 ms debe delegarse a un subproceso `QThread` o worker dedicado, emitiendo señales para reportar progreso porcentual y resultados, evitando congelar la interfaz.
- **Manejo Defensivo de Archivos:** Las operaciones de guardado deben ser atómicas (`os.replace`) y garantizar la liberación de descriptores de archivo (`with` context managers).

---

## 4. Convención de Mensajes de Commit (Conventional Commits)

Utilizamos el estándar de **Conventional Commits** para mantener un historial limpio y facilitar la generación automatizada de notas de versión:

Formato: `<tipo>(<alcance>): <descripción breve>`

### Tipos Permitidos:
- `feat`: Nueva característica o funcionalidad (ej: `feat(editor): add text stamp support`).
- `fix`: Corrección de un fallo o error (ej: `fix(nlu): correct regex date slot extraction`).
- `docs`: Modificaciones en documentación o diagramas (ej: `docs: update C4 model`).
- `style`: Cambios de formato o QSS sin alteración de lógica (ej: `style(sidebar): refine active border radius`).
- `refactor`: Refactorización interna de código (ej: `refactor(core): optimize memory stream buffering`).
- `test`: Incorporación o mejora de pruebas automatizadas (ej: `test(merge): add bookmark validation`).
- `chore`: Tareas de mantenimiento, dependencias o CI/CD (ej: `chore(deps): update PySide6 to 6.7.2`).

---

## 5. Proceso de Pull Requests (PR)

1. Crea una rama descriptiva para tu trabajo a partir de `master`:
   ```bash
   git checkout -b feat/nombre-de-la-mejora
   ```
2. Realiza tus cambios asegurando que no se rompan pruebas existentes.
3. Ejecuta la suite completa de pruebas en modo headless (`QT_QPA_PLATFORM=offscreen`, garantizando aislamiento automático de `config/user_settings.json` e `history.db` vía `tests/conftest.py`):
   ```powershell
   $env:QT_QPA_PLATFORM="offscreen"
   venv\Scripts\python.exe -m pytest -q
   ```
4. Verifica con `git status` que no hayas stageado `config/user_settings.json` ni archivos temporales locales.
5. Haz push a tu fork y abre un Pull Request hacia la rama `master`.
6. Describe detalladamente el propósito del PR, las decisiones tomadas y adjunta capturas si aplica cambios visuales.
