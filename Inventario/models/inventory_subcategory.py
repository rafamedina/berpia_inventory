from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class InventorySubcategory(models.Model):
    """Tipo de activo dentro de una categoría (portátil, servidor, router...).

    Su código forma parte del ID estandarizado y determina qué planes de
    mantenimiento se pueden asignar.
    """

    _name = "inventory.subcategory"
    _description = "Subcategoría de Activo"
    _rec_name = "nombre"

    active = fields.Boolean(string="Activo", default=True)
    nombre = fields.Char(string="Nombre", required=True)
    codigo = fields.Char(string="Código", required=True, help="Ej: SRV, LAP, NVG...")
    descripcion = fields.Text(string="Descripción")
    categoria_id = fields.Many2one(
        "inventory.category", string="Categoría", required=True, ondelete="cascade"
    )

    @api.constrains("codigo", "categoria_id")
    def _check_codigo(self):
        """Único dentro de su categoría, también entre los archivados, y sin puntos ni
        espacios: forma parte del ID estandarizado
        """
        self.env["inventory.asset"]._check_codigo(self, "categoria_id")

    # El campo ya es obligatorio: estas comprobaciones dan un mensaje claro en lugar del
    # error de la base de datos
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("categoria_id"):
                raise ValidationError(
                    _("La subcategoría debe estar vinculada a una categoría.")
                )
        return super().create(vals_list)

    def write(self, vals):
        if "categoria_id" in vals and not vals.get("categoria_id"):
            raise ValidationError(
                _("La subcategoría debe estar vinculada a una categoría.")
            )
        return super().write(vals)

    def unlink(self):
        for record in self:
            self.env["inventory.asset"]._check_not_in_use(
                [("subcategoria_id", "=", record.id)],
                _("la subcategoría '%(name)s'", name=record.nombre),
            )
        return super().unlink()
