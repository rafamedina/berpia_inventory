"""Conserva el acceso de los usuarios del grupo antiguo al actualizar.

El grupo "Inventory / Full Access" (group_inventory_manager) se sustituyó por
"Administrador Inventario" (group_inventory_admin). Sin este script Odoo borra el grupo
antiguo al actualizar y sus usuarios pierden el acceso al módulo.
"""

import logging

_logger = logging.getLogger(__name__)


def _group_id(cr, name):
    cr.execute(
        "SELECT res_id FROM ir_model_data "
        "WHERE module = 'Inventario' AND model = 'res.groups' AND name = %s",
        [name],
    )
    row = cr.fetchone()
    return row[0] if row else None


def migrate(cr, version):
    if not version:
        return

    old_group = _group_id(cr, "group_inventory_manager")
    if not old_group:
        return
    new_group = _group_id(cr, "group_inventory_admin")

    if not new_group:
        # Se reutiliza el mismo grupo: la actualización solo le cambia el nombre y
        # conserva usuarios y permisos
        cr.execute(
            "UPDATE ir_model_data SET name = 'group_inventory_admin' "
            "WHERE module = 'Inventario' AND model = 'res.groups' "
            "AND name = 'group_inventory_manager'"
        )
        _logger.info(
            "Grupo group_inventory_manager renombrado a group_inventory_admin (id %s)",
            old_group,
        )
        return

    # Ya existen los dos: se copian los usuarios al grupo nuevo antes de que se borre el
    # antiguo
    cr.execute(
        "INSERT INTO res_groups_users_rel (gid, uid) "
        "SELECT %s, uid FROM res_groups_users_rel WHERE gid = %s "
        "ON CONFLICT DO NOTHING",
        [new_group, old_group],
    )
    _logger.info(
        "%s usuarios copiados de group_inventory_manager a group_inventory_admin",
        cr.rowcount,
    )
