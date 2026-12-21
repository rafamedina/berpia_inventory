from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class InventoryAsset(models.Model):
    """Activo de la empresa: equipo, aplicación, instalación, documento, etc.

    Es el modelo principal del módulo. Este archivo contiene los datos generales, la
    clasificación, el alta, la baja y el borrado. El resto está en los demás archivos
    inventory_asset_*.py.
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
    categoria_id = fields.Many2one(
        "inventory.category", string="Categoría", tracking=True, ondelete="restrict"
    )
    subcategoria_id = fields.Many2one(
        "inventory.subcategory",
        string="Subcategoría",
        tracking=True,
        domain="[('categoria_id', '=', categoria_id)]",
        ondelete="restrict",
    )
    ubicacion_id = fields.Many2one(
        "inventory.location", string="Localización", tracking=True, ondelete="restrict"
    )

    @api.onchange("categoria_id")
    def _onchange_categoria_id(self):
        """Clear subcategory when category changes"""
        if self.categoria_id:
            self.subcategoria_id = False

    @api.model
    def _check_codigo(self, records, scope_field=None):
        """Valida el código de un dato maestro: forma parte del ID estandarizado,
        separado por puntos
        """
        for record in records:
            if not record.codigo:
                continue
            if "." in record.codigo or any(char.isspace() for char in record.codigo):
                raise ValidationError(
                    _(
                        "El código '%(code)s' no puede contener puntos ni espacios.",
                        code=record.codigo,
                    )
                )
            domain = [("codigo", "=", record.codigo), ("id", "!=", record.id)]
            if scope_field:
                domain.append((scope_field, "=", record[scope_field].id))
            if record.with_context(active_test=False).search_count(domain, limit=1):
                raise ValidationError(
                    _("El código '%(code)s' ya está en uso.", code=record.codigo)
                )

    @api.model
    def _check_not_in_use(self, domain, name):
        """Impide eliminar un dato maestro con activos vinculados, incluidos los
        archivados
        """
        if self.with_context(active_test=False).search_count(domain, limit=1):
            raise UserError(
                _(
                    "No puedes eliminar %(record)s porque tiene activos asociados.",
                    record=name,
                )
            )

    def action_archive(self):
        self._check_no_owner(_("dar de baja"))
        return super().action_archive()

    def unlink(self):
        self._check_no_owner(_("eliminar"))
        for record in self:
            if (
                record.history_ids or record.mantenimiento_history_ids
            ) and not self.env.user.has_group("base.group_erp_manager"):
                raise UserError(
                    _(
                        "⛔ No puedes eliminar '%(asset)s' porque se perdería su "
                        "historial. Archívalo en su lugar.",
                        asset=record.nombre,
                    )
                )
        return super().unlink()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("uuid_activo", "Nuevo") == "Nuevo":
                vals["uuid_activo"] = (
                    self.env["ir.sequence"].next_by_code("inventory.asset.sequence")
                    or "Nuevo"
                )

        records = super().create(vals_list)
        for record in records:
            record._compute_identificador_final()

        return records
