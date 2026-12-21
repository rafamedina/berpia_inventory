from odoo import api, fields, models


class InventoryAssetHistory(models.Model):
    """Registro de cada cambio de responsable o propietario de un activo, cuando es un
    empleado.

    Se crea automáticamente y es de solo lectura. Conserva el nombre aunque se
    elimine el empleado.
    """

    _name = "inventory.asset.history"
    _description = "Historial de Asignaciones de Activos"
    _order = "date desc, id desc"

    asset_id = fields.Many2one(
        "inventory.asset", string="Activo", required=True, ondelete="cascade"
    )
    identificador_final = fields.Char(
        related="asset_id.identificador_final", string="ID Estandarizado", store=True
    )
    old_employee_id = fields.Many2one("hr.employee", string="Anterior Empleado")
    new_employee_id = fields.Many2one("hr.employee", string="Nuevo Empleado")
    # Copia del nombre: se conserva aunque después se elimine el empleado
    old_employee_name = fields.Char(
        string="Anterior Empleado (Nombre)",
        compute="_compute_old_employee_name",
        store=True,
    )
    new_employee_name = fields.Char(
        string="Nuevo Empleado (Nombre)",
        compute="_compute_new_employee_name",
        store=True,
    )
    role = fields.Selection(
        [("owner", "Propietario"), ("responsible", "Responsable")],
        string="Rol",
        required=True,
    )
    date = fields.Date(
        string="Fecha de Cambio", default=fields.Date.context_today, required=True
    )

    # No dependen de "employee_id.name" a propósito: se recalcularían, vacíos, al
    # eliminar el empleado
    @api.depends("old_employee_id")
    def _compute_old_employee_name(self):
        for record in self:
            record.old_employee_name = (
                record.old_employee_id.name or record.old_employee_name
            )

    @api.depends("new_employee_id")
    def _compute_new_employee_name(self):
        for record in self:
            record.new_employee_name = (
                record.new_employee_id.name or record.new_employee_name
            )
