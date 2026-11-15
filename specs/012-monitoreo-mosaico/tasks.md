# Tareas 012

## Autorización vigente · 09-11-2026

El usuario responde «Si» a la aprobación del alcance ampliado 012 + 011 (mosaico, dashboards por rol, Visitas aparte y cámara del celular). Tareas de implementación autorizadas; ejecución en curso. Se conservan abajo las notas de propuesta como historia. No implica aceptación del resultado ni autorización de publicación, mensajes externos o entrenamiento. Ensayo Android pendiente de dispositivo; respaldo/restauración antes de migración operativa obligatorios.

Antecedente previo a la aprobación, 09-11-2026: implementación pendiente de una aprobación del alcance conjunto 012 + 011. Las tareas siguientes no se autorizan por marcar casillas. La aclaración «Conservar visitas aparte y activar al reproducir» fija comportamiento, no constituye aprobación posterior de estos documentos.

| ID | Requisitos | Paso pequeño | Dependencia | Terminado cuando | Estado |
|---|---|---|---|---|---|
| T-012-01 | Todos | Inspeccionar contratos y redactar spec/plan/tareas/validación | Ninguna | Alcance, historia de reglas sustituidas y riesgos presentados | Completada: alcance aprobado |
| T-012-02 | RNF-012-02 | Ejecutar línea base contra PostgreSQL aislado y revisar flujos actuales | Aprobación | Resultados y fallos previos registrados con fecha, sin tocar datos operativos | Completada: 172 pruebas de línea base |
| T-012-03 | RF-012-01/02/07, RNF-012-01/03 | Mosaico y detalles compactos por fuente | T-012-02 | Cuatro fichas distintas, controles accesibles, selectores únicos, navegación sin cambios de reloj | Implementada y verificada en navegador |
| T-012-04 | RF-012-03/04/07, RNF-012-02 | Activación idempotente al reproducir | T-012-03 | Pruebas de doble play/dos pestañas, fallos, pausa/búsqueda/fin y manual anterior aprobadas; sin inferencia web | Completada: PostgreSQL concurrente y UI |
| T-012-05 | RF-012-05 | Restituir sección de visitas y compatibilidad de enlaces | T-012-02 | Registro/salida/historial funcionan fuera de Monitoreo, alertas/PDF/relojes conservados | Completada: backend y 26 capturas de Visitas |
| T-012-06 | RF-012-06, RF/RNF-011 | Integrar 011 en pasos: contrato de captura → modelos → worker → UI → avisos | T-012-02; tareas técnicas 011 según actualización de secuencia | Captura sintética, datos aditivos, permisos, tiempos reales y coordinación probados; no confundir fixture con cámara real | Implementada; fixture y smoke aprobados, Android pendiente |
| T-012-07 | Todos | Regresión PostgreSQL y navegador, medir mosaico, métricas y ambos orígenes | T-012-03/04/05/06/14 | Matriz de validation.md ejecutada con resultados y límites; capturas revisadas | Regresión 194 y UI aprobadas; zoom nativo/rendimiento/usabilidad pendientes |
| T-012-08 | RNF-012-02, RNF-011-03 | Ensayar recuperación y habilitar migración aditiva operativa | T-012-07 y respaldo privado restaurado/comparado | Datos anteriores conservados, migración comprobada y reversión funcional documentada | Completada: respaldo, restauración, comparación y migraciones aplicadas |
| T-012-09 | RF-012-06, RF/RNF-011 | Ensayar Android real con usuario | Endpoint local autorizado, red/dispositivo disponibles y T-012-08 | Imagen cambiante, corte/reconexión, ocupación/plazo observados y límites registrados; no sustituir por simulación | Pendiente: usuario aún sin app/endpoint Android |
| T-012-10 | Todos | Actualizar uso, decisiones, trazabilidad, estado y cierre | T-012-07/08/09 | Archivos, pruebas, pendientes, pasos de uso y reversión entregados; aceptación solo si el usuario la confirma | Documentación actualizada; aceptación y cierre físico pendientes |
| T-012-11 | RF-012-11, RNF-012-04 | Agregación de métricas de lectura y permisos por rol | T-012-02 | Fórmulas, snapshots, filtrado de fuentes, casos sin datos y respuestas guardia/admin probados | Completada: agregación de lectura y permisos probados |
| T-012-12 | RF-012-08/09, RNF-012-01 | Panel operativo, franja de métricas y estados rojo/verde/neutro | T-012-03/04/11 | Cuatro fichas siguen visibles; contadores, etiquetas, polígonos y tiempos coinciden | Implementada y verificada en ambos temas |
| T-012-13 | RF-012-10/11, RNF-012-04 | Panel de administración en Inicio | T-012-11 | Inventario/cobertura/gráfico por cámara/cola/actividad real con permisos y alternativa textual | Implementada y verificada por rol |
| T-012-14 | RF-012-08/09/10/11, RNF-012-04 | Integrar métricas con vivo y comprobar ambos roles | T-012-06/12/13 | Señal caducada desconocida, manual/MP4/vivo separados, alertas contadas sin mutación GET y recorrido UI comprobado | Implementada; frescura y métricas sintéticas probadas |

Archivos concretos por tarea en [plan](plan.md). T-012-06 referencia T-011-02 a 06, no duplica su implementación. T-012-07/08/09/10 registran evidencia conjunta con T-011-07/08. Si el dispositivo no está disponible, continuar tareas independientes y dejar el ensayo físico pendiente explícitamente; no marcar incremento completo.

Antecedente de la ampliación antes del «Si»: T-012-11 a 14 añaden dashboards y métricas solicitados. Se mantienen los IDs anteriores; T-012-07 requiere ahora su finalización, independientemente del orden numérico.
