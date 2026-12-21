# El modelo se reparte a propósito en varios archivos inventory_asset_*.py, por temas
# pylint: disable=consider-merging-classes-inherited
"""Avisos de mantenimiento que genera la tarea programada.

El aviso es una actividad para el responsable y un correo. El texto del correo está en
plantillas editables; el envío, en inventory_asset_mail.py.
"""

from datetime import datetime, time

from odoo import _, api, fields, models


class InventoryAsset(models.Model):
    _inherit = "inventory.asset"

    responsable_aviso_id = fields.Many2one(
        "hr.employee",
        string="Alert recipient",
        compute="_compute_responsable_aviso_id",
        help="Who receives the maintenance alerts: the responsible employee or, if "
        "the responsible is a department, its manager.",
    )
    dias_hasta_mantenimiento = fields.Integer(
        string="Days until maintenance",
        compute="_compute_dias_hasta_mantenimiento",
        help="Negative when the maintenance is overdue.",
    )

    @api.depends(
        "tipo_responsable",
        "responsable_empleado_id",
        "responsable_departamento_id.manager_id",
    )
    def _compute_responsable_aviso_id(self):
        for asset in self:
            if asset.tipo_responsable == "departamento":
                asset.responsable_aviso_id = (
                    asset.responsable_departamento_id.manager_id
                )
            else:
                asset.responsable_aviso_id = asset.responsable_empleado_id

    @api.depends("proximo_mantenimiento")
    def _compute_dias_hasta_mantenimiento(self):
        today = fields.Date.today()
        for asset in self:
            asset.dias_hasta_mantenimiento = (
                (asset.proximo_mantenimiento - today).days
                if asset.proximo_mantenimiento
                else 0
            )

    @api.model
    def check_maintenance_dates(self):
        today = fields.Date.today()
        for asset in self.search([("proximo_mantenimiento", "!=", False)]):
            user = asset.responsable_aviso_id.user_id
            if not asset.plan_id or not user:
                continue
            days = (asset.proximo_mantenimiento - today).days
            if asset._is_alert_day(days):
                asset._create_maintenance_alert(user, days)

    def _is_alert_day(self, days):
        """El día del mantenimiento, con la antelación de cada alerta del plan y, si
        está vencido, cada semana
        """
        self.ensure_one()
        plan = self.plan_id
        if days == 0:
            return True
        if days > 0:
            return any(
                days == alert.valor * (7 if alert.unidad == "weeks" else 1)
                for alert in plan.alerta_ids
            )
        return plan.alerta_recurrente and -days % 7 == 0

    def _alert_summary(self, days):
        """Resumen de la actividad, en el idioma del contexto"""
        if days == 0:
            return _("Maintenance TODAY!")
        if days > 0:
            return _("Reminder: maintenance in %(days)s days", days=days)
        return _("URGENT! Maintenance overdue by %(days)s days", days=-days)

    def _create_maintenance_alert(self, user, days):
        """Avisa al responsable con una actividad y un correo. Si no tiene el rol de
        inventario, ninguno de los dos incluye datos del activo.
        """
        self.ensure_one()
        asset = self.with_context(lang=user.lang)
        summary = asset._alert_summary(days)
        # Si la tarea programada se ejecuta más de una vez al día, no se repite el
        # aviso. No se compara el resumen: depende del idioma, y el de un aviso anterior
        # a la actualización o a un cambio de idioma no coincidiría
        already_sent = self.env["mail.activity"].search_count(
            [
                ("res_model", "=", self._name),
                ("res_id", "=", self.id),
                ("user_id", "=", user.id),
                ("date_deadline", "=", self.proximo_mantenimiento),
                ("create_date", ">=", datetime.combine(fields.Date.today(), time.min)),
            ],
            limit=1,
        )
        if already_sent:
            return
        with_role = user.has_group("Inventario.group_inventory_admin")
        note = (
            asset._alert_note_with_details()
            if with_role
            else asset._alert_note_restricted()
        )
        # mail_activity_quick_update: Odoo no envía su propio correo de actividad
        # asignada; el aviso por correo sale de la plantilla
        activity = (
            self.env["mail.activity"]
            .with_context(mail_activity_quick_update=True)
            .create(
                {
                    "res_id": self.id,
                    "res_model_id": self.env.ref("Inventario.model_inventory_asset").id,
                    "activity_type_id": self.env.ref("mail.mail_activity_data_todo").id,
                    "summary": summary,
                    "note": note,
                    "user_id": user.id,
                    "date_deadline": self.proximo_mantenimiento,
                }
            )
        )
        if with_role:
            self._send_maintenance_email("Inventario.mail_template_maintenance_alert")
            return
        # Odoo calcula res_name al crear la actividad, por eso se sustituye después
        activity.res_name = asset._alert_generic_name()
        self._send_maintenance_email(
            "Inventario.mail_template_maintenance_alert_restricted", linked=False
        )
        # La actividad suscribe al usuario, que recibiría por correo los mensajes del
        # activo
        self.message_unsubscribe(partner_ids=user.partner_id.ids)

    def _alert_note_with_details(self):
        return _(
            "Check the plan '%(plan)s' for: %(asset)s. ID: %(id)s",
            plan=self.plan_id.nombre,
            asset=self.nombre,
            id=self.identificador_final,
        )

    def _alert_note_restricted(self):
        return _(
            "You are responsible for an asset with pending maintenance. Ask the "
            "inventory administrator for the details."
        )

    def _alert_generic_name(self):
        return _("Inventory asset")
