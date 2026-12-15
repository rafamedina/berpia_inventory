from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class InventoryAsset(models.Model):
    """Activo de la empresa: equipo, aplicación, instalación, documento, etc.

    Es el modelo principal del módulo. Este archivo contiene los datos generales, la clasificación,
    el alta, la baja y el borrado. El resto está en los demás archivos inventory_asset_*.py.
    """

    _name = "inventory.asset"
    _description = "Inventario de Activos"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "nombre"

    active = fields.Boolean(string="Activo", default=True, tracking=True)
    nombre = fields.Char(string="Nombre", required=True, tracking=True)
    descripcion = fields.Text(string="Descripción")
    detalles_adicionales = fields.Text(string="Detalles adicionales")

    tipo = fields.Char(string="Tipo")
    localizacion = fields.Char(string="Localización (Texto libre)")

    hardware = fields.Char(string="Hardware")
    os = fields.Char(string="Sistema Operativo")
    version = fields.Char(string="Versión S.O. / App")
    notas = fields.Text(string="Observaciones")

    # ==========================================
    # CAMPOS RELACIONALES (Sustituyen a las listas fijas)
    # ==========================================
    categoria_id = fields.Many2one("inventory.category", string="Categoría", tracking=True, ondelete="restrict")
    subcategoria_id = fields.Many2one(
        "inventory.subcategory",
        string="Subcategoría",
        tracking=True,
        domain="[('categoria_id', '=', categoria_id)]",
        ondelete="restrict",
    )
    ubicacion_id = fields.Many2one("inventory.location", string="Localización", tracking=True, ondelete="restrict")

    @api.onchange("categoria_id")
    def _onchange_categoria_id(self):
        """Clear subcategory when category changes"""
        if self.categoria_id:
            self.subcategoria_id = False

    @api.model
    def _check_not_in_use(self, domain, name):
        """Impide eliminar un dato maestro con activos vinculados, incluidos los archivados"""
        if self.with_context(active_test=False).search_count(domain, limit=1):
            raise UserError(f"No puedes eliminar {name} porque tiene activos asociados.")

    def action_archive(self):
        for record in self:
            if record.tipo_propietario == "empleado" and record.propietario_empleado_id:
                raise UserError(f"⛔ No puedes dar de baja '{record.nombre}' porque todavía pertenece a {record.propietario_empleado_id.name}.")
            elif record.tipo_propietario == "departamento" and record.propietario_departamento_id:
                raise UserError(
                    f"⛔ No puedes dar de baja '{record.nombre}' porque pertenece al departamento de {record.propietario_departamento_id.name}."
                )
        return super(InventoryAsset, self).action_archive()

    def unlink(self):
        for record in self:
            if record.tipo_propietario == "empleado" and record.propietario_empleado_id:
                raise UserError(f"⛔ No puedes eliminar '{record.nombre}' porque tiene un propietario asignado.")
            elif record.tipo_propietario == "departamento" and record.propietario_departamento_id:
                raise UserError(f"⛔ No puedes eliminar '{record.nombre}' porque tiene un departamento asignado.")
            if (record.history_ids or record.mantenimiento_history_ids) and not self.env.user.has_group("base.group_erp_manager"):
                raise UserError(f"⛔ No puedes eliminar '{record.nombre}' porque se perdería su historial. Archívalo en su lugar.")
        return super(InventoryAsset, self).unlink()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("uuid_activo", "Nuevo") == "Nuevo":
                vals["uuid_activo"] = self.env["ir.sequence"].next_by_code("inventory.asset.sequence") or "Nuevo"

            # Manual unique check before hitting the database
            # We must compute the identifier first if it's based on values in vals
            # For simplicity, we can just rely on the fact that if we are providing
            # a uuid_activo and anio_inclusion that already exists, it will fail.
            if "identificador_final" in vals:
                duplicate = self.search([("identificador_final", "=", vals["identificador_final"])], limit=1)
                if duplicate:
                    raise ValidationError(f"El Identificador Estandarizado '{vals['identificador_final']}' ya está en uso.")

        records = super(InventoryAsset, self).create(vals_list)
        for record in records:
            record._compute_identificador_final()

            # Registro inicial en el historial si hay empleados asignados al crear
            if record.responsable_empleado_id:
                self.env["inventory.asset.history"].sudo().create(
                    {
                        "asset_id": record.id,
                        "new_employee_id": record.responsable_empleado_id.id,
                        "role": "responsible",
                        "date": fields.Date.today(),
                    }
                )
            if record.propietario_empleado_id:
                self.env["inventory.asset.history"].sudo().create(
                    {
                        "asset_id": record.id,
                        "new_employee_id": record.propietario_empleado_id.id,
                        "role": "owner",
                        "date": fields.Date.today(),
                    }
                )

        return records

    def write(self, vals):
        """
        Sobrescribimos write para capturar cambios en el responsable y propietario
        y registrarlos en el historial de trazabilidad.
        """
        for record in self:
            # Detectar cambio de responsable
            if "responsable_empleado_id" in vals:
                old_id = record.responsable_empleado_id.id
                new_id = vals.get("responsable_empleado_id")
                if old_id != new_id:
                    self.env["inventory.asset.history"].sudo().create(
                        {
                            "asset_id": record.id,
                            "old_employee_id": old_id,
                            "new_employee_id": new_id,
                            "role": "responsible",
                            "date": fields.Date.today(),
                        }
                    )

            # Detectar cambio de propietario
            if "propietario_empleado_id" in vals:
                old_id = record.propietario_empleado_id.id
                new_id = vals.get("propietario_empleado_id")
                if old_id != new_id:
                    self.env["inventory.asset.history"].sudo().create(
                        {
                            "asset_id": record.id,
                            "old_employee_id": old_id,
                            "new_employee_id": new_id,
                            "role": "owner",
                            "date": fields.Date.today(),
                        }
                    )

        return super(InventoryAsset, self).write(vals)
