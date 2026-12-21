from odoo import api, fields, models


class PlansAsset(models.Model):
    """Plan de mantenimiento: plantilla con la periodicidad, las tareas y los avisos.

    Se asigna a los activos de una subcategoría. Cada mantenimiento iniciado copia
    sus tareas.
    """

    _name = "plans.asset"
    _description = "Maintenance plans"
    _rec_name = "nombre"

    identificador = fields.Char(
        string="Identifier", default="Nuevo", readonly=True, copy=False
    )
    active = fields.Boolean(default=True, help="Uncheck to decommission the plan")
    nombre = fields.Char(string="Plan name", required=True)

    # Vinculado a la tabla relacional
    categoria_id = fields.Many2one(
        "inventory.category", string="Associated category", required=True
    )
    subcategoria_id = fields.Many2one(
        "inventory.subcategory",
        string="Associated asset type",
        required=True,
        domain="[('categoria_id', '=', categoria_id)]",
    )

    periodicidad = fields.Selection(
        [
            ("7", "Weekly"),
            ("15", "Biweekly"),
            ("30", "Monthly"),
            ("90", "Quarterly"),
            ("180", "Half-yearly"),
            ("365", "Yearly"),
        ],
        string="Frequency",
        required=True,
        default="30",
    )

    tarea_ids = fields.One2many(
        "plans.task", "plan_id", string="Tasks to do", copy=True
    )
    alerta_ids = fields.One2many(
        "plans.alert", "plan_id", string="Advance alerts", copy=True
    )
    alerta_recurrente = fields.Boolean(
        string="Alert every week if overdue", default=True
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("identificador", "Nuevo") == "Nuevo":
                vals["identificador"] = (
                    self.env["ir.sequence"].next_by_code("plans.asset.sequence")
                    or "Nuevo"
                )
        return super().create(vals_list)

    def copy_data(self, default=None):
        """Añade el sufijo "(copy)" al nombre. Admite duplicar varios planes."""
        default = dict(default or {})
        vals_list = super().copy_data(default=default)
        if "nombre" not in default:
            for plan, vals in zip(self, vals_list, strict=False):
                vals["nombre"] = f"{plan.nombre} (copy)"
        return vals_list
