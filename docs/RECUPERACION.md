# Copias de seguridad y recuperación

## Eliminación de zonas: migración 0010 (14 de octubre de 2026)

La migración `0010_zone_deleted_audit` solo añade una opción al estado de Django para la auditoría. `sqlmigrate` confirmó SQL no-op, sin alteración de tablas ni transformación de registros. Aplicada con autorización tras respaldo `runtime/backups/before-zone-delete-20261014.dump` (631245 bytes, SHA-256 `433401efa73696f160650791e4cd4408d28b3ce32575553d751728ebf3f4834f`). Comparación de ocho tablas antes/después sin cambios. Archivo comprobado con `pg_restore --list`; restauración integral no ensayada.

Revertir solamente este metadato a 0009 no reconstruye historial eliminado. La eliminación confirmada de una zona no tiene deshacer; para recuperarla hace falta respaldo anterior y restauración validada en otra base, conservando copia de la base actual. No restaurar encima ni cambiar conexión sin autorización. Este respaldo protege el estado al aplicar el incremento, no es un respaldo automático antes de cada eliminación.

## Entradas y visitas: migración 0011

Aplicada el 14 de octubre de 2026 tras autorización explícita de respaldo/aplicación/reinicio. Respaldo privado `runtime/backups/before-entry-visits-20261014.dump`, 630770 bytes, SHA-256 `f9a140443b6b979ca3850c5f6a4615c048d10820273d9a13a9671c19b47078d3`. `pg_restore --list` correcto; comparación de filas/campos anteriores de diez tablas antes/después sin cambios. No se probó restauración integral del respaldo.

0011 agrega campos y tablas de entrada, sesión, visita y aviso. No convierte resultados anteriores en pasos ni altera zonas ya configuradas. **No ejecutar reversión a 0010 como recuperación automática**: eliminaría las tablas nuevas y perdería visitas/sesiones. Ante un fallo, conservar copia actual, respaldo y versión compatible del código; restaurar el respaldo en otra base aislada, verificar usuarios, videos, zonas, alertas y notas, y acordar cualquier cambio de conexión. Nunca restaurar sobre la base activa ni reinicializar datos. La copia previa no contiene actividad posterior a su fecha. Los MP4 y pesos no están dentro del dump y necesitan su propia conservación privada.

## ¿Qué se debe respaldar?

En un sistema como este lo más importante es proteger:

- la base de datos,
- la configuración del sistema,
- certificados o secretos,
- la versión del código usada,
- los registros de auditoría.

## Regla clave

Un respaldo no se guarda en GitHub ni se comparte por canales inseguros. Debe quedar en un almacenamiento protegido y con acceso limitado.

## Respaldo manual

Si se usa Docker o una base local, se puede hacer una copia de seguridad de la base con un comando como este:

```powershell
New-Item -ItemType Directory -Force runtime/backups
docker compose exec db pg_dump -U postgres -d parkvision -Fc -f /tmp/parkvision.dump
docker compose cp db:/tmp/parkvision.dump runtime/backups/parkvision.dump
Get-FileHash runtime/backups/parkvision.dump -Algorithm SHA256
```

Esto guarda una copia de la base y también deja una suma de verificación para comprobar que el archivo no se dañó.

## Restauración de prueba

Antes de restaurar sobre la base de operación real, es mejor probar la recuperación en una base aislada.

El proceso consiste en:

1. preparar una base nueva,
2. cargar el respaldo en esa base,
3. verificar usuarios, permisos y auditoría,
4. confirmar que todo funciona antes de usarla en producción.

## Importante

La recuperación automática todavía no está implementada como un proceso completo. Es una tarea pendiente para etapas futuras.

## Recomendación práctica

- Guardar copias con fecha.
- Verificar la integridad del archivo.
- Mantener los respaldos separados de la base activa.
- No asumir que un respaldo se puede recuperar sin pruebas.

La prioridad es proteger la información y poder volver a un estado correcto si algo falla.

## Zonas poligonales: migración 0009

Aplicada el 13 de octubre de 2026 con autorización explícita después de `runtime/backups/before-polygon-zones-20261013.dump` (631015 bytes; SHA-256 `1802bc18f80c45f9ba87cd4c43eb7fff1aed362a90eb87dff2ff39b8f68c4345`). Es aditiva: `vertices` opcional en zona y evaluación; NULL conserva los rectángulos anteriores. La migración y conservación de datos se probaron en QA; el respaldo operativo se verificó con `pg_restore --list`, no mediante restauración integral.

No ejecutar `migrate operations 0008` como recuperación automática: elimina vértices nuevos y pierde su evidencia. Tampoco arrancar código anterior que evalúe polígonos usando solo su rectángulo envolvente.

Ante un problema, detener los procesos propios con autorización, conservar copia actual y respaldo previo, y restaurar este último **en una base nueva y aislada** con los binarios PostgreSQL portátiles de `runtime/postgres/pgsql/bin`. Revisar usuarios, zonas, evaluaciones, alertas y notas con la versión de código compatible antes de acordar cualquier cambio de conexión. Mantener la base actual intacta para no perder actividad posterior al respaldo. No editar `.env`, restaurar sobre la base activa ni borrar columnas/datos sin autorización específica. Corregir hacia adelante o suspender la edición de polígonos es preferible a perder geometría histórica.


## Migración 0012 · 17-10-2026

Campos aditivos de plaza/visitas/límite y tablas ParkingPlayback/ParkingExpiry. Respaldo privado `runtime/backups/before-parking-20261017.dump`, 654232 bytes, SHA-256 `43e27b7cb86a8dcb270a67b53b302315580948b8799dc67dd3fe1fb9bc7a21e4`. Restaurado con pg_restore en base temporal; filas anteriores de 13 tablas conservadas en operativa. Se crearon 41 zonas y auditoría como adiciones autorizadas. El dump anterior no contiene esos contornos nuevos. Recuperar datos posteriores exige nuevo respaldo; no ejecutar una reversión de migración sobre sesiones que se quieran conservar. [Evidencia](../specs/007-monitoreo-estacionamientos/validation.md).
