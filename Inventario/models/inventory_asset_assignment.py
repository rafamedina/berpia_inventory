# El modelo se reparte a propósito en varios archivos inventory_asset_*.py, por temas
# pylint: disable=consider-merging-classes-inherited
from odoo import _, api, fields, models
from odoo.exceptions import UserError

# Campos cuyos cambios se guardan en el historial de asignaciones, y el rol con que se
# registran
ASSIGNMENT_ROLES = {
    "responsable_empleado_id": "responsible",
    "propietario_empleado_id": "owner",
}


class InventoryAsset(models.Model):
    """Responsable y propietario del activo, con el registro de sus cambios en el
    historial.
    """

    _inherit = "inventory.asset"

    tipo_responsable = fields.Selection(
        [("empleado", "Empleado"), ("departamento", "Departamento")],
        string="Tipo de Responsable",
        default="empleado",
        tracking=True,
    )
    responsable_empleado_id = fields.Many2one(
        "hr.employee", string="Responsable (Empleado)", tracking=True
    )
    responsable_departamento_id = fields.Many2one(
        "hr.department", string="Responsable (Departamento)", tracking=True
    )

    tipo_propietario = fields.Selection(
        [("empleado", "Empleado"), ("departamento", "Departamento")],
        string="Tipo de Propietario",
        default="empleado",
        tracking=True,
    )
    propietario_empleado_id = fields.Many2one(
        "hr.employee", string="Propietario (Empleado)", tracking=True
    )
    propietario_departamento_id = fields.Many2one(
        "hr.department", string="Propietario (Departamento)", tracking=True
    )

    responsable_display = fields.Char(
        string="Responsable", compute="_compute_responsable_display"
    )
    propietario_display = fields.Char(
        string="Propietario", compute="_compute_propietario_display"
    )

    # Relación con el historial de asignaciones
    history_ids = fields.One2many(
        "inventory.asset.history", "asset_id", string="Historial de Asignaciones"
    )

    @api.depends(
        "tipo_responsable", "responsable_empleado_id", "responsable_departamento_id"
    )
    def _compute_responsable_display(self):
        for record in self:
            if record.tipo_responsable == "empleado" and record.responsable_empleado_id:
                record.responsable_display = record.responsable_empleado_id.name
            elif (
                record.tipo_responsable == "departamento"
                and record.responsable_departamento_id
            ):
                record.responsable_display = record.responsable_departamento_id.name
            else:
                record.responsable_display = "Sin asignar"

    @api.depends(
        "tipo_propietario", "propietario_empleado_id", "propietario_departamento_id"
    )
    def _compute_propietario_display(self):
        for record in self:
            if record.tipo_propietario == "empleado" and record.propietario_empleado_id:
                record.propietario_display = record.propietario_empleado_id.name
            elif (
                record.tipo_propietario == "departamento"
                and record.propietario_departamento_id
            ):
                record.propietario_display = record.propietario_departamento_id.name
            else:
                record.propietario_display = "Sin asignar"

    @api.model_create_multi
    def create(self, vals_list):
        assets = super().create(vals_list)
        for asset in assets:
            for field_name, role in ASSIGNMENT_ROLES.items():
                if asset[field_name]:
                    asset._log_assignment(role, False, asset[field_name].id)
        return assets

    def write(self, vals):
        for asset in self:
            for field_name, role in ASSIGNMENT_ROLES.items():
                if field_name in vals and asset[field_name].id != vals[field_name]:
                    asset._log_assignment(role, asset[field_name].id, vals[field_name])
        return super().write(vals)

    def _log_assignment(self, role, old_employee_id, new_employee_id):
        """Añade un cambio al historial, que es de solo lectura para los usuarios"""
        self.ensure_one()
        self.env["inventory.asset.history"].sudo().create(
            {
                "asset_id": self.id,
                "old_employee_id": old_employee_id,
                "new_employee_id": new_employee_id,
                "role": role,
                "date": fields.Date.today(),
            }
        )

    def _check_no_owner(self, action):
        """Impide dar de baja o eliminar un activo que todavía tiene propietario"""
        for asset in self:
            if asset.tipo_propietario == "empleado" and asset.propietario_empleado_id:
                raise UserError(
                    _(
                        "⛔ No puedes %(action)s '%(asset)s' porque todavía pertenece "
                        "a %(owner)s.",
                        action=action,
                        asset=asset.nombre,
                        owner=asset.propietario_empleado_id.name,
                    )
                )
            if (
                asset.tipo_propietario == "departamento"
                and asset.propietario_departamento_id
            ):
                raise UserError(
                    _(
                        "⛔ No puedes %(action)s '%(asset)s' porque pertenece al "
                        "departamento de %(department)s.",
                        action=action,
                        asset=asset.nombre,
                        department=asset.propietario_departamento_id.name,
                    )
                )
