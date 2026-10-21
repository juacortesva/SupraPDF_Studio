# ADR-007: Arquitectura del Panel de Inicio (Home Dashboard) con Acceso Rápido y Resunción de Tareas

**Estado:** Aceptado  
**Fecha:** 2026-10-20  
**Autor:** Juan Cortés  
**Contexto Técnico:** Arquitectura de Navegación, Experiencia de Usuario (UX) y Dashboard Principal  

---

### Contexto y Problema
En versiones preliminares, SupraPDF Studio abría directamente la primera herramienta de manipulación (`MergePanel`) al iniciar. Aunque funcional, este enfoque presentaba limitaciones ergonómicas para una suite empresarial integral:
1. **Falta de un Punto Central de Bienvenida:** No existía una pantalla principal que diera la bienvenida al usuario, presentara el estado de la aplicación ni permitiera una visión global de las capacidades del sistema.
2. **Fricción para Retomar Trabajos:** Los usuarios que cerraban la aplicación no contaban con un acceso directo en un solo clic a sus últimos archivos procesados, obligándolos a reabrir el Explorador de Windows o la carpeta de descargas.
3. **Visibilidad de la Seguridad:** En entornos de datos sensibles, los analistas y auditores valoran una confirmación visual continua del estado de aislamiento y privacidad local.

---

### Decisión de Arquitectura
Diseñar e implementar el **Panel de Inicio (`HomePanel`)** en `ui/panels/home_panel.py` como el módulo raíz (`index = 0`) del `QStackedWidget` y la barra lateral de navegación:
1. **Saludo Contextual Dinámico:**
   - Cálculo automático según la hora del día en el endpoint local (Mañana: 05:00-11:59, Tarde: 12:00-18:59, Noche: 19:00-04:59), personalizando la experiencia corporativa.
2. **Colección de Splash Quotes tipo Minecraft:**
   - Almacenamiento de frases inspiradoras y ligeras en los diccionarios de internacionalización `locales/*.json` (*"¡Sin marcas de agua!"*, *"100% Privado y Offline"*, *"Tus PDFs nunca abandonan tu PC"*, *"¡Más rápido que un rayo!"*).
   - Selección pseudoaleatoria en cada carga y rotación interactiva al hacer clic sobre el botón de la frase.
3. **Insignia Vectorial de Seguridad Encapsulada:**
   - Distintivo visual con icono vectorial `fa5s.shield-alt` y color Verde Verdant (`#22C55E`) con la leyenda: *"Procesamiento Local Encapsulado • Nivel de Seguridad 100%"*, confirmando la soberanía de los datos.
4. **Grilla de Accesos Rápidos (`QuickActionCard`):**
   - 8 tarjetas interactivas dispuestas en cuadrícula responsiva de 2 columnas, con contenedores de iconos vectoriales QtAwesome, títulos legibles, descripciones de una línea y transiciones hover con borde `#22C55E`.
   - Al hacer clic, emite la señal `navigate_requested(target_index)`, permitiendo el salto instantáneo a Unir (1), Dividir (2), Comprimir (3), Seguridad (4), Organizar (5), Conversiones (6), Editor Visual (7) o Asistente IA (9).
5. **Sección de Actividad Reciente y Resunción de 1 Clic:**
   - Integración con `HistoryRepository` para consultar los últimos 5 registros (`history_repo.get_history(5)`).
   - Renderizado de filas (`RecentActivityItem`) con icono por tipo de herramienta, nombre de archivo truncado con tooltip completo, marca temporal, badge de estado (`SUCCESS`) y botones de acción rápida para abrir el archivo o la carpeta contenedora mediante `os.startfile` / `QDesktopServices`.
6. **Navegación Bidireccional hacia Home:**
   - El contenedor del logo y título en la barra superior (`AntigravityDualHeader`) se transformó en un botón interactivo (`btn_logo_home` y `btn_floating_icon`) con cursor de mano que retorna inmediatamente al `HomePanel` desde cualquier módulo.

---

### Consecuencias

#### Positivas:
- **Mayor Productividad y Retorno de Inversión (ROI):** Reducción de clics para reanudar documentos recientes y visibilidad inmediata de todos los módulos.
- **Identidad de Marca Reforzada:** Las splash quotes y la insignia de privacidad refuerzan la propuesta de valor: un software ágil, sobrio y 100% desconectado.
- **Navegación Coherente:** El usuario siempre cuenta con una referencia clara de inicio tanto en la barra lateral como en el encabezado.

#### Negativas / Mitigaciones:
- **Desplazamiento de Índices en el Stack:** La inserción de `HomePanel` en el índice 0 desplazó los índices de todas las herramientas anteriores en una posición (`Merge`: 0 → 1, `Compress`: 2 → 3, etc.).
- *Mitigación:* Se actualizó `MainWindow.TOOL_INDEX_MAP`, el arreglo `Sidebar.TOOLS` y los atajos del buscador rápido (`Ctrl+K`), manteniendo perfecta sincronización y compatibilidad con JumpList.
