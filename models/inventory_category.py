from odoo import fields, models
from odoo.exceptions import UserError


class InventoryCategory(models.Model):
    """Categoría de activos (equipos, aplicaciones, instalaciones...).

    Es el primer nivel de clasificación. Su código forma parte del ID estandarizado del activo.
    """

    _name = "inventory.category"
    _description = "Categoría de Activo"
    _rec_name = "nombre"

    active = fields.Boolean(string="Activo", default=True)
    nombre = fields.Char(string="Nombre", required=True)
    codigo = fields.Char(string="Código", required=True, help="Ej: APP, HW, NET...")
    descripcion = fields.Text(string="Descripción")

    def unlink(self):
        for record in self:
            # Verificar si hay activos vinculados, incluidos los archivados y los que
            # usan una de sus subcategorías (se borrarían en cascada)
            domain = ["|", ("categoria_id", "=", record.id), ("subcategoria_id.categoria_id", "=", record.id)]
            assets = self.env["inventory.asset"].with_context(active_test=False).search(domain, limit=1)
            if assets:
                raise UserError(f"No puedes eliminar la categoría '{record.nombre}' porque tiene activos asociados.")
        return super(InventoryCategory, self).unlink()
