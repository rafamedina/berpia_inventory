# El modelo se reparte a propósito en varios archivos inventory_asset_*.py, por temas
# pylint: disable=consider-merging-classes-inherited
from datetime import date

from odoo import _, api, models


class InventoryAsset(models.Model):
    """Avisos de mantenimiento que genera la tarea programada."""

    _inherit = "inventory.asset"

    @api.model
    def check_maintenance_dates(self):
        hoy = date.today()
        activos = self.search([("proximo_mantenimiento", "!=", False)])

        for asset in activos:
            plan = asset.plan_id
            if not plan:
                continue

            user_to_notify = False
            if (
                asset.tipo_responsable == "empleado"
                and asset.responsable_empleado_id.user_id
            ):
                user_to_notify = asset.responsable_empleado_id.user_id.id
            elif (
                asset.tipo_responsable == "departamento"
                and asset.responsable_departamento_id.manager_id.user_id
            ):
                user_to_notify = asset.responsable_departamento_id.manager_id.user_id.id

            if not user_to_notify:
                continue

            dias_restantes = (asset.proximo_mantenimiento - hoy).days
            crear_alerta = False
            msg = ""

            if dias_restantes == 0:
                crear_alerta = True
                msg = _("Maintenance TODAY!")
            elif dias_restantes > 0:
                for alerta in plan.alerta_ids:
                    dias_para_alerta = alerta.valor * (
                        7 if alerta.unidad == "weeks" else 1
                    )
                    if dias_restantes == dias_para_alerta:
                        crear_alerta = True
                        msg = _(
                            "Reminder: maintenance in %(days)s days",
                            days=dias_restantes,
                        )
                        break
            elif dias_restantes < 0 and plan.alerta_recurrente:
                dias_atraso = abs(dias_restantes)
                if dias_atraso % 7 == 0:
                    crear_alerta = True
                    msg = _(
                        "URGENT! Maintenance overdue by %(days)s days",
                        days=dias_atraso,
                    )

            if crear_alerta:
                asset._create_maintenance_alert(
                    self.env["res.users"].browse(user_to_notify), msg
                )

    def _create_maintenance_alert(self, user, summary):
        """Avisa al responsable. Si no tiene el rol de inventario, el aviso no incluye
        datos del activo.
        """
        self.ensure_one()
        # Si la tarea programada se ejecuta más de una vez al día, no se repite el mismo
        # aviso
        already_sent = self.env["mail.activity"].search_count(
            [
                ("res_model", "=", self._name),
                ("res_id", "=", self.id),
                ("user_id", "=", user.id),
                ("summary", "=", summary),
                ("date_deadline", "=", self.proximo_mantenimiento),
            ],
            limit=1,
        )
        if already_sent:
            return
        values = {
            "res_id": self.id,
            "res_model_id": self.env.ref("Inventario.model_inventory_asset").id,
            "activity_type_id": self.env.ref("mail.mail_activity_data_todo").id,
            "summary": summary,
            "user_id": user.id,
            "date_deadline": self.proximo_mantenimiento,
        }
        if user.has_group("Inventario.group_inventory_admin"):
            values["note"] = _(
                "Check the plan '%(plan)s' for: %(asset)s. ID: %(id)s",
                plan=self.plan_id.nombre,
                asset=self.nombre,
                id=self.identificador_final,
            )
            self.env["mail.activity"].create(values)
            return

        values["note"] = _(
            "You are responsible for an asset with pending maintenance. Ask the "
            "inventory administrator for the details."
        )
        # La notificación estándar queda vinculada al activo y Odoo mostraría su nombre:
        # se omite (mail_activity_quick_update) y se envía una sin vincular
        activity = (
            self.env["mail.activity"]
            .with_context(mail_activity_quick_update=True)
            .create(values)
        )
        # Odoo calcula res_name al crear la actividad, por eso se sustituye después
        activity.res_name = _("Inventory asset")
        self.env["mail.thread"].sudo().message_notify(
            partner_ids=user.partner_id.ids, subject=summary, body=values["note"]
        )
        # La actividad suscribe al usuario, que recibiría por email los mensajes del
        # activo
        self.message_unsubscribe(partner_ids=user.partner_id.ids)
