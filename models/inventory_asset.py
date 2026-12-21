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
    def _check_codigo(self, records, scope_field=None):
        """Valida el código de un dato maestro: forma parte del ID estandarizado, separado por puntos"""
        for record in records:
            if not record.codigo:
                continue
            if "." in record.codigo or any(char.isspace() for char in record.codigo):
                raise ValidationError(f"El código '{record.codigo}' no puede contener puntos ni espacios.")
            domain = [("codigo", "=", record.codigo), ("id", "!=", record.id)]
            if scope_field:
                domain.append((scope_field, "=", record[scope_field].id))
            if record.with_context(active_test=False).search_count(domain, limit=1):
                raise ValidationError(f"El código '{record.codigo}' ya está en uso.")

    @api.model
    def _check_not_in_use(self, domain, name):
        """Impide eliminar un dato maestro con activos vinculados, incluidos los archivados"""
        if self.with_context(active_test=False).search_count(domain, limit=1):
            raise UserError(f"No puedes eliminar {name} porque tiene activos asociados.")

    def action_archive(self):
        self._check_no_owner("dar de baja")
        return super(InventoryAsset, self).action_archive()

    def unlink(self):
        self._check_no_owner("eliminar")
        for record in self:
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

        return records
