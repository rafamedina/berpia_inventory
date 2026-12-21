from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class InventoryAsset(models.Model):
    """Activo de la empresa: equipo, aplicación, instalación, documento, etc.

    Es el modelo principal del módulo. Este archivo contiene los datos generales, la
    clasificación, el alta, la baja y el borrado. El resto está en los demás archivos
    inventory_asset_*.py.
    """

    _name = "inventory.asset"
    _description = "Asset inventory"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "nombre"

    active = fields.Boolean(default=True, tracking=True)
    nombre = fields.Char(string="Name", required=True, tracking=True)
    descripcion = fields.Text(string="Description")
    detalles_adicionales = fields.Text(string="Additional details")

    tipo = fields.Char(string="Type")
    localizacion = fields.Char(string="Location (free text)")

    hardware = fields.Char()
    os = fields.Char(string="Operating system")
    version = fields.Char(string="OS / app version")
    notas = fields.Text(string="Remarks")

    # ==========================================
    # CAMPOS RELACIONALES (Sustituyen a las listas fijas)
    # ==========================================
    categoria_id = fields.Many2one(
        "inventory.category", string="Category", tracking=True, ondelete="restrict"
    )
    subcategoria_id = fields.Many2one(
        "inventory.subcategory",
        string="Subcategory",
        tracking=True,
        domain="[('categoria_id', '=', categoria_id)]",
        ondelete="restrict",
    )
    ubicacion_id = fields.Many2one(
        "inventory.location", string="Location", tracking=True, ondelete="restrict"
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
                        "The code '%(code)s' cannot contain dots or spaces.",
                        code=record.codigo,
                    )
                )
            domain = [("codigo", "=", record.codigo), ("id", "!=", record.id)]
            if scope_field:
                domain.append((scope_field, "=", record[scope_field].id))
            if record.with_context(active_test=False).search_count(domain, limit=1):
                raise ValidationError(
                    _("The code '%(code)s' is already in use.", code=record.codigo)
                )

    @api.model
    def _check_not_in_use(self, domain, name):
        """Impide eliminar un dato maestro con activos vinculados, incluidos los
        archivados
        """
        if self.with_context(active_test=False).search_count(domain, limit=1):
            raise UserError(
                _(
                    "You cannot delete %(record)s because it has linked assets.",
                    record=name,
                )
            )

    def action_archive(self):
        self._check_no_owner(_("decommission"))
        return super().action_archive()

    def unlink(self):
        self._check_no_owner(_("delete"))
        for record in self:
            if (
                record.history_ids or record.mantenimiento_history_ids
            ) and not self.env.user.has_group("base.group_erp_manager"):
                raise UserError(
                    _(
                        "⛔ You cannot delete '%(asset)s' because its history would be "
                        "lost. Archive it instead.",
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
