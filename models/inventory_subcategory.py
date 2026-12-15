from odoo import fields, models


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

    def unlink(self):
        for record in self:
            self.env["inventory.asset"]._check_not_in_use([("subcategoria_id", "=", record.id)], f"la subcategoría '{record.nombre}'")
        return super().unlink()
