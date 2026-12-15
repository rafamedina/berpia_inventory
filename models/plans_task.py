from odoo import fields, models


class PlansTask(models.Model):
    _name = "plans.task"
    _description = "Tareas de Mantenimiento"

    name = fields.Char(string="Descripción de la tarea", required=True)
    plan_id = fields.Many2one("plans.asset", string="Plan", ondelete="cascade")
