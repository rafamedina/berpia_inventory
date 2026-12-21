==========
Inventario
==========

Inventario de los activos de la empresa (equipos, aplicaciones, instalaciones,
documentos...), con su responsable, su propietario y sus mantenimientos.

.. contents:: Contenido
   :local:

Qué hace
========

- Cada activo tiene un **ID estandarizado**, formado por los códigos de su categoría,
  subcategoría y localización, su número y su año de inclusión. Por ejemplo:
  ``HW.LAP.OFC.0001.2026``.
- Se imprime una **etiqueta** con el ID y un código QR que abre la ficha del activo.
- Cada cambio de **responsable** o **propietario** queda en un historial que no se puede
  modificar.
- Los **planes de mantenimiento** indican cada cuánto se revisa un activo y qué tareas
  hay que hacer. Al iniciar un mantenimiento, las tareas se copian a un checklist.
- El responsable recibe **avisos** antes de la fecha de mantenimiento y, si se pasa,
  cada semana.

Acceso
======

Solo los usuarios con el rol **Administrador Inventario** ven el módulo. Tienen control
total sobre activos, categorías, localizaciones, planes y mantenimientos. El historial
de asignaciones es de solo lectura.

Para dar acceso a un usuario:

#. Entra como administrador de Odoo.
#. Ve a **Ajustes > Usuarios y compañías > Usuarios** y abre el usuario.
#. En la pestaña **Permisos**, en **Gestión de Inventario**, elige **Administrador
   Inventario**.
#. Guarda.

El responsable de un activo recibe los avisos de mantenimiento aunque no tenga el rol.
En ese caso, el aviso no incluye el nombre ni el ID del activo.

Protección de los datos
=======================

Solo un administrador de Odoo (**Administración / Permisos de acceso**) puede:

- Eliminar un activo con historial de asignaciones o mantenimientos finalizados. El
  resto de usuarios debe archivarlo.
- Reabrir, eliminar o cambiar el checklist de un mantenimiento finalizado. Las notas y
  fotos sí se pueden completar después, y quedan registradas en el chatter.

Además:

- No se puede eliminar una categoría, subcategoría o localización con activos, aunque
  estén archivados.
- No se puede dar de baja ni eliminar un activo que todavía tiene propietario.
- Los códigos de categoría, subcategoría y localización no se pueden repetir ni llevar
  puntos o espacios, porque forman parte del ID estandarizado.

Actualización desde versiones anteriores
========================================

Actualiza el módulo como siempre (``-u Inventario``). Al actualizar, el grupo anterior
**Inventory / Full Access** se convierte en **Administrador Inventario**: sus usuarios
conservan el acceso.

Si en el log aparece el aviso ``ID estandarizado ... repetido``, hay activos con el
mismo ID. Corrígelos a mano: la versión actual no permite crear ni modificar activos con
un ID repetido.
