from odoo import fields, models
from odoo.exceptions import UserError


class InventoryLocation(models.Model):
    """Lugar físico o lógico donde está el activo (oficina, almacén, nube...).

    Su código forma parte del ID estandarizado del activo.
    """

    _name = "inventory.location"
    _description = "Localización de Activo"
    _rec_name = "nombre"

    active = fields.Boolean(string="Activo", default=True)
    nombre = fields.Char(string="Nombre", required=True)
    codigo = fields.Char(string="Código", required=True, help="Ej: BOA, ILAB, AWS...")
    descripcion = fields.Text(string="Descripción")

    def unlink(self):
        for record in self:
            # Verificar si hay activos vinculados a esta ubicación, incluidos los archivados
            assets = self.env["inventory.asset"].with_context(active_test=False).search([("ubicacion_id", "=", record.id)], limit=1)
            if assets:
                raise UserError(f"No puedes eliminar la localización '{record.nombre}' porque tiene activos asociados.")
        return super(InventoryLocation, self).unlink()
