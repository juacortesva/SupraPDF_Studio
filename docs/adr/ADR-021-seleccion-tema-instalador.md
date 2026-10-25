# ADR-021: Mecanismo de Selección de Tema Visual en el Instalador y Primer Inicio

**Estado:** Aceptado  
**Fecha:** 2026-10-25  
**Decisión Atómica Asociada:** `DEC-014`  
**Resolución:** Alternativa B (Asistente/detección en primer inicio en PySide6, sincronizando SettingsManager y cubriendo .exe y .zip portable)  
**Requisitos Vinculados:** `F15` (Selección de Tema en Instalador), `UX03` (Accesibilidad/Contraste), `REL02` (Inno Setup)  
**Autor:** Especialista en Empaquetado Windows y Experiencia de Usuario  

---

### Contexto y Problema
En SupraPDF Studio v1.0.3, el instalador generado con Inno Setup ([installer/setup.iss](file:///c:/Projects/SupraPDF_Studio/installer/setup.iss)) fija de forma estática `WizardStyle=modern dark` y no consulta al usuario sus preferencias de tema visual. De manera predeterminada, la aplicación se inicia forzosamente en Modo Oscuro (`dark`). Aquellos usuarios que trabajan en oficinas muy iluminadas o que requieren un tema claro por accesibilidad visual deben esperar a que la aplicación abra en modo oscuro y buscar manualmente la opción en el Panel 10 (Configuración).

Para la versión 1.1.0 se requiere: (1) Permitir que el usuario elija su tema preferido (Modo Oscuro / Modo Claro / Seguir al Sistema) durante el asistente de instalación de Inno Setup; (2) Garantizar que dicha preferencia se sincronice limpiamente con `core/settings_manager.py` y el motor de estilos `utils/theme.py`; y (3) Disponer de un mecanismo de confirmación en el primer arranque si la aplicación se ejecuta en modo portable (archivo `.zip`) sin haber pasado por el instalador.

---

### Alternativas Evaluadas

#### Alternativa A: Tareas Personalizadas en Inno Setup (`[Tasks]`) escribiendo en Registro Windows `HKCU` + Lectura en `SettingsManager`
1. **Descripción técnica:** En `installer/setup.iss`, se añade una sección de tareas exclusivas con botones de opción (*radio buttons*):
   ```pascal
   [Tasks]
   Name: "theme_dark"; Description: "Modo Oscuro (Predeterminado)"; GroupDescription: "Tema Visual:"; Flags: exclusive
   Name: "theme_light"; Description: "Modo Claro (Limpio)"; GroupDescription: "Tema Visual:"; Flags: exclusive unchecked
   Name: "theme_system"; Description: "Sincronizar con el Sistema Windows"; GroupDescription: "Tema Visual:"; Flags: exclusive unchecked

   [Registry]
   Root: HKCU; Subkey: "Software\SupraPDF Studio"; ValueType: string; ValueName: "InitialTheme"; ValueData: "dark"; Tasks: theme_dark
   Root: HKCU; Subkey: "Software\SupraPDF Studio"; ValueType: string; ValueName: "InitialTheme"; ValueData: "light"; Tasks: theme_light
   Root: HKCU; Subkey: "Software\SupraPDF Studio"; ValueType: string; ValueName: "InitialTheme"; ValueData: "system"; Tasks: theme_system
   ```
   En `core/settings_manager.py`, durante la inicialización del archivo `user_settings.json` por primera vez, se consulta si existe la clave en el registro `HKCU\Software\SupraPDF Studio\InitialTheme`. Si existe, se adopta como valor predeterminado y luego se borra o mantiene como respaldo.
2. **Cómo funcionaría en la app:** Durante la instalación, el usuario ve la opción clara de tema. Al terminar e iniciar la app, `main.py` lee el tema y aplica la hoja de estilo correspondiente de forma inmediata sin parpadeos.
3. **Ventajas:** Integración nativa de Windows con Inno Setup; no requiere permisos de administrador (`HKCU` es accesible por cualquier usuario sin elevación UAC); respeta la versión portable (si no hay clave en registro, usa el JSON predeterminado).
4. **Desventajas:** Depende del registro de Windows (aunque limitado a la colmena del usuario actual `HKCU`).
5. **Coste y esfuerzo:** Bajo (S). Menos de 30 líneas en Inno Setup y 15 líneas en Python.
6. **Impacto en arquitectura:** Mínimo. Se integra limpiamente en `core/settings_manager.py`.
7. **Dependencias y licencias:** Ninguna (Inno Setup nativo y módulo estándar `winreg` de Python).
8. **Rendimiento:** Instantáneo (lectura de registro en < 0.2 ms).
9. **Impacto UX:** Excelente: el usuario siente personalización desde el primer contacto con el instalador.
10. **Efecto en instalador:** Cero MiB.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Nulo. Si la lectura de registro falla, recurre de forma segura a "dark".
13. **Mantenibilidad:** Muy alta.
14. **Pruebas necesarias:** Pruebas de instalación seleccionando Modo Claro y verificando que la app abra directamente en Claro.
15. **Documentación a actualizar:** Especificación de Inno Setup y notas de release.
16. **Viabilidad v1.1.0:** Inmediata y muy recomendada.

#### Alternativa B: Diálogo Gráfico de Bienvenida / Primer Arranque en PySide6 (*First-Run Wizard*)
1. **Descripción técnica:** No modificar el instalador Inno Setup. En su lugar, cuando `MainWindow` detecta que el archivo `user_settings.json` no existía previamente (primer inicio absoluto), muestra un diálogo modal elegante de 2 pasos antes de cargar la ventana principal: *"¡Bienvenido a SupraPDF Studio! Elige tu idioma y tu tema visual preferido"*.
2. **Cómo funcionaría en la app:** La elección se hace siempre dentro de la interfaz gráfica de PySide6, tanto si se usó instalador como si se descomprimió el archivo portable `.zip`.
3. **Ventajas:** Funciona de forma idéntica en el instalador y en la versión portable `.zip`; permite una experiencia de bienvenida visual enriquecida con previsualización del tema en tiempo real.
4. **Desventajas:** Requiere desarrollar un diálogo Qt adicional (`ui/first_run_dialog.py`); no permite que el instalador Inno Setup ofrezca la opción antes de abrir la app.
5. **Coste y esfuerzo:** Medio (M).
6. **Impacto en arquitectura:** Bajo.
7. **Dependencias y licencias:** PySide6.
8. **Rendimiento:** Rápido.
9. **Impacto UX:** Muy amigable para usuarios no técnicos.
10. **Efecto en instalador:** Cero MiB.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Mínimo.
13. **Mantenibilidad:** Alta.
14. **Pruebas necesarias:** Verificación de no-reaparición del diálogo en arranques subsecuentes.
15. **Documentación a actualizar:** Manual de primer inicio.
16. **Viabilidad v1.1.0:** Viable.

#### Alternativa C: Inno Setup Genera y Escribe Directamente el Archivo `user_settings.json` en Disco
1. **Descripción técnica:** En la sección `[Code]` de Pascal Script de Inno Setup, capturar la selección del usuario y escribir directamente el archivo JSON formateado en `%APPDATA%\SupraPDF_Studio\config\user_settings.json` antes de finalizar la instalación.
2. **Cómo funcionaría en la app:** La app al iniciar encuentra el JSON ya creado con el tema elegido.
3. **Ventajas:** No usa el registro de Windows.
4. **Desventajas:** La codificación de scripts Pascal en Inno Setup para escribir archivos JSON con escape de rutas es propensa a errores sintácticos de comillas o problemas de permisos si la variable de entorno de AppData del instalador difiere de la del usuario activo cuando se instala bajo credenciales elevadas (`runas`).
5. **Coste y esfuerzo:** Medio (M). Pascal Script en Inno Setup es verboso y difícil de debuggear.
6. **Impacto en arquitectura:** Regular (lógica de configuración duplicada en script del instalador).
7. **Dependencias y licencias:** Inno Setup.
8. **Rendimiento:** Rápido.
9. **Impacto UX:** Idéntico a la Alternativa A.
10. **Efecto en instalador:** Cero MiB.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Medio (riesgo de JSON malformado).
13. **Mantenibilidad:** Baja. Si cambia el schema de `user_settings.json`, hay que actualizar Pascal Script.
14. **Pruebas necesarias:** Pruebas de parseo JSON.
15. **Documentación a actualizar:** `installer/setup.iss`.
16. **Viabilidad v1.1.0:** Menos recomendable que Alternativa A.

---

### Tabla Comparativa Multicriterio

| Criterio de Evaluación | Alternativa A (Inno Setup Tasks + HKCU) | Alternativa B (First-Run Wizard en Qt) | Alternativa C (Pascal Script JSON Directo) |
| :--- | :---: | :---: | :---: |
| **Integración en Asistente de Instalación** | **Nativa y Directa** | No (Se hace al abrir la app) | Nativa en Pascal |
| **Soporte para Versión Portable `.zip`** | Fallback a default | **Excelente (Aplica a ambos)** | No aplica a portable |
| **Robustez y Cero Riesgo de Corrupción** | **100% (Claves Windows estándar)** | 100% (JSON validado por Python) | Media (Riesgo sintaxis Pascal) |
| **Mantenibilidad del Schema** | **Máxima (Un solo punto en Python)** | Máxima | Baja (Duplicado en Pascal) |
| **Esfuerzo de Implementación** | **Muy Bajo (S)** | Medio (M) | Medio (M) |

---

### Decisión Adoptada y Dictamen Técnico
**Decisión Aprobada:** **Alternativa B (Asistente/detección en primer inicio en PySide6, sincronizando SettingsManager y cubriendo .exe y .zip portable)**.  
*Justificación:* Se adopta la configuración y detección en el primer arranque dentro de la interfaz PySide6 para garantizar una experiencia uniforme tanto si el usuario instala la aplicación mediante el instalador `.exe` como si la ejecuta desde el paquete portable `.zip`, sincronizando limpiamente con `SettingsManager`.

*Estado de la Decisión: Aceptado.*
