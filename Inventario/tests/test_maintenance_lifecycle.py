"""Ciclo de mantenimiento y avisos al responsable."""

from datetime import date, timedelta

from odoo import fields
from odoo.tests import common


class TestMaintenanceLifecycle(common.TransactionCase):
    def setUp(self):
        super().setUp()
        # Textos en inglés: sin idioma en el contexto, _() usaría el del usuario
        self.env = self.env(context=dict(self.env.context, lang="en_US"))
        self.Category = self.env["inventory.category"]
        self.Subcategory = self.env["inventory.subcategory"]
        self.Location = self.env["inventory.location"]
        self.Plan = self.env["plans.asset"]
        self.Asset = self.env["inventory.asset"]
        self.Employee = self.env["hr.employee"]

        # Setup basic data
        self.cat = self.Category.create({"nombre": "EQUIPOS", "codigo": "HW"})
        self.subcat = self.Subcategory.create(
            {"nombre": "Servidor", "codigo": "SRV", "categoria_id": self.cat.id}
        )
        self.loc = self.Location.create({"nombre": "Data Center", "codigo": "DC"})

        # Create a maintenance plan: Monthly (30 days)
        self.plan = self.Plan.create(
            {
                "nombre": "Monthly Server Check",
                "categoria_id": self.cat.id,
                "subcategoria_id": self.subcat.id,
                "periodicidad": "30",
            }
        )

        # Create an employee with a user linked
        self.user = self.env["res.users"].create(
            {
                "name": "Maintenance Tech",
                "login": "tech",
                "email": "tech@example.com",
                "lang": "en_US",
            }
        )
        self.tech = self.Employee.create({"name": "John Tech", "user_id": self.user.id})

        # Create the asset
        self.asset = self.Asset.create(
            {
                "nombre": "Main Server",
                "categoria_id": self.cat.id,
                "subcategoria_id": self.subcat.id,
                "ubicacion_id": self.loc.id,
                "plan_id": self.plan.id,
                "tipo_responsable": "empleado",
                "responsable_empleado_id": self.tech.id,
            }
        )

    def test_maintenance_alert_generation(self):
        """Test that check_maintenance_dates creates an activity when due"""
        hoy = date.today()

        # Case 1: Maintenance is due today
        self.asset.proximo_mantenimiento = hoy
        self.Asset.check_maintenance_dates()

        activities = self.env["mail.activity"].search(
            [("res_id", "=", self.asset.id), ("res_model", "=", "inventory.asset")]
        )
        self.assertTrue(
            activities, "An activity should have been created for maintenance due today"
        )
        self.assertIn("Maintenance TODAY!", activities[0].summary)

        # Case 2: Maintenance is due in the future (matching an alert)
        self.env["plans.alert"].create(
            {"plan_id": self.plan.id, "valor": 1, "unidad": "weeks"}
        )

        self.asset.proximo_mantenimiento = hoy + timedelta(days=7)
        self.Asset.check_maintenance_dates()

        new_activities = self.env["mail.activity"].search(
            [
                ("res_id", "=", self.asset.id),
                ("res_model", "=", "inventory.asset"),
                ("summary", "like", "Reminder"),
            ]
        )
        self.assertTrue(
            new_activities,
            "An alert activity should have been created for maintenance in 1 week",
        )

    def test_maintenance_alert_not_duplicated(self):
        """Si la tarea programada se ejecuta dos veces el mismo día, el aviso no se
        repite
        """
        self.asset.proximo_mantenimiento = date.today()
        self.Asset.check_maintenance_dates()
        self.Asset.check_maintenance_dates()

        activities = self.env["mail.activity"].search(
            [("res_id", "=", self.asset.id), ("res_model", "=", "inventory.asset")]
        )
        self.assertEqual(len(activities), 1)

    def test_maintenance_done_flow(self):
        """Test that action_maintenance_done updates dates correctly"""
        hoy = fields.Date.today()
        self.asset.proximo_mantenimiento = hoy

        # Call the action
        self.asset.action_maintenance_done()

        self.assertEqual(
            self.asset.ultimomantenimiento, hoy, "Last maintenance date should be today"
        )
        expected_next = hoy + timedelta(days=30)
        self.assertEqual(
            self.asset.proximo_mantenimiento,
            expected_next,
            "Next maintenance date should be in 30 days",
        )

        # Verify message post
        messages = self.asset.message_ids.mapped("body")
        self.assertTrue(
            any("Task completed" in m for m in messages),
            "A message should be posted when maintenance is done",
        )

    def test_finish_maintenance_closes_alerts(self):
        """Finalizar un mantenimiento debe cerrar las alertas creadas por el cron"""
        inventory_admin = self.env["res.users"].create(
            {
                "name": "Inventory Admin",
                "login": "inventory_admin_alerts",
                "email": "inventory_admin_alerts@example.com",
                "groups_id": [
                    (
                        6,
                        0,
                        [
                            self.env.ref("base.group_user").id,
                            self.env.ref("Inventario.group_inventory_admin").id,
                        ],
                    ),
                ],
            }
        )
        self.asset.proximo_mantenimiento = date.today()
        self.Asset.check_maintenance_dates()
        self.assertEqual(len(self.asset.activity_ids), 1)

        # Una actividad de otro tipo no es una alerta y debe seguir abierta
        call = self.asset.activity_schedule(
            "mail.mail_activity_data_call", user_id=self.user.id
        )

        asset = self.asset.with_user(inventory_admin)
        asset.action_start_maintenance()
        asset.action_finish_maintenance()

        self.asset.invalidate_recordset(["activity_ids"])
        self.assertEqual(
            self.asset.activity_ids,
            call,
            "Las alertas de mantenimiento deberían haberse cerrado",
        )

    def test_alert_without_role_hides_asset_data(self):
        """El responsable sin el rol recibe el aviso, pero sin datos del activo"""
        self.asset.proximo_mantenimiento = date.today()
        for notification_type in ("email", "inbox"):
            with self.subTest(notification_type=notification_type):
                self.user.notification_type = notification_type
                last_message = self.env["mail.message"].search(
                    [], order="id desc", limit=1
                )
                self.Asset.check_maintenance_dates()

                activity = self.asset.activity_ids.filtered(
                    lambda a: a.user_id == self.user
                )
                self.assertEqual(len(activity), 1)
                self.assertEqual(activity.summary, "Maintenance TODAY!")
                messages = self.env["mail.message"].search(
                    [
                        ("id", ">", last_message.id),
                        ("partner_ids", "in", self.user.partner_id.ids),
                    ]
                )
                self.assertEqual(
                    len(messages), 1, "El responsable debe recibir una notificación"
                )
                # Odoo muestra en la bandeja el nombre real del documento vinculado
                self.assertFalse(messages.model)
                self.assertFalse(messages.res_id)

                mails = self.env["mail.mail"].search(
                    [("mail_message_id", "in", messages.ids)]
                )
                texts = [
                    activity.res_name,
                    activity.note,
                    messages.subject,
                    messages.body,
                    messages.record_name,
                    messages.reply_to,
                    *mails.mapped("body_html"),
                ]
                for text in filter(None, texts):
                    for secret in (
                        self.asset.nombre,
                        self.asset.identificador_final,
                        self.plan.nombre,
                    ):
                        self.assertNotIn(secret, text)

                self.assertNotIn(
                    self.user.partner_id,
                    self.asset.message_partner_ids,
                    "Como seguidor recibiría mensajes del activo",
                )
                activity.with_user(self.user).action_done()
                self.assertFalse(self.asset.activity_ids)

    def test_alert_with_role_includes_asset_data(self):
        """El responsable con el rol sigue viendo los datos del activo"""
        self.user.groups_id += self.env.ref("Inventario.group_inventory_admin")
        self.asset.proximo_mantenimiento = date.today()
        self.Asset.check_maintenance_dates()
        self.assertEqual(self.asset.activity_ids.res_name, self.asset.nombre)
        self.assertIn(self.asset.identificador_final, self.asset.activity_ids.note)
