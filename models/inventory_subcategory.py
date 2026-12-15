from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class InventorySubcategory(models.Model):
    """Tipo de activo dentro de una categoría (portátil, servidor, router...).

    Su código forma parte del ID estandarizado y determina qué planes de mantenimiento se pueden asignar.
    """

    _name = "inventory.subcategory"
    _description = "Subcategoría de Activo"
    _rec_name = "nombre"

    active = fields.Boolean(string="Activo", default=True)
    nombre = fields.Char(string="Nombre", required=True)
    codigo = fields.Char(string="Código", required=True, help="Ej: SRV, LAP, NVG...")
    descripcion = fields.Text(string="Descripción")
    categoria_id = fields.Many2one("inventory.category", string="Categoría", required=True, ondelete="cascade")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("categoria_id"):
                raise ValidationError("La subcategoría debe estar vinculada a una categoría.")
        return super(InventorySubcategory, self).create(vals_list)

    def write(self, vals):
        if "categoria_id" in vals and not vals.get("categoria_id"):
            raise ValidationError("La subcategoría debe estar vinculada a una categoría.")
        return super(InventorySubcategory, self).write(vals)

    def unlink(self):
        for record in self:
            # Verificar si hay activos vinculados a esta subcategoría, incluidos los archivados
            assets = self.env["inventory.asset"].with_context(active_test=False).search([("subcategoria_id", "=", record.id)], limit=1)
            if assets:
                raise UserError(f"No puedes eliminar la subcategoría '{record.nombre}' porque tiene activos asociados.")
        return super().unlink()

    @api.constrains("categoria_id")
    def _check_categoria_id(self):
        for record in self:
            if not record.categoria_id:
                raise ValidationError("La subcategoría debe estar vinculada a una categoría.")
