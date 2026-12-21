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
- El responsable recibe **avisos por correo** antes de la fecha de mantenimiento, el
  mismo día y, si se pasa, cada semana. Los textos se pueden editar desde Odoo.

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

Avisos de mantenimiento
=======================

Cada día, una tarea programada revisa las fechas de mantenimiento. El responsable del
activo recibe un aviso:

- con la antelación de cada alerta del plan (por ejemplo, una semana antes);
- el mismo día del mantenimiento;
- si se pasa la fecha, cada semana, mientras el plan tenga activado **Alertar cada
  semana si está vencido**.

Si el responsable es un departamento, el aviso va a su jefe. Hace falta que esa
persona tenga un usuario de Odoo con correo.

Cada aviso es una **actividad** en Odoo y un **correo**, en el idioma de quien lo
recibe:

- Si tiene el rol **Administrador Inventario**, el correo incluye el nombre del activo,
  su ID y el plan, y un botón para abrirlo. Queda registrado en el historial del activo.
- Si no lo tiene, no puede ver el activo: el correo no incluye ninguno de sus datos.

El correo sale con el remitente de la empresa. En producción, Odoo necesita un
**servidor de correo saliente**.

Los textos de los correos se cambian en **Configuración > Plantillas de correo**. Hace
falta el grupo de edición de plantillas de correo. Actualizar el módulo conserva los
cambios. Si una edición rompe una plantilla, se restaura la original para que el aviso
salga igualmente, y se avisa a los administradores de inventario y a quien la editó.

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
