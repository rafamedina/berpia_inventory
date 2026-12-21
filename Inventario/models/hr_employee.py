from odoo import _, api, fields, models
from odoo.exceptions import AccessError

INVENTORY_EMPLOYEE_FIELDS = {
    "current_responsible_asset_ids",
    "current_owner_asset_ids",
    "asset_history_ids",
    "historical_asset_ids",
    "asset_count",
}


class HrEmployee(models.Model):
    """
    Extendemos el modelo de empleados para permitir la trazabilidad inversa
    desde el propio empleado hacia sus activos asignados.
    """

    _inherit = "hr.employee"

    # Activos donde el empleado es el responsable actual
    current_responsible_asset_ids = fields.One2many(
        "inventory.asset",
        "responsable_empleado_id",
        string="Activos bajo su Responsabilidad (Actual)",
        groups="Inventario.group_inventory_admin",
    )

    # Activos donde el empleado es el propietario actual
    current_owner_asset_ids = fields.One2many(
        "inventory.asset",
        "propietario_empleado_id",
        string="Activos en Propiedad (Actual)",
        groups="Inventario.group_inventory_admin",
    )

    # Historial completo de activos que han pasado por este empleado
    asset_history_ids = fields.One2many(
        "inventory.asset.history",
        "new_employee_id",
        string="Historial de Activos Asignados",
        groups="Inventario.group_inventory_admin",
    )

    # Campo computado para ver la lista de activos únicos que ha tenido históricamente
    historical_asset_ids = fields.Many2many(
        "inventory.asset",
        string="Activos Vinculados Históricamente",
        compute="_compute_historical_assets",
        groups="Inventario.group_inventory_admin",
    )

    asset_count = fields.Integer(
        string="Cantidad de Activos",
        compute="_compute_asset_count",
        groups="Inventario.group_inventory_admin",
    )

    @api.depends("current_responsible_asset_ids", "current_owner_asset_ids")
    def _compute_asset_count(self):
        for employee in self:
            # Contamos activos únicos donde es responsable o propietario
            assets = (
                employee.current_responsible_asset_ids
                | employee.current_owner_asset_ids
            )
            employee.asset_count = len(assets)

    def action_view_employee_assets(self):
        """
        Acción para el Smart Button: redirige a la vista de activos del empleado.
        Usamos la acción personalizada que ya existe pero filtrando por el empleado.
        """
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "Inventario.action_inventory_employee"
        )
        # Forzamos que abra este empleado específico en modo formulario
        action["res_id"] = self.id
        action["view_mode"] = "form"
        action["views"] = [
            (
                self.env.ref("Inventario.view_employee_form_inventory_simple").id,
                "form",
            )
        ]
        return action

    @api.depends("asset_history_ids")
    def _compute_historical_assets(self):
        """Calcula los activos únicos que han estado vinculados al empleado"""
        for employee in self:
            assets = employee.asset_history_ids.mapped("asset_id")
            employee.historical_asset_ids = assets

    @api.model
    def _search(self, domain, offset=0, limit=None, order=None):
        """
        El atributo "groups" impide leer los campos de inventario, pero no filtrar
        por ellos: sin este control se podría deducir qué empleados tienen activos.
        """
        if not self.env.su and not self.env.user.has_group(
            "Inventario.group_inventory_admin"
        ):
            for leaf in domain:
                if (
                    isinstance(leaf, list | tuple)
                    and str(leaf[0]).split(".")[0] in INVENTORY_EMPLOYEE_FIELDS
                ):
                    raise AccessError(
                        _(
                            "No tienes permiso para filtrar empleados por sus activos "
                            "de inventario."
                        )
                    )
        return super()._search(domain, offset, limit, order)
