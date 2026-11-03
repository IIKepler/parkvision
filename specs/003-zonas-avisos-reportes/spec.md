# 003 Zonas, avisos y reportes

Documentada el 10 de octubre de 2026, base `089a4d6`. **Retrospectiva** de las solicitudes sobre zonas, alertas, PDF y panel superpuesto. No autoriza implementar eventos pendientes.

## Necesidad y alcance

Revisar presencia en áreas delimitadas de MP4 y recibir avisos sin permanecer en Monitoreo. Incluye reglas configuradas, revisión humana, historial y PDF por análisis. Excluye visitas/autorizaciones verificables, desconexión de cámara en vivo, aviso con navegador cerrado, reservas, identidad y certificación de ocupación.

## Actores, datos y reglas

Administrador configura/evalúa zonas. Administrador y guardia consultan y revisan alertas permitidas; el guardia solo accede a fuentes y zonas habilitadas. Anónimos no consultan evidencia ni exportan. Servidor comprueba permisos, método y CSRF, no solo visibilidad del menú.

`ParkingZone` conserva rectángulo normalizado, regla, restricción y revisión; `ZoneEvaluation` conserva snapshot y análisis; `PresenceAlert` registra intervalo y revisión; `ProcessingAlert` registra motivo, fecha, resolución y reconocimiento. El centro de una caja determina pertenencia. No se sigue la identidad del objeto: objetos sucesivos pueden acumular presencia. Los tiempos visuales son del MP4, no horas reales del recinto.

## Requisitos y criterios

| ID | Comportamiento existente | Criterios observables |
|---|---|---|
| RF-003-01 | Configurar rectángulos y conservar revisiones | Geometría inválida/fuera del video se rechaza; modificación conserva snapshot anterior y requiere evaluación de la revisión correspondiente; guardia no modifica |
| RF-003-02 | Evaluar presencia sin inventar disponibilidad | Muestras vacías/ausentes cortan intervalos; detección fuera de zona no cuenta; cero detecciones se presenta sin conclusión de espacio libre; evaluación no duplica alertas |
| RF-003-03 | Distinguir vehículo/persona en restricción activa | Persona más de 5 s y vehículo más de 30 s generan aviso de revisión con tono; no basta estar exactamente en el límite; restricción inactiva no activa esa regla; sin clase persona disponible no se inventan resultados; autorización no comprobable no se llama infracción |
| RF-003-04 | Registrar fallos técnicos observados | Más de 30 s sin resultados en trabajo solicitado produce aviso sonoro; fallo de archivo/proceso muestra motivo sin tono; deduplicación por tipo/análisis y resolución al recuperar resultados |
| RF-003-05 | Mostrar avisos en panel superpuesto | Cerrado al entrar, campana y contador; nueva alerta abre sin robar foco; X/Escape/clic fuera cierran sin reconocer; repetición del mismo aviso no reabre; sonido necesita habilitación del navegador |
| RF-003-06 | Revisar y conservar historial salvo eliminación confirmada | Confirmar/descartar con responsable/fecha/nota; revisión visual previa no se sobrescribe; reconocer aviso técnico no lo borra. Excepciones: eliminación confirmada de cámara RF-002-06 o zona RF-003-09 borra su historial; desactivar lo conserva |
| RF-003-07 | Exportar PDF privado por análisis | Incluye fuente, modelo/hash, zonas, intervalos, revisión y límites; filtros inválidos se informan; texto se escapa y varias páginas siguen legibles; sin alertas no significa libre |
| RNF-003-01 | Preservar permisos y límites de validez | URL directa de fuente oculta no expone datos al guardia; POST/CSRF para mutaciones; PDF y pantalla distinguen simulación de terreno; sin intrusos, robos, accidentes ni infracciones inferidas por cajas |

## Eliminación de zona (13 de octubre de 2026)

RF-003-09: solicitud de botón para eliminar una zona; el usuario eligió explícitamente «Borrar la zona y su historial, mostrando una confirmación explícita». Alcance autorizado: solo administrador, enlace desde Zonas y confirmación con checkbox obligatorio y POST/CSRF. GET, cancelar o POST sin confirmar no borran nada. Se eliminan todas las revisiones de evaluación y alertas (incluidas notas y revisiones humanas) de esa zona, rectangular o poligonal. No se borran cámara, archivo MP4, análisis, detecciones, avisos técnicos ni otras zonas. Se conserva la auditoría, incluida una acción de eliminación con identificadores y cantidades, sin copiar notas privadas. Los PDF ya descargados no se modifican; los nuevos dejan de incluir la zona eliminada. Excepción explícita a RF-003-06.

Operación transaccional: un fallo revierte el borrado completo. Coordinar con el procesador para que una evaluación en curso no recree alertas eliminadas. No eliminar zonas operativas durante las pruebas. Recuperar una eliminación confirmada requiere un respaldo anterior; no existe deshacer.

## Casos operativos pendientes

Los avisos técnicos se registran al consultar desde una sesión abierta; no garantizan capturar el instante del fallo con todas las páginas cerradas. El polling de 5 s puede retrasarse en segundo plano. Pausar un MP4 no activa desconexión de cámara. No hay módulo de visitas para comprobar permanencia máxima ni registros que acrediten autorización individual.

## Polígonos (13 de octubre de 2026)

Solicitud: delimitar zonas adaptadas al ángulo de cámara, no solo rectángulos. El usuario aprobó el comportamiento con «Dale» el 13 de octubre y autorizó explícitamente respaldo y aplicación operativa. Implementado y verificado; migración 0009 aplicada tras respaldo.

RF-003-08: mantener el modo Rectángulo y añadir Polígono. Cada clic/toque coloca un vértice; cerrar la figura con una acción explícita; arrastrar vértices para ajustar, deshacer el último punto durante el trazado y empezar de nuevo sin guardar. Límite: 3 a 20 vértices, sin lados cruzados, puntos repetidos ni área nula. Coordenadas relativas al fotograma, no a sus bandas negras; mantener forma al redimensionar. Permitir ajustar coordenadas con controles accesibles sin depender exclusivamente de arrastrar.

La evaluación debe usar el polígono real, no su rectángulo envolvente. Se conserva la regla actual de pertenencia del centro de la caja (incluido el borde), clases y umbrales temporales. No se implementan seguimiento, identificación, nuevas reglas de alertas ni entrenamiento. Cada evaluación conserva la forma de esa revisión; modificar una zona no redibuja ni reinterpreta alertas antiguas. PDF y vista de evidencia distinguen rectángulo/polígono sin afirmar mejora medida de precisión YOLO.

Compatibilidad: zonas, evaluaciones y alertas rectangulares existentes siguen válidas y sin borrado. Solo administradores crean/editan. Cancelar no modifica la zona persistida. Al guardar una modificación se mantiene el flujo existente de revisión y evaluación. RF-003-01/02/06/07 y RNF-003-01 permanecen aplicables.

Criterios de aceptación: crear figuras de perspectiva y de más de cuatro vértices; editar/reabrir sin deformación; rechazar geometrías inválidas en servidor; excluir detecciones dentro del rectángulo envolvente pero fuera del polígono; preservar snapshots previos y permisos; validar móvil/escritorio, claro/oscuro y PDF. Evidencia ejecutada en validation.md; aceptación personal y validación de campo pendientes.

Conservar contratos de video/análisis de 002 y acceso/tema de 001. No confundir el umbral configurado de presencia general con los límites estrictos de las reglas restringidas. Usabilidad con guardias y exactitud de eventos en terreno siguen pendientes. [Plan](plan.md), [tareas](tasks.md), [validación](validation.md); aceptación formal de esta spec pendiente.

## Selección y eliminación múltiple · 20-10-2026

RF-003-10: solicitud directa del usuario de seleccionar varias zonas y eliminarlas. Solo administrador; casillas grandes y selección de esta página (no otras páginas ni filtros). Mostrar cantidad, nombres/cámaras y advertencia de pérdida de evaluaciones, alertas, visitas y participación en sesiones antes de confirmar. POST/CSRF, confirmación explícita y selección firmada vinculada al usuario, válida 30 minutos; modificación de nombres/revisión/selección requiere volver a revisar. Borrado conjunto atómico o ninguno, conserva cámaras, videos, detecciones y zonas no elegidas. Auditoría por zona usando lógica RF-003-09. Sin borrado de datos operativos en ensayos; sin migración.
