from odoo import api, fields, models


class PlansAsset(models.Model):
    """Plan de mantenimiento: plantilla con la periodicidad, las tareas y los avisos.

    Se asigna a los activos de una subcategoría. Cada mantenimiento iniciado copia
    sus tareas.
    """

    _name = "plans.asset"
    _description = "Planes de Mantenimiento"
    _rec_name = "nombre"

    identificador = fields.Char(
        string="Identificador", default="Nuevo", readonly=True, copy=False
    )
    active = fields.Boolean(
        string="Activo", default=True, help="Desmarca para dar de baja el plan"
    )
    nombre = fields.Char(string="Nombre del Plan", required=True)

    # Vinculado a la tabla relacional
    categoria_id = fields.Many2one(
        "inventory.category", string="Categoría asociada", required=True
    )
    subcategoria_id = fields.Many2one(
        "inventory.subcategory",
        string="Tipología de activo asociada",
        required=True,
        domain="[('categoria_id', '=', categoria_id)]",
    )

    periodicidad = fields.Selection(
        [
            ("7", "Semanal"),
            ("15", "Quincenal"),
            ("30", "Mensual"),
            ("90", "Trimestral"),
            ("180", "Semestral"),
            ("365", "Anual"),
        ],
        string="Periodicidad",
        required=True,
        default="30",
    )

    tarea_ids = fields.One2many(
        "plans.task", "plan_id", string="Tareas a realizar", copy=True
    )
    alerta_ids = fields.One2many(
        "plans.alert", "plan_id", string="Alertas Previas", copy=True
    )
    alerta_recurrente = fields.Boolean(
        string="Alertar cada semana si está vencido", default=True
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
        """Añade el sufijo "(copy)" al nombre. Admite duplicar varios planes a la vez."""
        default = dict(default or {})
        vals_list = super().copy_data(default=default)
        if "nombre" not in default:
            for plan, vals in zip(self, vals_list, strict=False):
                vals["nombre"] = f"{plan.nombre} (copy)"
        return vals_list
