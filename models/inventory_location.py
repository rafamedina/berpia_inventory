from odoo import fields, models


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
            self.env["inventory.asset"]._check_not_in_use([("ubicacion_id", "=", record.id)], f"la localización '{record.nombre}'")
        return super(InventoryLocation, self).unlink()
