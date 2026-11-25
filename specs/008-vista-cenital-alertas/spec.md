# 008 Vista cenital demostrativa de alertas

Propuesta del 20 de octubre de 2026 por solicitud del usuario en la plataforma de Monitoreo inteligente. Implementación autorizada por el usuario con «Sí» tras presentar estos documentos el 20 de octubre de 2026.

## Alcance

Acompañar cada revisión de alerta por zona con una imagen esquemática cenital (apariencia satelital demostrativa), vinculada al video y al instante de la alerta. Incluye alertas de presencia y plazos de estacionamiento. No representa una fotografía satelital ni una reconstrucción métrica certificada.

- RF-008-01: mostrar esquema junto al video original al consultar una alerta. Identificar fuente, zona, instante MP4 y origen manual/detección; una revisión registrada conserva ese contexto. No generar una imagen distinta por cada consulta ni alterar decisiones previas.
- RF-008-02: distinguir ocupado observado, libre estimado cuando existe evidencia temporal suficiente, y sin observación. Mostrar también espacios vacíos visibles; ausencia de detección o cobertura no equivale a libre. Mantener reglas de RF-007-02.
- RF-008-03: representar áreas techadas sin cubierta en el esquema. Interior no visible se trama como no verificable; no inventar vehículos, personas o espacios libres bajo techos. No deducir techos automáticamente de las cajas del detector.
- RF-008-04: cada elemento representado procede de geometría configurada y evidencia disponible en el instante de la alerta. Mostrar fotograma de referencia y leyenda. Sin calibración cenital, identificar distribución esquemática, sin afirmar distancias, orientación geográfica ni correspondencia métrica.
- RNF-008-01: generación local determinista mediante dibujo, sin inferencia remota ni servicios satelitales. Reutilizar permisos de fuente y evidencia en servidor; sin exposición de medios privados ni acceso anónimo.
- RNF-008-02: móvil, teclado, claro/oscuro y descripción textual equivalente. La ilustración ayuda a revisión humana; no confirma por sí misma el evento ni cambia la alerta.

## Aceptación prevista

Dos familias de alertas; varias plazas ocupadas/vacías/desconocidas; zona rectangular/poligonal; revisión histórica tras editar zona; techado sin observación; alerta manual explícita; ausencia de fotograma/detecciones; permisos y acceso directo. Comparar video y esquema con datos sintéticos conocidos, sin afirmar precisión sobre videos operativos.


## Contrato implementado y límites

SVG local determinista, sin modelos generativos ni servicios externos. Plazas de tamaño uniforme ordenadas por posición en el video: no conserva contornos, separaciones o medidas reales. Los colores describen vehículos; una marca independiente indica personas detectadas. La alerta de presencia abre un instante dentro de su intervalo (inicio + 2 s, limitado por el final) para respetar la confirmación temporal de ocupación; el video usa el mismo instante. El plazo de detección usa due_ms y la línea temporal histórica de la sesión.

Sin migraciones: se reutilizan snapshots de evaluación/sesión y detecciones privadas. En modo manual no existe historial fiable de cambios manuales ni correspondencia del reloj acelerado con fotogramas: se muestra no verificable y enlace al monitor. No se inventa una reconstrucción histórica. Las cubiertas se omiten en todos los símbolos; no existe configuración de techos ni inferencia de interiores. El estado libre sigue siendo una estimación del algoritmo existente, no una certificación de cobertura física.

Las zonas sin evaluación/snapshot no se reconstruyen. Deshabilitar una zona retira su evidencia al guardia. La imagen se produce al consultar la revisión y puede descargarse como SVG autenticado; no se guarda otro archivo de evidencia por visita ni se modifica la decisión humana. Aceptación del usuario sobre la interfaz y contraste con videos operativos pendientes.

## Extensión operativa posterior · 16-11-2026

RF-013-13/T-013-19 incorpora mapa vivo ajustable en Monitoreo mediante tabla propia. No reemplaza ni reconstruye retrospectivamente los esquemas de evidencia definidos aquí; las reglas históricas de 008 permanecen. Ver docs/MAPA_ESTACIONAMIENTO.md.
