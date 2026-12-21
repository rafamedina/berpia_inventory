from odoo import api, fields, models


class PlansAlert(models.Model):
    """Antelación con la que un plan avisa al responsable antes de la fecha de
    mantenimiento.
    """

    _name = "plans.alert"
    _description = "Reglas de Alertas"

    plan_id = fields.Many2one("plans.asset", string="Plan", ondelete="cascade")
    valor = fields.Integer(string="Cantidad de tiempo", required=True, default=1)
    unidad = fields.Selection(
        [("days", "Días"), ("weeks", "Semanas")],
        string="Unidad",
        required=True,
        default="weeks",
    )

    name = fields.Char(compute="_compute_name")

    @api.depends("valor", "unidad")
    def _compute_name(self):
        for rec in self:
            u = "Días" if rec.unidad == "days" else "Semanas"
            rec.name = f"{rec.valor} {u} antes"
