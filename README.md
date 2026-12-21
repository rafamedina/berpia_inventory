# Módulo de Inventario - Control de Acceso

Este módulo implementa un sistema de roles para restringir el acceso a la gestión de activos.

## Grupos de Seguridad

### Administrador Inventario

- **ID Interno:** `Inventario.group_inventory_admin`
- **Permisos:** Control total (Lectura, Escritura, Creación, Eliminación) sobre los modelos del módulo (Activos, Categorías, Ubicaciones, Mantenimientos). El historial de asignaciones es de solo lectura.
- **Visibilidad:** Solo los usuarios en este grupo pueden ver el icono del módulo "Gestión de Activos" en el tablero principal y la pestaña de activos en la ficha del empleado.

## Cómo otorgar acceso

Para dar acceso a un usuario al módulo de inventario:

1. Inicie sesión como **Administrador** de Odoo.
2. Vaya a **Ajustes > Usuarios y compañías > Usuarios**.
3. Seleccione al usuario que desea autorizar.
4. En la pestaña **Permisos**, busque la sección **Gestión de Inventario**.
5. Seleccione la opción **Administrador Inventario** en el menú desplegable.
6. Guarde los cambios.

**Nota:** Si el usuario no tiene este permiso, el módulo será completamente invisible para él.

## Protección del historial

Solo un administrador de Odoo (**Administración / Permisos de acceso**) puede:

- Eliminar un activo con historial de asignaciones o mantenimientos finalizados. El resto de usuarios debe archivarlo.
- Reabrir, eliminar o cambiar el checklist de un mantenimiento finalizado. Las notas y fotos sí se pueden completar después, y quedan registradas en el chatter.

## Avisos de mantenimiento

El responsable recibe los avisos aunque no tenga el rol **Administrador Inventario**. En ese caso, el aviso no incluye el nombre ni el ID del activo.

## Actualización desde versiones anteriores

El grupo anterior `Inventory / Full Access` (`Inventario.group_inventory_manager`) se convierte automáticamente en **Administrador Inventario** al actualizar el módulo (`migrations/18.0.1.0.1`): sus usuarios conservan el acceso.

Si al actualizar aparece en el log el aviso `ID estandarizado ... repetido`, hay activos con el mismo ID. Corrígelos a mano: la versión actual no permite crear ni modificar activos con un ID repetido.
