from odoo import _, api, fields, models


class PlansAlert(models.Model):
    """Antelación con la que un plan avisa al responsable antes de la fecha de
    mantenimiento.
    """

    _name = "plans.alert"
    _description = "Alert rules"

    plan_id = fields.Many2one("plans.asset", string="Plan", ondelete="cascade")
    valor = fields.Integer(string="Amount of time", required=True, default=1)
    unidad = fields.Selection(
        [("days", "Days"), ("weeks", "Weeks")],
        string="Unit",
        required=True,
        default="weeks",
    )

    name = fields.Char(compute="_compute_name")

    @api.depends("valor", "unidad")
    def _compute_name(self):
        for rec in self:
            unit = _("Days") if rec.unidad == "days" else _("Weeks")
            rec.name = _("%(amount)s %(unit)s before", amount=rec.valor, unit=unit)
