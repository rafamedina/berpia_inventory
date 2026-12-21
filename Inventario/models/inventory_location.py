from odoo import _, api, fields, models


class InventoryLocation(models.Model):
    """Lugar físico o lógico donde está el activo (oficina, almacén, nube...).

    Su código forma parte del ID estandarizado del activo.
    """

    _name = "inventory.location"
    _description = "Asset location"
    _rec_name = "nombre"

    active = fields.Boolean(default=True)
    nombre = fields.Char(string="Name", required=True)
    codigo = fields.Char(string="Code", required=True, help="e.g. BOA, ILAB, AWS...")
    descripcion = fields.Text(string="Description")

    @api.constrains("codigo")
    def _check_codigo(self):
        """Único, también entre los archivados, y sin puntos ni espacios: forma parte
        del ID estandarizado
        """
        self.env["inventory.asset"]._check_codigo(self)

    def unlink(self):
        for record in self:
            self.env["inventory.asset"]._check_not_in_use(
                [("ubicacion_id", "=", record.id)],
                _("the location '%(name)s'", name=record.nombre),
            )
        return super().unlink()
