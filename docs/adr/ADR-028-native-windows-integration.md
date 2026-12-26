# ADR-028: Integración Nativa con Windows Shell mediante ctypes y Win32

> **Nota de trazabilidad:** Renumerado desde `ADR-004` a `ADR-028` durante la normalización documental de `v1.1.2 Onyx` para resolver colisión de numeración (ver [`README.md`](README.md)).

**Estado:** Aceptado  
**Fecha:** Octubre 2026  
**Autor:** SupraPDF Studio Core Team (`juacortesva@unal.edu.co`)  
**Contexto Técnico:** Integración con el Sistema Operativo (`ui/main_window.py` y `core/config.py`)  

---

## Contexto

Las aplicaciones desarrolladas con frameworks multiplataforma como Qt/PySide frecuentemente sufren de una experiencia desacoplada del sistema operativo anfitrión:
- Las ventanas personalizadas sin marco estándar (*frameless*) suelen perder el comportamiento nativo de **Aero Snap** (maximizado por arrastre hacia el borde superior, división en mitades o cuadrantes con las teclas `Win + Flechas`).
- Los diálogos y menús de contexto no aprovechan las capacidades de la barra de tareas de Windows, como las listas de tareas rápidas (**JumpLists** COM).
- Los saludos y datos de perfil en el dashboard suelen recurrir al nombre de la carpeta de usuario (`os.environ["USERNAME"]`), que a menudo es una abreviatura técnica truncada (ej. `juanc`) en lugar del nombre real del titular registrado en la cuenta de Windows / Microsoft.

---

## Decisión

Hemos decidido implementar **Integraciones Nativas de Bajo Nivel con la API Win32 de Windows mediante `ctypes`**:

1. **Gestión de Ventana Frameless y Aero Snap (`ui/main_window.py`):**
   - Se interceptan los mensajes nativos de la cola de eventos de Windows (`nativeEvent`) para responder al mensaje `WM_NCHITTEST`.
   - Se calculan bordes magnéticos de 8 píxeles para permitir el redimensionamiento fluido y el acoplamiento magnético a pantallas divididas (Aero Snap) preservando la estética moderna sin barra de título tosca.
2. **Extracción del Nombre de Pantalla Real (`core/config.py`):**
   - Se invoca directamente la función `GetUserNameExW` de `Secur32.dll` utilizando `ExtendedNameFormat.NameDisplay (3)` para consultar el nombre de display real registrado en Windows/Active Directory/Microsoft Account.
   - Se aplica un filtro heurístico que preserva exclusivamente los nombres de pila para el saludo en el dashboard de inicio (eliminando apellidos formales y preservando estructuras de 1 o 2 nombres de pila).
3. **Integración con JumpList COM de la Barra de Tareas:**
   - Se registra formalmente el identificador de modelo de usuario (`AppUserModelID = "SupraPDFStudio.App.1.0"`).
   - Se utiliza la interfaz COM `ICustomDestinationList` de Windows Shell para añadir tareas frecuentes ("Unir PDFs", "Dividir PDF", "Comprimir PDF", "Asistente IA") directamente al menú contextual del icono anclado en la barra de tareas.

---

## Consecuencias

### Positivas
- **Experiencia de Usuario de Primera Clase en Windows:** La aplicación se siente como un componente de software nativo de grado empresarial en Windows 10 y Windows 11.
- **Saludo Personalizado y Natural:** En lugar de saludar a un nombre de usuario de consola (ej. `juand`), el dashboard saluda cordialmente con el nombre real de pila (ej. `Juan David`).
- **Productividad Acelerada:** El usuario puede lanzar tareas específicas directamente desde la barra de tareas sin tener que navegar por la interfaz inicial.

### Desafíos y Mitigaciones
- **Dependencia de la Plataforma Windows:** Los llamados `ctypes.windll` son específicos de la plataforma Win32.
  - *Mitigación:* Todas las llamadas a APIs Win32 se envuelven en bloques de verificación de plataforma (`if sys.platform == "win32":`) con fallbacks seguros y transparentes que impiden excepciones si se evalúa en otros entornos.
