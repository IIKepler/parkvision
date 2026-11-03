# ParkVision IA — nueve vistas del proyecto

Entrega: 27 de octubre de 2026. Proyecto real: `D:\ParkVisionIA`. Inspección estática del árbol local; no se modificó código funcional, no se accedió a bases, videos, pesos ni secretos.

## Orden recomendado

1. Arquitectura: acordar límites, separación web/visión y alcance MP4.
2. Componentes: identificar responsabilidades y dependencias.
3. Modelo de datos: fijar entidades, relaciones y snapshots.
4. Casos de uso: revisar actores y permisos.
5. Topología de comunicaciones: confirmar puertos, protocolos y rutas locales.
6. Infraestructura: distinguir runlocal de Compose y preparar despliegue.
7. Proceso principal: revisar el recorrido completo y decisiones humanas.
8. Control de permanencia: revisar reglas temporales y estados desconocidos.
9. Atención de fallas: cubrir lo implementado y acordar después el procedimiento de cámaras físicas.

La prioridad inicial es arquitectura → componentes → datos porque sustentan las demás vistas. Numeración de archivos conserva el listado solicitado.

## Artefactos y controles

| Vista | Modo Archify | HTML | Recibo final |
|---|---|---|---|
| Arquitectura | architecture | [09-arquitectura/09-arquitectura.html](09-arquitectura/09-arquitectura.html) | [recibo](09-arquitectura/09-arquitectura.finalize-summary.json) |
| Componentes | architecture | [05-componentes/05-componentes.html](05-componentes/05-componentes.html) | [recibo](05-componentes/05-componentes.finalize-summary.json) |
| Modelo de datos | architecture | [06-modelo-datos/06-modelo-datos.html](06-modelo-datos/06-modelo-datos.html) | [recibo](06-modelo-datos/review-2/06-modelo-datos.finalize-summary.json) |
| Casos de uso | architecture | [04-casos-uso/04-casos-uso.html](04-casos-uso/04-casos-uso.html) | [recibo](04-casos-uso/04-casos-uso.finalize-summary.json) |
| Topología de comunicaciones | architecture | [07-topologia/07-topologia.html](07-topologia/07-topologia.html) | [recibo](07-topologia/07-topologia.finalize-summary.json) |
| Infraestructura | architecture | [08-infraestructura/08-infraestructura.html](08-infraestructura/08-infraestructura.html) | [recibo](08-infraestructura/08-infraestructura.finalize-summary.json) |
| Proceso principal (equivalente a BPMN) | workflow | [01-bpmn/01-bpmn.html](01-bpmn/01-bpmn.html) | [recibo](01-bpmn/01-bpmn.finalize-summary.json) |
| Control de permanencia | workflow | [02-permanencia/02-permanencia.html](02-permanencia/02-permanencia.html) | [recibo](02-permanencia/review-2/02-permanencia.finalize-summary.json) |
| Atención de fallas (procesamiento MP4) | workflow | [03-fallas-camara/03-fallas-camara.html](03-fallas-camara/03-fallas-camara.html) | [recibo](03-fallas-camara/review-2/03-fallas-camara.finalize-summary.json) |

Resultado actual: 9/9 con `validate`, `deliver`, `check` estricto y `browser-check` aprobados en perfil showcase. SHA-256 de los candidatos y HTML contrastados con sus recibos al empaquetar. `validacion.json` reúne las rutas y resultados. No se solicitaron capturas ni se hizo revisión perceptual; no se afirma revisión visual manual. No se repitieron pruebas funcionales del proyecto.

## Identidad y trazabilidad

HEAD del proyecto antes de esta entrega: `089a4d69d13273495a411ba6b5cbaabb0e387aed`. El árbol tiene cambios locales; no se atribuyen al HEAD. Se copió una selección de archivos fuente y documentación a `evidence/`, con hashes en `snapshot.json`. Esa copia tiene Git propio y commit local `d0e3dfdb80b1815dd106746fea17a226fd12675d`. El origin conserva la identidad del proyecto, pero este commit de evidencia NO existe necesariamente en GitHub y no se publicó. Los diagramas usan `link_mode: local-only`.

Cada nodo contiene referencias a archivo y línea de esa instantánea. El validador comprueba fuentes contra ese commit; esto verifica ubicación e integridad, no demuestra por sí solo cada interpretación. La tabla siguiente aporta las llamadas y condiciones de las relaciones.

## Relaciones y condiciones verificadas

| Vista | Evidencia y significado |
|---|---|
| Arquitectura / topología | `runlocal.py:79-106`: crea procesos web y YOLO; `settings.py:71-83`: PostgreSQL configurable; `analysis.py:70-95`: encola con permisos; `vision.py:109-132`: toma trabajos y escribe muestras; `vision.py:134-228`: lee MP4 y procesa; `video.py:187-224`: entrega rangos privados. |
| Componentes | `config/urls.py`: rutas a módulos; `accounts/permissions.py:7-17`: permiso admin; `analyze_videos.py:60-91`: ejecuta evaluaciones e inferencia; `notifications.py:65-69`: observa visitas; `zone_views.py:316-339` llama al constructor PDF. Las flechas de solicitud de análisis representan cola persistente, no llamada HTTP al worker. |
| Infraestructura | `runlocal.py:44-106`: host local y procesos; `compose.yaml`: db/web, HTTPS 8443, volúmenes y red interna. Compose no declara worker. Es configuración, no inventario de hardware ni estado actual. |
| Casos de uso | `accounts/models.py:12-29`: roles; `analysis.py:70-95`, `video.py:39-75`, `zone_views.py:103-147`: gestión admin; `visit_views.py:245-350`: registro/salida/reconocimiento; `zone_views.py:342-391`: límite permitido a guardia; `zone_views.py:226-339`: alertas/PDF según visibilidad. El administrador también dispone de los casos agrupados bajo Guardia/administrador. |
| Datos | `operations/models.py` y `accounts/models.py`; `relaciones-datos.md` enumera TODAS las relaciones declaradas por esos modelos, incluida nulabilidad, cardinalidad y on_delete. El diagrama muestra una selección de relaciones. `diccionario-datos.md` contiene campos y restricciones declaradas. |
| Proceso principal | `video.py:39-70`: alta MP4; `analysis.py:70-95`: solicitud; `vision.py:134-228`: inferencia; `analyze_videos.py:87-91`: encola zonas al completar; `zones_engine.py:87-184`: intervalos/alertas; `notifications.py:65-136`: feed; `zone_views.py:248-339`: revisión y exportación. |
| Permanencia | `parking_views.py:63-87`: creación y snapshot; `parking.py:25-50`: confirmación ocupado 2 s/libre 3 s y huecos desconocidos; `parking.py:60-104`: transición, vencimiento y avance; `parking_views.py:88-119`: control de versión/configuración y saltos; `parking_views.py:157-170`: reconocimiento. En desconocido conserva started; no se declara plaza libre. |
| Fallas | `notifications.py:34-61`: queued/running sin resultado >30 s genera stalled; failed genera aviso propio; se deduplica por análisis/tipo; stalled se resuelve por progreso posterior o fin del estado activo. `notifications.py:169-185`: reconocer solo registra atención y auditoría. `vision.py:218-228`: error del análisis; no detección de caída física. |

## Hechos, propuestas y lagunas

- Implementado según código: MP4 privado, YOLO separado, PostgreSQL, zonas, avisos revisables, plazas estimadas, visitas manuales, PDF por análisis y roles admin/guardia.
- Dos subsistemas temporales: ParkingPlayback/ParkingExpiry para plazas y SimulationSession/Visit/VisitAlert para visitas de entrada. No se equiparan ni se infieren salidas de visitas. En visitas el aviso se crea con posición > due_ms; plazas vencen con reloj >= límite.
- No implementado/validado: RTSP, pérdida de imagen de cámara física, ocupación certificada, reservas reales, sitio piloto y precisión medida.
- Propuesta pendiente, sin implementación autorizada por estos dibujos: diagnóstico de cámara física, responsable técnico, escalamiento y comprobación de recuperación. No se inventan SLA, canales de contacto ni protocolos físicos.
- Desconocidos: inventario de cámaras/red, VLAN, switches, direccionamiento físico, recursos CPU/GPU disponibles y estado vivo de los servicios. Puertos de la vista local son valores por defecto, no lecturas de .env.

## Límites de notación

Archify instalado admite architecture, workflow, sequence, dataflow y lifecycle. Sus esquemas no ofrecen BPMN 2.0, UML formal ni ER con atributos/crow-foot. Por eso: proceso y atención son flujos por carriles; casos de uso son mapa de capacidades; componentes son módulos lógicos; datos es una vista lógica con cardinalidades y anexos exhaustivos. No se entregan archivos .bpmn/.uml ni se afirma conformidad formal. No representan un modelo ejecutable de procesos.

La interfaz fija del visor y html lang tienen fallback inglés; los títulos, nodos y explicaciones están en español. Cada HTML es autónomo y ofrece controles de tema y exportación del visor. No se verificaron exportaciones de imagen/video.

## Reproducir validación

Desde `D:\ParkVisionIA`, ejecutar por candidato el CLI instalado:

```powershell
node C:/Users/keple/.agents/skills/archify/bin/archify.mjs finalize <architecture|workflow> <carpeta>/candidate.json <carpeta>/<nombre>.html --repo-root .archify/suite-parkvision-20261027-120000/evidence --quality showcase --out-dir <carpeta>/review-nueva --json
```

Conservar los candidatos finales; build.py y refine.py registran autoría y refinamiento, no son necesarios para abrir ni comprobar las entregas. Una nueva entrega debe usar carpeta nueva de evidencia del navegador.

Archify detectó actualización 3.0.1 → 3.2.0. No se actualizó el skill. Notas: https://github.com/tt-a1i/archify/releases/tag/v3.2.0.