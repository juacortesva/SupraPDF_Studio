# RNF-001: Aislamiento Total Fuera de Red y Cero Telemetría (Air-Gapped Isolation)

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RNF-001-AIR-GAPPED-ISOLATION |
| **Módulo / Subsistema** | Arquitectura Global / Blindaje de Red |
| **Tipo de Requisito** | No Funcional / Privacidad & Seguridad |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | Todo el código base (`core/`, `ui/`, `utils/`) |

## 1. Declaración del Requerimiento
El sistema DEBE operar con una política estricta de aislamiento de red del 100% (Zero-Telemetry / Air-Gapped), prohibiendo de forma categórica la inclusión de SDKs analíticos externos, la apertura de sockets de red salientes no solicitados, o el envío de documentos, fragmentos de texto o metadatos de usuario a servidores en la nube, garantizando plena operatividad en máquinas sin conexión física a Internet.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Estación de trabajo conectada o desconectada de Internet.
* **Restricciones Técnicas de Arquitectura:**
  1. Queda estrictamente prohibida la importación de módulos o librerías de analítica (Sentry, Google Analytics, Firebase, Mixpanel, Segment).
  2. Todas las funciones de procesamiento documental (conversión, cifrado, NLU, compresión, foliado) deben resolverse mediante motores C++ nativos en el host local (`PyMuPDF`, `pikepdf`, `Pillow`, `openpyxl`, `python-docx`).
  3. No se permite la descarga dinámica de modelos o diccionarios en tiempo de ejecución; todos los recursos lingüísticos y modelos neuronales deben estar pre-empaquetados en la distribución local.
  4. Los hipervínculos externos (como enlaces a GitHub o soporte) solo se activan mediante invocación deliberada del navegador predeterminado del sistema operativo (`QDesktopServices.openUrl`) por clic del usuario, sin que el binario de SupraPDF Studio interactúe con el tráfico de red.
* **Salidas y Postcondiciones:**
  * Auditoría de red nula: cero paquetes emitidos en capturas Wireshark durante el ciclo completo de vida del proceso.

## 3. Manejo de Excepciones y Casos Borde
* **Entornos corporativos con cortafuegos estrictos (Deny All Outbound):** La aplicación inicia y opera sin emitir advertencias de bloqueo de firewall ni requerir excepciones de red.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Auditoría de red en procesamiento confidencial):**
  * **GIVEN:** La aplicación ejecutándose bajo monitoreo de Process Monitor y Wireshark.
  * **WHEN:** El usuario fusiona, cifra y procesa con el Asistente IA un documento de 100 páginas.
  * **THEN:** El analizador de red registra exactamente 0 paquetes salientes generados por `SupraPDF_Studio.exe`.
* **Escenario 2 (Ejecución en máquina aislada tipo Air-Gap):**
  * **GIVEN:** Una estación de trabajo sin tarjeta de red habilitada.
  * **WHEN:** Se inicia la suite y se ejecutan conversiones complejas.
  * **THEN:** La aplicación opera con rendimiento nominal al 100% sin pausas por timeouts de conexión.

## 5. Trazabilidad de Código
* Clases / Funciones core: Arquitectura Offline-First documentada en [`docs/adr/ADR-025-offline-first-architecture.md`](../../adr/ADR-025-offline-first-architecture.md) *(antes `ADR-001`)*
* Políticas legales: [`PRIVACY.md`](../../../PRIVACY.md), [`SECURITY.md`](../../../SECURITY.md), [`docs/legal/TERMS_AND_PRIVACY.md`](../../legal/TERMS_AND_PRIVACY.md)
