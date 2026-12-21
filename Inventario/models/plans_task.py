from odoo import fields, models


class PlansTask(models.Model):
    """Tarea de un plan de mantenimiento, que se copia al checklist de cada
    mantenimiento.
    """

    _name = "plans.task"
    _description = "Tareas de Mantenimiento"

    name = fields.Char(string="Descripción de la tarea", required=True)
    plan_id = fields.Many2one("plans.asset", string="Plan", ondelete="cascade")
