from odoo import _, api, fields, models


class InventoryCategory(models.Model):
    """Categoría de activos (equipos, aplicaciones, instalaciones...).

    Es el primer nivel de clasificación. Su código forma parte del ID estandarizado
    del activo.
    """

    _name = "inventory.category"
    _description = "Categoría de Activo"
    _rec_name = "nombre"

    active = fields.Boolean(string="Activo", default=True)
    nombre = fields.Char(string="Nombre", required=True)
    codigo = fields.Char(string="Código", required=True, help="Ej: APP, HW, NET...")
    descripcion = fields.Text(string="Descripción")

    @api.constrains("codigo")
    def _check_codigo(self):
        """Único, también entre los archivados, y sin puntos ni espacios: forma parte
        del ID estandarizado
        """
        self.env["inventory.asset"]._check_codigo(self)

    def unlink(self):
        for record in self:
            # También los activos que usan una de sus subcategorías, que se borrarían en
            # cascada
            domain = [
                "|",
                ("categoria_id", "=", record.id),
                ("subcategoria_id.categoria_id", "=", record.id),
            ]
            self.env["inventory.asset"]._check_not_in_use(
                domain, _("la categoría '%(name)s'", name=record.nombre)
            )
        return super().unlink()
