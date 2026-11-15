# 010 · Visitas simples dentro de Monitoreo

Revisión 09-11-2026: el usuario solicita conservar Visitas aparte. [012](../012-monitoreo-mosaico/spec.md) propone sustituir la ubicación de RF-010-01/05, con sección propia, preservando formularios, URLs, datos, relojes y permisos. Pendiente de aprobación de implementación; la integración histórica siguiente sigue describiendo el código actual.

21-10-2026. Alcance autorizado con «dale» tras presentar la integración en Monitoreo. Origen: el usuario solicita simplificar las pantallas de Entradas y visitas o integrarlas con otro panel y pide recomendar la mejor opción. Aceptación visual final pendiente.

## Solución propuesta

Integrar el acceso operativo a visitas dentro de Monitoreo de la cámara seleccionada. Retirar el acceso separado «Entradas y visitas» del lateral. Conservar registros, URLs históricas, auditoría, permisos y exportación existentes. No convertir registros manuales de ingreso en ocupación automática de plazas ni asociar identidad entre cámaras.

- RF-010-01: sección compacta «Visitas» en Monitoreo; mostrar primero visitas activas con zona, ingreso, tiempo restante/estado y acción Registrar salida. Historial en apartado plegable.
- RF-010-02: «Registrar visita» abre un panel accesible con observación seleccionada, evidencia y duración (cantidad/unidad juntas), confirmación humana y Guardar/Cancelar. Mostrar candidatos a ingreso solo al solicitar registro; no desplegar todos los pasos por defecto.
- RF-010-03: datos de sesión, análisis, tracking, milisegundos y autoría en «Ver detalles». Mantener visibles origen grabado, incertidumbre que exige confirmación, errores y fin de observación cuando afecten la decisión.
- RF-010-04: interfaz informa qué reloj gobierna visitas. La integración visual no sincroniza silenciosamente reloj de plazas y SimulationSession. Si se requiere revisar un ingreso con reloj independiente, abrir una vista de revisión contextual con control explícito; no crear sesiones ni avanzar tiempos mediante GET.
- RF-010-05: listas antiguas y detalle directo permanecen accesibles para historial/enlaces existentes, con presentación compacta y retorno al contexto de cámara. Pantallas previas dejan de ser el recorrido principal.
- RNF-010-01: conservar validación de servidor, CSRF, permisos, revisiones de zona, bloqueo de doble registro, versiones de sesión, alertas persistidas y semántica revisar != salida.
- RNF-010-02: teclado/Escape/retorno de foco, móvil y ambos temas. No inferir visitas de personas ni identidad de vehículos por número de seguimiento.

## Aceptación

Una cámara con análisis apto permite abrir visitas, registrar ingreso confirmado y cerrar visita desde su contexto. Vista inicial sin lista extensa de pasos ni IDs técnicos. Reloj aplicable y fin de observación comprensibles. Cámara no apta muestra un único mensaje con siguiente acción, no catálogo de análisis antiguos. Historial, PDF y permisos preservados. Sin eliminación de registros ni migración prevista.

Actualización 09-11-2026: RF-010-01/05 sustituidos solo en ubicación por 012 aprobado. Visitas funciona en sección propia; formularios, revisión, salida y reloj independiente conservados. Runner Edge adaptado: 26 capturas sin errores JS; no representa aceptación del usuario.
