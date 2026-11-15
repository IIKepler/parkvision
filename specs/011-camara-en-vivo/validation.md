# Validación 011

## Ejecución coordinada vigente · 09-11-2026

Implementación aprobada con 012 y verificada con fixtures en PostgreSQL/Edge e inferencia local de humo. Migraciones aditivas 0013/0014 aplicadas tras respaldo/restauración y comparación de 27 tablas/8.694 filas previas. [Resultados, comandos, incidencias y límites actuales](../012-monitoreo-mosaico/validation.md). No hubo cámara Android, corte/reconexión Wi-Fi, precisión de maqueta ni aceptación del usuario; falta app/endpoint del teléfono. Las notas inferiores son históricas y no sustituyen esta evidencia.

## 09-11-2026 · inspección de continuidad

Código actual main `21582c1`: sin módulos live, rutas MJPEG, modelos de vivo ni migración posterior a 0012. [012](../012-monitoreo-mosaico/spec.md) propone integrar esta capacidad dentro del rediseño de Monitoreo. No se probó dispositivo, red, captura ni inferencia; los RF/RNF y la matriz pendiente se mantienen. La aprobación única está pendiente y el ensayo físico se coordina con T-012-09. La revisión inicial aprobó pip check y manage.py check, que no validan vivo.

## 27-10-2026 · revisión documental

Inspección estática: AGENTS, README, método SDD, estado, alcance, trazabilidad, validación histórica, índice y spec/plan 007; modelos VideoSource/ParkingZone/ParkingPlayback, motor y vistas de plazas, detector local, comando analyze_videos, runlocal, rutas y plantilla Monitoreo. Se consultaron fuentes enlazadas en spec/plan para propuesta de conexión. Red local: supuesto pendiente de comprobar. La continuidad aclara «Sí, es posible que sí»; la selección afirmativa recibida en este chat tampoco prueba conectividad real.

No se ejecutaron tests funcionales, inferencia, cámara, entrenamiento, migraciones ni arranque/reinicio. No se instaló app Android ni se configuró endpoint. No hay evidencia de conexión real o reconocimiento de juguetes. Las pruebas históricas no validan esta capacidad. Aceptación: pendiente.

Comprobaciones documentales actuales: enlaces relativos de los cinco archivos 011 resueltos; IDs RF-011-01 a 08 y RNF-011-01 a 04 enumerados sin renumerar anteriores; `git diff --check` sobre índices/seguimiento sin errores, con aviso de normalización CRLF/LF en TRAZABILIDAD. Ese comando no comprueba archivos nuevos no rastreados. Cambios de esta revisión limitados a los cinco archivos 011, specs/README y entradas de estado/decisiones/trazabilidad; los diffs globales contienen trabajo previo y no se atribuyen a esta entrega.

## Matriz de comprobación pendiente

| Caso | Criterio | Tipo de evidencia requerida |
|---|---|---|
| Secciones MP4/vivo | Flujos, zonas, relojes y datos independientes | PostgreSQL y navegador |
| Red real | Imagen cambiante del Android; sin MP4 previo | Dispositivo real, app/versión y red registradas privadamente |
| Roles/secretos | Anónimo rechazado; guardia sin URL/geometría; CSRF y fuente deshabilitada | PostgreSQL, cliente HTTP, revisión de logs sin secretos |
| Endpoint | Rechazar destinos no admitidos, redirects, credenciales incrustadas y respuesta/tamaño inválidos | Capturador controlado y pruebas de formulario/worker |
| Ocupación | 2 s positivo/3 s vacío solo con inferencias frescas; clase persona no ocupa plaza | Reloj y detector controlados, geometrías conocidas |
| Desconexión | A 3 s unknown; no libre; sin falsos contornos sobre imagen antigua | Reloj controlado, corte Wi-Fi y parada de worker reales |
| Recuperación | Reinicia confirmación, descarta cola atrasada; historial y huecos conservados | Reinicio/corte, PostgreSQL |
| Permanencia/avisos | Inicio/cierre válidos, límite, deduplicación y revisión; hueco no acredita continuidad | Fronteras temporales, concurrencia, reloj alterado y recarga |
| Recursos | Worker único, GPU coordinada, web sin imports de inferencia, caché acotada | Prueba de procesos y medición local |
| Persistencia | Cerrar navegador/reiniciar no pierde historial ni autoactiva cámara detenida | PostgreSQL y navegador |
| Migración | Datos anteriores conservados y respaldo restaurable en otra base | Conteos/comparación y registro privado |
| Regresión | MP4, zonas, visitas, avisos, roles y PDF previos conservados | Suite pertinente accounts/operations con PostgreSQL |
| UI | Claro/oscuro, escritorio/móvil, teclado, foco y cero errores JS | Edge y revisión de capturas privadas |
| Maqueta | Resultado real por plaza con autos de juguete, cambios de luz/encuadre | Observaciones anotadas; fallos incluidos, sin afirmar precisión estadística |

Medir resolución, tasa lograda, edad de imagen/inferencia, tiempo de reconexión y carga del equipo en ensayo real. No declarar metas como resultados ni generalizar una demostración a piloto.
