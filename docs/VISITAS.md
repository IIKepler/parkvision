# Entradas y visitas en MP4

## Interfaz simplificada · 21-10-2026

La operación principal está en **Monitoreo → seleccionar cámara → Visitas**. Se retiró la opción lateral independiente. Sin sesión, **Habilitar visitas** crea una mediante POST cuando la cámara tiene análisis con seguimiento y zonas de entrada evaluadas; si falta preparación se muestra una indicación única. Las URLs anteriores permanecen para historial/enlaces guardados.

La revisión muestra un solo video y un reloj de visitas. **Registrar visita** abre las observaciones de vehículos disponibles hasta ese instante; **Seleccionar vehículo** abre un formulario compacto con evidencia, cantidad/unidad y confirmación. Las visitas activas muestran zona, ingreso y tiempo/estado. **Revisar** permite reconocer avisos y confirmar la salida; el historial y los datos técnicos quedan plegados. En móvil, cada fila se muestra como ficha.

El reloj de visitas sigue siendo SimulationSession y el de plazas ParkingPlayback: cambiar de pestaña no los sincroniza ni detiene automáticamente. Usa **Pausar reloj** para detener visitas antes de revisar con calma. Los controles nativos del video solo inspeccionan imagen. **Ajustar tiempo y sesión** permite avance y archivo explícitos. Registrar salida utiliza el tiempo vigente del servidor, no el fotograma que se está inspeccionando; conserva autoría y confirmación. Reconocer aviso nunca registra salida.

No se borran registros ni se asocian vehículos entre cámaras. Las observaciones técnicas de personas y vehículos permanecen en un apartado secundario paginado. [Spec 010](../specs/010-visitas-simplificadas/spec.md).

Incremento 006, 14 de octubre de 2026. Requiere migración 0011, dependencia de visión `lap==0.5.13`, web y procesador actualizados. No conecta cámaras reales ni identifica personas o matrículas.

## Flujo del guardia y administrador

1. El administrador crea o edita una zona en **Zonas** y marca **Zona de entrada**. Conserva rectángulos y polígonos; es independiente de su regla de presencia/restricción.
2. Solicita un análisis nuevo del MP4 para obtener IDs de seguimiento. Los análisis antiguos sin tracking permanecen disponibles para sus reportes y alertas, pero no sirven para registrar pasos. Las zonas activas se evalúan al completar el análisis; una zona añadida después requiere evaluación sobre ese análisis.
3. En **Entradas y visitas**, abre una sesión del análisis que tenga todas las zonas de entrada activas evaluadas. La sesión empieza en 00:00:00 y conserva las revisiones de zona utilizadas.
4. Inicia el reloj o avanza hasta una posición. Se muestran pasos observados hasta ese momento, distinguiendo persona y vehículo. «Observado dentro» no acredita un cruce: requiere confirmación humana.
5. Selecciona **Marcar como visita** en un vehículo. Revisa su video/fotograma, indica duración en **Minutos** u **Horas** y confirma el ingreso. Se admiten decimales equivalentes a segundos enteros, por ejemplo 0,5 horas; no cero, negativos ni valores no finitos.
6. El límite se calcula desde el instante de entrada, no desde el momento de registrar. Registrar tarde puede producir aviso inmediato. Al superarlo aparece un aviso visual sin sonido en la campana superpuesta, también fuera de Monitoreo con sesión abierta. «Requiere revisión» no afirma infracción ni presencia actual.
7. **Marcar aviso como revisado** retira el pendiente, pero no cierra la visita. Confirma **Registrar salida** únicamente cuando hayas verificado la salida; guarda el tiempo actual del reloj MP4 y tu usuario.
8. Exporta el PDF habitual del análisis para incluir sus visitas y avisos. Cerrar la simulación la congela y conserva historial; iniciar otra crea una sesión independiente.

## Qué tiempo cuenta

El reloj de simulación es compartido entre pestañas y guardias. **Pausar reloj** congela plazos; **Iniciar reloj** avanza a 1x aunque navegues a otra pantalla. **Aplicar avance** solo permite avanzar, comprobando plazos cruzados. Un comando desactualizado de otra pestaña se rechaza, no sobreescribe el reloj.

Los controles nativos del video permiten inspeccionar imagen, pero no modifican por sí solos el reloj compartido. Para congelar las visitas se usa **Pausar reloj**. Una falla visual/de red se muestra como advertencia y no equivale a salida. Sin conexión no se garantiza aviso inmediato; se comprobará al recuperar comunicación. Con el navegador cerrado no hay notificaciones; al volver se observa el reloj persistido, siempre limitado al final del archivo.

Si el video termina antes del plazo, se muestra **Fin de observación**. No se crea un vencimiento futuro ni se declara libre el espacio. Un MP4 de 45 segundos no demuestra una visita de una hora. Para probar el aviso con un video corto puedes autorizar 0,1 minutos (6 segundos) y avanzar más allá del límite sin superar el final del archivo.

## Alcance y datos

ByteTrack asocia cajas del detector existente; no reconoce identidad. Los IDs son locales por análisis, pueden cambiar por oclusión y no enlazan cámaras ni reanálisis. El centro de caja se compara con el contorno real de la zona. Un objeto que reaparece tras perder muestras se presenta como observación inicial, no cruce confirmado.

No registrar dos visitas del mismo seguimiento mientras una sigue sin salida. Guardias solo consultan fuentes/zonas habilitadas; administradores pueden revisar historial deshabilitado. La eliminación confirmada de zona/cámara incluye advertencia sobre pasos, visitas y avisos dependientes. No tiene deshacer; conservar respaldos.

La fecha real de registro y el tiempo MP4 se guardan por separado. Esta versión no sustituye vigilancia en vivo, no mide precisión y no verifica permisos de residentes o reservas. Para un piloto hará falta un incremento específico de captura, reconexión, seguridad y reloj en vivo, manteniendo MP4 como herramienta de pruebas.

[Especificación](../specs/006-entradas-visitas-mp4/spec.md) · [Evidencia](../specs/006-entradas-visitas-mp4/validation.md) · [Recuperación](RECUPERACION.md)
