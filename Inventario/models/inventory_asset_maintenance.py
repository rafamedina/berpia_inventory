from odoo import _, api, fields, models
from odoo.exceptions import UserError


class InventoryAssetMaintenance(models.Model):
    """Mantenimiento concreto realizado, o en curso, sobre un activo.

    Se crea al iniciar el mantenimiento, a partir del plan asignado. Una vez
    finalizado queda como historial y solo un administrador de Odoo puede reabrirlo o
    eliminarlo.
    """

    _name = "inventory.asset.maintenance"
    _description = "Asset maintenance instance"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "fecha_inicio desc"

    asset_id = fields.Many2one(
        "inventory.asset", string="Asset", required=True, ondelete="cascade"
    )
    plan_id = fields.Many2one("plans.asset", string="Original plan")

    fecha_inicio = fields.Date(
        string="Start date", default=fields.Date.context_today, tracking=True
    )
    fecha_fin = fields.Date(string="End date", readonly=True, tracking=True)

    notas_generales = fields.Text(string="General notes", tracking=True)

    state = fields.Selection(
        [("in_progress", "In progress"), ("done", "Completed")],
        string="Status",
        default="in_progress",
        tracking=True,
    )

    checklist_line_ids = fields.One2many(
        "inventory.asset.maintenance.line", "maintenance_id", string="Checklist"
    )

    display_name = fields.Char(compute="_compute_display_name")

    @api.depends("asset_id", "plan_id", "fecha_inicio")
    def _compute_display_name(self):
        for rec in self:
            plan_name = rec.plan_id.nombre if rec.plan_id else _("Maintenance")
            rec.display_name = (
                f"{plan_name} - {rec.asset_id.nombre} ({rec.fecha_inicio})"
            )

    def _check_not_closed(self):
        """Un mantenimiento finalizado solo lo puede alterar un administrador de Odoo"""
        if any(
            record.state == "done" for record in self
        ) and not self.env.user.has_group("base.group_erp_manager"):
            raise UserError(
                _(
                    "You cannot modify a maintenance that has already been "
                    "finished. Contact your administrator."
                )
            )

    def write(self, vals):
        # Las notas se pueden completar después del cierre: quedan registradas en el
        # chatter
        if {"state", "asset_id", "plan_id", "fecha_inicio", "fecha_fin"} & vals.keys():
            self._check_not_closed()
        if "notas_generales" in vals:
            # El chatter del mantenimiento ya lo registra (tracking): aquí se copia al
            # del activo
            for record in self:
                msg = _(
                    "Maintenance (%(maintenance)s): general notes changed from "
                    "'%(old)s' to '%(new)s'",
                    maintenance=record.display_name,
                    old=record.notas_generales or _("empty"),
                    new=vals["notas_generales"] or _("empty"),
                )
                record.asset_id._message_log(body=msg)
        return super().write(vals)

    def unlink(self):
        for record in self:
            if record.state == "done" and not self.env.user.has_group(
                "base.group_erp_manager"
            ):
                raise UserError(
                    _(
                        "You cannot delete a maintenance record that has already "
                        "been finished. Contact your administrator."
                    )
                )
        # Liberar los activos: sin esto quedarían "En proceso" sin mantenimiento que
        # finalizar
        assets = (
            self.env["inventory.asset"]
            .with_context(active_test=False)
            .search([("mantenimiento_activo_id", "in", self.ids)])
        )
        assets.write(
            {
                "estado_mantenimiento_proceso": "no_iniciado",
                "mantenimiento_activo_id": False,
            }
        )
        return super().unlink()
