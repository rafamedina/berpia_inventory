from odoo import _, api, fields, models


class InventoryAssetMaintenanceLine(models.Model):
    """Tarea del checklist de un mantenimiento, con sus notas y su foto de evidencia.

    Se copia de las tareas del plan al iniciar el mantenimiento.
    """

    _name = "inventory.asset.maintenance.line"
    _description = "Maintenance checklist line"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    maintenance_id = fields.Many2one(
        "inventory.asset.maintenance", string="Maintenance", ondelete="cascade"
    )
    name = fields.Char(string="Task", required=True, tracking=True)
    is_done = fields.Boolean(string="Done", default=False, tracking=True)
    image = fields.Binary(string="Image / evidence")
    notes = fields.Char(string="Additional notes", tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines.maintenance_id._check_not_closed()
        return lines

    def unlink(self):
        self.maintenance_id._check_not_closed()
        return super().unlink()

    def write(self, vals):
        # Las notas y evidencias se pueden completar después del cierre: quedan
        # registradas en el chatter
        if {"name", "is_done", "maintenance_id"} & vals.keys():
            self.maintenance_id._check_not_closed()
        # Post to parent maintenance AND asset chatter if notes or image changed
        for record in self:
            changes = []
            if "notes" in vals:
                changes.append(
                    _(
                        "Notes of '%(task)s' changed from '%(old)s' to '%(new)s'",
                        task=record.name,
                        old=record.notes or _("empty"),
                        new=vals["notes"] or _("empty"),
                    )
                )
            if "image" in vals:
                changes.append(
                    _("The image of task '%(task)s' was updated", task=record.name)
                )

            if changes and record.maintenance_id:
                msg = " | ".join(changes)
                # Post to maintenance record chatter
                record.maintenance_id._message_log(body=msg)

                # Post to asset record
                if record.maintenance_id.asset_id:
                    asset_msg = _(
                        "Maintenance (%(maintenance)s): %(changes)s",
                        maintenance=record.maintenance_id.display_name,
                        changes=msg,
                    )
                    record.maintenance_id.asset_id._message_log(body=asset_msg)

        return super().write(vals)
