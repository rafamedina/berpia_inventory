from odoo import api, fields, models


class InventoryAssetMaintenanceLine(models.Model):
    """Tarea del checklist de un mantenimiento, con sus notas y su foto de evidencia.

    Se copia de las tareas del plan al iniciar el mantenimiento.
    """

    _name = "inventory.asset.maintenance.line"
    _description = "Línea de Checklist de Mantenimiento"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    maintenance_id = fields.Many2one(
        "inventory.asset.maintenance", string="Mantenimiento", ondelete="cascade"
    )
    name = fields.Char(string="Tarea", required=True, tracking=True)
    is_done = fields.Boolean(string="Hecho", default=False, tracking=True)
    image = fields.Binary(string="Imagen / Evidencia")
    notes = fields.Char(string="Notas adicionales", tracking=True)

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
                old_note = record.notes or "vacio"
                new_note = vals["notes"] or "vacio"
                changes.append(
                    f"Notas de '{record.name}' cambiadas de '{old_note}' a '{new_note}'"
                )
            if "image" in vals:
                changes.append(
                    f"Se ha actualizado la imagen de la tarea '{record.name}'"
                )

            if changes and record.maintenance_id:
                msg = " | ".join(changes)
                # Post to maintenance record chatter
                record.maintenance_id._message_log(body=msg)

                # Post to asset record
                if record.maintenance_id.asset_id:
                    asset_msg = (
                        f"Mantenimiento ({record.maintenance_id.display_name}): {msg}"
                    )
                    record.maintenance_id.asset_id._message_log(body=asset_msg)

        return super().write(vals)
