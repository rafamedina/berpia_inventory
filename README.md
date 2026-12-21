# berpia_inventory

Módulo de Odoo 18 para gestionar el inventario de activos de la empresa y sus
mantenimientos.

## Qué hace

- Cada activo tiene un ID estandarizado y una etiqueta con código QR.
- Guarda el historial de responsables y propietarios de cada activo.
- Los planes de mantenimiento generan el checklist de cada revisión y avisan por correo
  al responsable antes de la fecha, con textos que se pueden editar.
- Solo los usuarios con el rol **Administrador Inventario** ven el módulo.

Los detalles para usarlo están en el [README del módulo](Inventario/README.rst).

## Probarlo en tu ordenador

Necesitas Docker. Los puertos 8069, 5433 y 8025 deben estar libres.

```bash
./scripts/run-dev.sh
```

Abre http://localhost:8069 y entra con usuario `admin` y contraseña `admin`. El módulo
ya viene instalado. Los correos que envía Odoo no salen a internet: se ven en
http://localhost:8025 (Mailpit).

| Comando                       | Para qué sirve                     |
| ----------------------------- | ---------------------------------- |
| `./scripts/run-dev.sh update` | Aplicar los cambios del código     |
| `./scripts/run-dev.sh logs`   | Ver qué está pasando               |
| `./scripts/run-dev.sh stop`   | Parar sin perder datos             |
| `./scripts/run-dev.sh reset`  | Parar y **borrar todos los datos** |
| `./scripts/run-tests.sh`      | Comprobar que todo funciona        |

Para contribuir, lee la [guía de contribución](CONTRIBUTING.md).

## Instalarlo en producción

Copia la carpeta `Inventario/` en la carpeta de addons de tu Odoo e instala el módulo
desde **Aplicaciones**. El resto del repositorio no hace falta.

La carpeta tiene que llamarse `Inventario`: es el nombre técnico del módulo, el que ya
tiene instalado la base de datos de producción. Si se renombra, Odoo lo trataría como un
módulo distinto.

También se puede construir una imagen de Docker con el módulo:

```bash
docker build -f scripts/Dockerfile -t berpia_inventory .
```

## Qué hay en cada carpeta

- `Inventario/`: el módulo.
- `scripts/`: Docker y los comandos de arriba.
- `docs/`: documentación.

## Licencia

OPL-1
