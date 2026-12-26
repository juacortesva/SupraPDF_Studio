# Estrategia de Control de Versiones con Git y Publicación en GitHub — SupraPDF Studio 1.1.0
**Documento:** Entregable 8 — Gobernanza de Repositorio, Flujo de Ramas y Seguridad de Versiones  
**Versión de Destino:** 1.1.0  
**Estándar Aplicado:** Conventional Commits 1.0.0 & GitFlow Adaptado a Escritorio  
**Restricciones Absolutas:** Prohibido reescribir historial en ramas compartidas (`rebase`/`reset --hard`), prohibido `git push --force`, prohibido tocar `master` hasta el release final certificado.  

---

## 1. Diagnóstico de la Línea Base de Git y GitHub (Auditoría Fase 0)

### 1.1 Estado Comprobado del Repositorio Local
- **Rama Canónica Base:** `master`.
- **Commit en Cabeza (*HEAD*):** `8fa7e0f` (`release: v1.0.3 Verdant Mainline packaging, hashes and release documentation`).
- **Estado del Árbol de Trabajo:** `Working tree clean` (0 archivos modificados, 0 archivos no rastreados en conflicto).
- **Etiquetas (*Tags*) Registradas en el Repositorio:**
  - `v0.3.0`, `v0.4.0-dev`, `v0.5.0-dev`, `v0.6.0-dev`, `v0.7.0-dev`, `v0.8.0-dev`, `v0.9.0-dev`, `v0.9.1-dev`, `v1.0.0`, `v1.0.1`, `v1.2.0`.
  - **[HECHO COMPROBADO EN EL CÓDIGO]**: No existe una etiqueta formal `v1.0.3` en Git, aunque el código y los metadatos de configuración corresponden estrictamente a la versión de producción `1.0.3 Verdant Mainline` en el commit `8fa7e0f`.
- **Directorio de Archivos Ignorados (`.gitignore`):** Correctamente configurado para ignorar `dist/`, `build/`, `installer/Output/`, `scratch/`, `venv/`, `.env*`, `*.pyc`, `data/*.db` y cachés de modelos.

### 1.2 Estado de Sincronización con el Remoto GitHub
- **URL Remota Oficial (`origin`):** `https://github.com/juacortesva/SupraPDF_Studio.git` (fetch y push).
- **Ramas Remotas Identificadas:** `origin/master`.
- **Estado de Sincronización:** `Your branch is up to date with 'origin/master'`.
- **Rama Exclusiva de Planificación Inicializada:** Se creó de forma segura y se activó:
  ```bash
  git checkout -b plan/v1.1.0-architecture
  ```
  La rama `master` permanece 100% aislada, protegida y limpia.

---

## 2. Evaluación de Alternativas de Flujo de Ramas e Integración

```mermaid
gitGraph
    commit id: "8fa7e0f (v1.0.3)"
    branch plan/v1.1.0-architecture
    checkout plan/v1.1.0-architecture
    commit id: "docs: fase 0 y plan"
    branch release/v1.1.0
    checkout release/v1.1.0
    commit id: "init: v1.1.0 base"
    branch feat/tool-registry
    commit id: "feat: tool registry"
    checkout release/v1.1.0
    merge feat/tool-registry id: "merge: fase 3"
    branch feat/ocr-engine
    commit id: "feat: ocr offline"
    checkout release/v1.1.0
    merge feat/ocr-engine id: "merge: fase 4"
    commit id: "chore: bump v1.1.0"
    checkout master
    merge release/v1.1.0 tag: "v1.1.0" id: "release: v1.1.0"
```

### Alternativa A: GitFlow Adaptado con Ramas Temáticas (*Feature Branches + QA Gateways*) hacia `release/v1.1.0` (Recomendada)
- **Descripción:** La rama `master` representa exclusivamente producción canónica estable. Toda la evolución de la versión 1.1.0 se desarrolla en una rama de integración aislada `release/v1.1.0`. Por cada fase del roadmap de 13 fases, se abre una rama temática (`feat/fase-03-tool-registry`, `feat/fase-04-ocr-and-images`, etc.). Cada rama se fusiona en `release/v1.1.0` únicamente tras superar su pasarela de calidad (*QA Gateway*). Al concluir las 13 fases y certificar los instaladores Inno Setup, se fusiona `release/v1.1.0` en `master` y se publica el tag oficial `v1.1.0`.
- **Ventajas:** Cumple estrictamente la regla de **cero versiones intermedias públicas**; blindaje total de `master`; trazabilidad matemática entre fases, requerimientos y commits.
- **Riesgos:** Ninguno. Máxima seguridad para software empresarial de escritorio.

### Alternativa B: Trunk-Based Development Directo sobre `master`
- **Descripción:** Hacer commits frecuentes directamente sobre `master` o mediante merges diarios sin ramas de release.
- **Desventajas:** Extremadamente peligroso en software de escritorio empaquetado. Un bug a mitad de desarrollo de OCR dejaría el repositorio en estado inestable impidiendo generar hotfixes de la v1.0.3 si se requirieran.

### Alternativa C: GitHub Flow Simplificado hacia `master`
- **Descripción:** Ramas de características cortas con PRs directas a `master`.
- **Desventajas:** Genera una publicación prematura en la rama principal antes de que las 21 áreas de la versión 1.1.0 estén completamente probadas e integradas como un todo armónico.

---

## 3. Política Estricta de Commits Semánticos (Conventional Commits 1.0.0)

Cada commit realizado durante el ciclo de vida de la versión 1.1.0 debe cumplir rigurosamente la especificación semántica formal:

$$\text{tipo}(\text{ámbito}): \text{descripción en imperativo minúscula}$$

### 3.1 Tipos Permitidos y Convenciones
- **`feat`**: Nueva funcionalidad técnica o de usuario (ej. `feat(ocr): add offline tesseract sandwich pdf generator`).
- **`fix`**: Corrección de un defecto o anomalía (ej. `fix(about): remove shaded background boxes on text labels`).
- **`docs`**: Modificaciones exclusivas de documentación técnica, SRS, ADRs o manuales (ej. `docs(adr): add proposed adrs for v1.1.0 architecture`).
- **`test`**: Creación o ajuste de pruebas automatizadas en `tests/` (ej. `test(nlu): add test corpus for 6 languages pos tagging`).
- **`refactor`**: Reorganización o limpieza de código sin cambiar comportamiento funcional (ej. `refactor(tools): migrate legacy action switch to tool registry`).
- **`perf`**: Optimización de rendimiento, memoria o tiempo de arranque (ej. `perf(startup): implement lazy panel factory in main window`).
- **`chore`**: Tareas de empaquetado, scripts de compilación o bump de versión (ej. `chore(installer): configure theme selection tasks in inno setup`).

### 3.2 Reglas Inquebrantables de Mensaje
- Longitud máxima de la primera línea: 72 caracteres.
- Prohibido incluir secretos, tokens, rutas absolutas personales o nombres de usuarios locales.
- El cuerpo del commit debe citar el requerimiento o decisión atómica relacionada:
  ```git
  feat(ocr): integrate pymupdf-ocr textpage engine
  
  Implements offline searchable sandwich PDF generation for scanned pages.
  Fulfills requirement F08 (RF-117) and executes DEC-001 (ADR-008).
  ```

---

## 4. Ciclo de Vida hacia el Release Integral 1.1.0

1. **Fase de Planificación (Actual):**
   - Trabajo exclusivo en rama `plan/v1.1.0-architecture`.
   - Generación de los 11 entregables de planificación en `docs/planning_v1.1.0/` y `docs/adr/`.
   - Publicación remota en GitHub mediante `git push -u origin plan/v1.1.0-architecture`.
2. **Fase de Implementación (Fases 1 a 12):**
   - Apertura de la rama de integración: `git checkout -b release/v1.1.0 master`.
   - Desarrollo en ramas temáticas `feat/*` con pasarelas QA individuales.
3. **Fase de Congelación y Empaquetado (Fase 13):**
   - Bump canónico de versión en `core/config.py` (`APP_VERSION = "1.1.0"`), `version_info.txt` y `installer/setup.iss`.
   - Compilación con PyInstaller (`dist/SupraPDF_Studio/`) y generación del instalador oficial con Inno Setup (`installer/Output/SupraPDF_Studio_Setup_v1.1.0.exe`).
   - Generación de hashes criptográficos SHA-256 de los binarios.
4. **Fase de Publicación Oficial:**
   - Fusión limpia en `master`:
     ```bash
     git checkout master
     git merge --no-ff release/v1.1.0 -m "release: v1.1.0 Integral Release with OCR, Viewer, Compare and Local RAG"
     ```
   - Creación de etiqueta formal firmada:
     ```bash
     git tag -a v1.1.0 -m "SupraPDF Studio v1.1.0 Official Production Release"
     ```
   - Sincronización con GitHub:
     ```bash
     git push origin master --tags
     ```
   - Creación de Release en GitHub con notas completas y binarios `.exe` y `.zip` adjuntos.

---

## 5. Protocolo de Seguridad, Contingencia y Recuperación ante Fallos

- **Prohibición de Destrucción de Historial:** Bajo ninguna circunstancia se ejecutarán comandos destructivos como `git push --force`, `git reset --hard` sobre ramas compartidas o `git branch -D` sin respaldo previo.
- **Protocolo de Protección de Cambios Locales Sin Guardar:** Si durante el desarrollo surgen cambios pendientes no comprometidos, se aislarán mediante:
  ```bash
  git stash push -u -m "wip: backup before branch switch"
  ```
- **Ramas de Respaldo Preventivas (*Checkpoint Branches*):** Antes de cualquier merge complejo o refactorización transversal, se creará una rama de salvaguarda local (ej. `backup/pre-tool-registry-20261024`).
- **Recuperación Quirúrgica (*Git Reflog*):** En caso de error accidental en el puntero de HEAD, se utilizará `git reflog` para ubicar el hash exacto anterior y restaurar el estado sin pérdida de información.

---
*Esta estrategia garantiza la máxima disciplina de ingeniería, la trazabilidad absoluta de los cambios y el cumplimiento inquebrantable de la meta de un único lanzamiento público e integral de SupraPDF Studio 1.1.0.*
