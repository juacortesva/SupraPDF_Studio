# ADR-004: Almacenamiento Desacoplado en JSON Local con SettingsManager Singleton

**Estado:** Aceptado  
**Fecha:** 2026-10-20  
**Autor:** Juan Cortés  
**Contexto Técnico:** Persistencia de Configuración y Estado  

---

### Contexto y Problema
SupraPDF Studio necesita persistir preferencias de usuario entre sesiones de trabajo:
- Modo de exportación (carpeta única vs. carpetas por categoría).
- Directorio de salida predeterminado (Downloads vs. ruta personalizada).
- Rutas específicas por tipo (PDFs, imágenes, hojas de cálculo, documentos Word).
- Plantilla de nombramiento dinámico (`{original}_{action}_{date}`).
- Perfil de compresión preferido, calidad JPEG y DPI de renderizado.

Las opciones de persistencia consideradas fueron:
1. **Windows Registry (`QSettings` nativo con backend de registro):** Difícil de auditar o respaldar, dependiente de la plataforma, y puede dejar residuos tras la desinstalación.
2. **Base de Datos SQLite:** Potente pero excesiva para una estructura simple de pares clave-valor/diccionarios anidados, añadiendo sobrecarga de gestión de conexiones y bloqueos de archivo.
3. **Archivo JSON Local con SettingsManager Singleton:** Archivo de texto plano legible y editable por humanos, almacenado en `config/user_settings.json` o en el directorio de datos de la aplicación.

---

### Decisión de Arquitectura
Implementar un módulo singleton **`core/settings_manager.py` (SettingsManager)** que interactúe con un archivo de configuración serializado en formato JSON:
1. **Valores Predeterminados Resilientes:** Si el archivo no existe o contiene sintaxis inválida/corrupta, el sistema carga silenciosamente valores por defecto seguros (ej. resolviendo la ruta de salida oficial `Path.home() / "Downloads"`).
2. **Desacoplamiento:** Los paneles de la interfaz (`CompressPanel`, `SettingsPanel`, `OutputNameWidget`) consultan propiedades tipadas a través del singleton sin conocer los detalles de disco.
3. **Escritura Atómica y Segura:** Las escrituras a disco serializan el estado completo en UTF-8 con indentación para facilitar la auditoría y depuración.
4. **Emisión de Señales:** Conexión con señales Qt (`settings_saved`) para que los paneles en memoria sincronicen inmediatamente las preferencias sin requerir reiniciar la aplicación.

---

### Consecuencias

#### Positivas:
- **Transparencia y Portabilidad:** El usuario o administrador de TI puede inspeccionar y copiar su configuración (`user_settings.json`) fácilmente entre máquinas.
- **Tolerancia a Fallos:** Imposibilidad de que la aplicación falle al iniciar por corrupción de base de datos; el cargador cuenta con respaldo automático ante excepciones.
- **Rendimiento:** Acceso instantáneo en memoria tras la lectura inicial durante el arranque.

#### Negativas / Mitigaciones:
- **Concurrencia Multi-proceso:** Si múltiples instancias concurrentes intentaran escribir en el archivo JSON al mismo instante, podría ocurrir colisión.
- *Mitigación:* SupraPDF Studio se ejecuta como una instancia de aplicación principal de escritorio; el guardado ocurre a demanda explícita del usuario desde el panel de Configuración.
