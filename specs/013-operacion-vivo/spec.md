# 013 Operación en vivo y simplificación del guardia

Propuesta del 13 de noviembre de 2026. Origen en conversación con el usuario. Implementación pendiente de aprobación conjunta del alcance, conforme al método SDD.

## Alcance

El guardia entra en Monitoreo, consulta cámaras, registra una visita con nombre declarado y celular, confirma o descarta alertas con evidencia y genera informes. Administración configura cámaras, zonas, turnos y destinatarios de SMS. Preservar acceso, CSRF, auditoría, accesibilidad y temas.

| ID | Regla y aceptación |
|---|---|
| RF-013-01 | Flujo del guardia centrado en Monitoreo, ficha de visita, revisión contextual y exportación. Sin configuración técnica en el recorrido operativo. |
| RF-013-02 | Administración agrega progresivamente cámaras por IP de celular mediante MJPEG local, hasta cuatro fuentes configuradas. Cada cámara tiene nombre, endpoint privado, habilitación, prueba de conexión, zonas y estado propios. Se puede empezar con una y agregar las restantes. Rechazar la quinta en servidor, incluso ante altas concurrentes. Cada canal mantiene captura, huecos y recuperación independientes. El objetivo de cuatro canales simultáneos requiere ensayo de inferencia en el equipo disponible. Direcciones y compatibilidad se prueban por dispositivo. |
| RF-013-03 | Cada visita nueva tiene plazo fijo de 7.200 s en servidor. Rechazar su alteración por petición manipulada. Contacto manual por estancia, etiqueta nombre declarado, límites de texto y teléfono internacional. Completar ficha conserva el inicio confirmado. |
| RF-013-04 | Turnos gestionados en ParkVision, con guardia, inicio y fin. Administración elige destinatario de SMS entre guardia de turno, por defecto, y autor del registro. Resolver huecos y superposición de turnos expresamente antes de habilitar envíos reales. |
| RF-013-05 | Al alcanzar 7.200 s, persistir alerta y solicitud de SMS deduplicada. Registrar destinatario autorizado y estado de envío. Una solicitud aceptada por proveedor no demuestra recepción en el teléfono. Reintentos y fallos requieren trazabilidad. Configuración real del proveedor y costo pendientes. |
| RF-013-06 | Borrado definitivo autorizado por el usuario de MP4 y sus zonas, detecciones, análisis, evaluaciones, sesiones, visitas y alertas dependientes. Mantener datos ajenos a esos videos y auditoría general. Inventario y recuperación comprobada antes de la operación. |
| RF-013-07 | Retirar código MP4 que quede sin uso mediante mapa de dependencias. Eliminar por grupos comprobables, conservando las migraciones históricas necesarias para reconstruir y actualizar esquemas. |
| RF-013-08 | Desconocido conserva hueco e inicio, exige revisión de continuidad y no acredita salida. Vencimiento administrativo y evidencia de permanencia se presentan por separado. |
| RNF-013-01 | Datos de contacto privados, sin teléfonos completos en URLs o auditoría general. Captura e inferencia fuera de peticiones Django. PostgreSQL como persistencia y coordinación. |

## Sustituciones

RF-006-03 y RF-007-12/13, y la parte editable de RF-011-04, pasan a plazo fijo para visitas nuevas. Se conserva su numeración y relato histórico. RF-012-05 y la organización de 010 se sustituyen por registro contextual desde Monitoreo. La autorización explícita de borrado sustituye la conservación operativa de historiales MP4 para los datos inventariados. El diseño vivo debe conservar sesiones previas ajenas a MP4 y sus plazos activos hasta cierre.

## Decisiones pendientes

Proveedor y presupuesto SMS, identificación de destinatario ante ausencia o solapamiento de turno y tratamiento de cambios de turno durante un reintento. Propuesta a validar: seleccionar destinatario al emitir el aviso y conservarlo durante reintentos, mostrando conflicto para resolución administrativa si el turno resulta ambiguo.

Cantidad aclarada por el usuario el 13 de noviembre: agregar progresivamente hasta cuatro celulares. El límite configurado expresa el alcance funcional. Medir la capacidad simultánea con inferencia antes de declararla validada.

Zonas aclaradas por el usuario en la misma conversación: cada cámara configura y conserva sus zonas de forma independiente. La administración define los contornos sobre la referencia de esa cámara. Una zona nueva en otra cámara se registra como independiente, aunque el ángulo sea distinto. No mostrar advertencias ni bloquear su creación por una supuesta coincidencia entre cámaras. La vinculación de una plaza física entre varias cámaras queda fuera de este incremento. Las métricas agregadas se etiquetan como zonas configuradas por cámara y no como plazas físicas únicas del recinto.

La propuesta anterior de sugerencia automática de plazas continúa pendiente. Este incremento requiere concretar su inclusión y validación antes de atribuir esa capacidad al detector de vehículos.

## Aceptación

Organización de Visitas confirmada posteriormente: sección propia para el guardia, con plazas de visitas, registro de nombre declarado/celular y consulta del plazo por estancia. Monitoreo mantiene cámaras y plazas del recinto con acceso directo a Visitas. Sustituye la propuesta de registro exclusivamente contextual de RF-013-01. Se conserva la relación fuente, plaza y estancia en servidor.

Demostración para defensa solicitada: perfil de ensayo explícito, habilitado por administración, con duración configurable en minutos y valor inicial de cinco minutos. El plazo abreviado pertenece solo a nuevas estancias de demostración y debe indicarse persistentemente en pantalla, avisos e informes. La operación real conserva 7.200 s en servidor. El perfil de demostración usa registros identificados y reloj real de ensayo, sin alterar ni reiniciar estancias operativas existentes. Evitar SMS reales desde el ensayo y mostrar el resultado simulado. Probar aislamiento entre perfiles, bloqueo de manipulación de duración operativa, vencimiento de ensayo y salida explícita del modo.

Diseño visual aprobado para probar por el usuario: azul sobrio principal, gris claro suave de día, gris carbón de noche y tarjetas claras de blanco cálido. Tipografía legible, distribución moderna, controles consistentes y ausencia de efectos decorativos intensos. Sustituye la elección cromática de 009, preservando su historia.

Tipos de plaza aclarados: residentes, visitas y accesible para personas con discapacidad. Visitas se identifica en amarillo y accesible en azul, con texto o icono además de color. El tipo es independiente del estado de ocupación. Mostrar «Libre», «Ocupada» o «Sin observación» mediante etiqueta e indicador separados del color de categoría, evitando que una plaza de visitas amarilla parezca una advertencia. La administración asigna el tipo. El plazo de visitas corresponde a la clasificación de visita. La incorporación del tipo accesible requiere cambio aditivo y compatibilidad con la clasificación actual.

Revisión aclarada por el usuario: «Descartar» registra falsa alarma con motivo breve y conserva aviso, evidencia y acceso desde historial autorizado. El guardia puede abrir avisos descartados y corregir una decisión accidental. Registrar cada decisión y corrección como acción nueva con actor, fecha, motivo y referencia a la decisión anterior. Conservar la decisión original y mostrar el estado vigente. Corrección transaccional con control de concurrencia y permisos revalidados. Confirmar, descartar o corregir no registra salida ni resuelve por sí mismo una falla técnica. Probar descarte, consulta posterior, rectificación y conservación íntegra de la evidencia.

Tamaño aclarado posteriormente: aviso flotante compacto en una esquina del contenido, sin columna lateral permanente ni pantalla completa. Mostrar resumen y dos acciones dentro de la tarjeta. Propuesta de ancho de escritorio de 320–380 px, limitada al espacio disponible en móvil, con texto legible y controles táctiles. Evidencia ampliada solo al solicitar detalle. Verificar que la posición permita seguir consultando las cámaras y que varias alertas se presenten de una en una con contador de pendientes.

Presentación aclarada por el usuario: mostrar las alertas en una ventana superpuesta, accesible desde cualquier pantalla con sesión abierta, con descripción breve, cámara/zona, fecha y evidencia disponible. Contenido desplazable y botones grandes «Confirmar alerta» y «Descartar alerta». Confirmar o descartar registra la decisión del guardia, sin cerrar la estancia ni registrar salida. Cerrar la ventana conserva el aviso pendiente. Encolar nuevas alertas sin sustituir una revisión en curso, conservar foco y ofrecer acceso por teclado. SMS permanece como canal solicitado, pendiente de proveedor, configuración y costo. La ventana funciona por sí misma durante esa transición.

Probar un guardia nuevo desde acceso hasta registro, revisión y PDF. Probar 7.199, 7.200 y 7.201 s, contacto tardío, segunda estancia sin herencia de contacto, corte y recuperación, permisos y peticiones manipuladas, cambios de turno, ausencia de destinatario, fallo y duplicación de SMS. Verificar restauración y borrado selectivo en copia PostgreSQL antes de datos operativos.
