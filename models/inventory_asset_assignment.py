from odoo import api, fields, models


class InventoryAsset(models.Model):
    """Responsable y propietario del activo."""

    _inherit = "inventory.asset"

    tipo_responsable = fields.Selection(
        [("empleado", "Empleado"), ("departamento", "Departamento")],
        string="Tipo de Responsable",
        default="empleado",
        tracking=True,
    )
    responsable_empleado_id = fields.Many2one("hr.employee", string="Responsable (Empleado)", tracking=True)
    responsable_departamento_id = fields.Many2one("hr.department", string="Responsable (Departamento)", tracking=True)

    tipo_propietario = fields.Selection(
        [("empleado", "Empleado"), ("departamento", "Departamento")],
        string="Tipo de Propietario",
        default="empleado",
        tracking=True,
    )
    propietario_empleado_id = fields.Many2one("hr.employee", string="Propietario (Empleado)", tracking=True)
    propietario_departamento_id = fields.Many2one("hr.department", string="Propietario (Departamento)", tracking=True)

    responsable_display = fields.Char(string="Responsable", compute="_compute_responsable_display")
    propietario_display = fields.Char(string="Propietario", compute="_compute_propietario_display")

    # Relación con el historial de asignaciones
    history_ids = fields.One2many("inventory.asset.history", "asset_id", string="Historial de Asignaciones")

    @api.depends("tipo_responsable", "responsable_empleado_id", "responsable_departamento_id")
    def _compute_responsable_display(self):
        for record in self:
            if record.tipo_responsable == "empleado" and record.responsable_empleado_id:
                record.responsable_display = record.responsable_empleado_id.name
            elif record.tipo_responsable == "departamento" and record.responsable_departamento_id:
                record.responsable_display = record.responsable_departamento_id.name
            else:
                record.responsable_display = "Sin asignar"

    @api.depends("tipo_propietario", "propietario_empleado_id", "propietario_departamento_id")
    def _compute_propietario_display(self):
        for record in self:
            if record.tipo_propietario == "empleado" and record.propietario_empleado_id:
                record.propietario_display = record.propietario_empleado_id.name
            elif record.tipo_propietario == "departamento" and record.propietario_departamento_id:
                record.propietario_display = record.propietario_departamento_id.name
            else:
                record.propietario_display = "Sin asignar"
