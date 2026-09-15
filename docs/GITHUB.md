# Preparación para GitHub

Este repositorio está pensado para guardar código y documentación, no para operar el sistema ni guardar datos reales.

## Regla básica

No se debe subir información sensible como:

- contraseñas,
- certificados,
- videos reales,
- imágenes de cámaras,
- datos personales,
- respaldos,
- modelos pesados,
- bases de datos.

## Qué ya está excluido

El proyecto está preparado para ignorar archivos importantes como:

- variables de entorno,
- datos de ejecución,
- respaldos,
- bases locales,
- logs,
- modelos,
- videos o capturas reales.

## Antes de hacer commit

Se recomienda revisar lo que va a entrar al repositorio:

```powershell
git status --short
git ls-files --cached --others --exclude-standard
git check-ignore .env runtime/pgdata/PG_VERSION runtime/backups/ejemplo.dump
```

Luego revisa los cambios y asegúrate de que no haya archivos sensibles. Solo después agrega los archivos correctos al commit.

## Si quieres subirlo a GitHub

Cuando el usuario confirme la URL y la visibilidad, se puede hacer lo siguiente:

```powershell
git remote add origin URL_CONFIRMADA_POR_EL_USUARIO
git remote -v
git push -u origin main
```

## Importante

- No se publica automáticamente nada.
- No se asigna licencia propia sin una decisión clara.
- Si ya hay un remoto configurado, se revisa antes de cambiarlo.
- No se usa `force push` ni se reemplaza historial sin revisar.

La seguridad y la trazabilidad son más importantes que subir todo rápido.
