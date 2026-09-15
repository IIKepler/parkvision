# Copias de seguridad y recuperación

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
