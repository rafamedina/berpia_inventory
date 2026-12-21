"""Avisos de mantenimiento por correo: plantillas propias y no el correo de Odoo.

Quien no tiene el rol los recibe sin los datos del activo.
"""

from datetime import date, timedelta

from odoo.tests import TransactionCase
from odoo.tools import mute_logger
from odoo.tools.safe_eval import safe_eval

from odoo.addons.mail.tests.common import MailCase

TEMPLATE = "Inventario.mail_template_maintenance_alert"
TEMPLATE_RESTRICTED = "Inventario.mail_template_maintenance_alert_restricted"


class TestMaintenanceMail(TransactionCase, MailCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Los textos se comprueban en inglés aunque el idioma por defecto de la base
        # sea otro
        cls.env = cls.env(context=dict(cls.env.context, lang="en_US"))
        cls.env.company.email = "empresa@test.example"
        cls.group_inventory = cls.env.ref("Inventario.group_inventory_admin")
        cls.group_editor = cls.env.ref("mail.group_mail_template_editor")

        cat = cls.env["inventory.category"].create(
            {"nombre": "EQUIPOS", "codigo": "HW"}
        )
        sub = cls.env["inventory.subcategory"].create(
            {"nombre": "Servidor", "codigo": "SRV", "categoria_id": cat.id}
        )
        cls.plan = cls.env["plans.asset"].create(
            {
                "nombre": "Revisión mensual",
                "categoria_id": cat.id,
                "subcategoria_id": sub.id,
            }
        )
        cls.env["plans.alert"].create(
            {"plan_id": cls.plan.id, "valor": 1, "unidad": "weeks"}
        )

        cls.user_role = cls._create_user("inv_role", cls.group_inventory)
        cls.user_plain = cls._create_user("inv_plain")
        cls.asset_role = cls._create_asset("Servidor de nóminas", cls.user_role)
        cls.asset_plain = cls._create_asset("Portátil de dirección", cls.user_plain)

    @classmethod
    def _create_user(cls, login, *groups, lang="en_US"):
        return cls.env["res.users"].create(
            {
                "name": login,
                "login": login,
                "email": f"{login}@test.example",
                "lang": lang,
                "groups_id": [(4, cls.env.ref("base.group_user").id)]
                + [(4, group.id) for group in groups],
            }
        )

    @classmethod
    def _create_asset(cls, name, user):
        employee = cls.env["hr.employee"].create(
            {"name": f"Empleado {user.login}", "user_id": user.id}
        )
        return cls.env["inventory.asset"].create(
            {
                "nombre": name,
                "categoria_id": cls.plan.categoria_id.id,
                "subcategoria_id": cls.plan.subcategoria_id.id,
                "plan_id": cls.plan.id,
                "responsable_empleado_id": employee.id,
                "proximo_mantenimiento": date.today(),
            }
        )

    def _run_cron(self):
        with self.mock_mail_gateway():
            self.env["inventory.asset"].check_maintenance_dates()
        return self._new_mails

    def _mail_to(self, mails, user):
        return mails.filtered(lambda mail: user.partner_id in mail.recipient_ids)

    def _text(self, mail):
        """Cuerpo del correo sin saltos de línea ni espacios repetidos"""
        return " ".join(mail.body_html.split())

    # Contenido

    def test_with_role_email_has_the_asset_details(self):
        mail = self._mail_to(self._run_cron(), self.user_role)
        self.assertEqual(len(mail), 1)
        self.assertTrue(mail.subject.startswith("[Maintenance] Servidor de nóminas"))
        self.assertIn("is <strong>today</strong>", self._text(mail))
        self.assertIn(self.asset_role.identificador_final, mail.body_html)
        self.assertIn(self.plan.nombre, mail.body_html)
        self.assertIn("empresa@test.example", mail.email_from)
        # El aviso queda en el historial del activo
        self.assertEqual(mail.mail_message_id.model, "inventory.asset")
        self.assertEqual(mail.mail_message_id.res_id, self.asset_role.id)

    def test_without_role_email_has_no_asset_details(self):
        mail = self._mail_to(self._run_cron(), self.user_plain)
        self.assertEqual(len(mail), 1)
        self.assertTrue(mail.subject.startswith("[Maintenance] Pending maintenance"))
        self.assertIn("Ask the inventory administrator", self._text(mail))
        for secret in (
            self.asset_plain.nombre,
            self.asset_plain.identificador_final,
            self.plan.nombre,
        ):
            self.assertNotIn(secret, mail.subject)
            self.assertNotIn(secret, mail.body_html)
        # Sin vincular: Odoo no muestra el nombre ni el botón para abrir el activo
        self.assertFalse(mail.mail_message_id.model)
        self.assertNotIn("View in Berpia", mail.body_html)
        self.assertIn("without the asset details", self.asset_plain.message_ids[0].body)

    def test_overdue_and_upcoming_texts(self):
        self.asset_role.proximo_mantenimiento = date.today() + timedelta(days=7)
        self.asset_plain.proximo_mantenimiento = date.today() - timedelta(days=14)
        mails = self._run_cron()
        self.assertIn("7 days", self._text(self._mail_to(mails, self.user_role)))
        self.assertIn(
            "14 days overdue", self._text(self._mail_to(mails, self.user_plain))
        )

    def test_layout(self):
        mail = self._mail_to(self._run_cron(), self.user_role)
        self.assertIn("Asset maintenance", mail.body_html)
        self.assertIn("Kind regards", mail.body_html)
        self.assertIn(self.env.company.name, mail.body_html)
        self.assertIn("View in Berpia", mail.body_html)
        self.assertNotIn("Powered by", mail.body_html)

    # Solo nuestro correo, una vez

    def test_odoo_activity_email_is_not_sent(self):
        mails = self._run_cron()
        self.assertEqual(len(mails), 2, "Un correo por responsable, el de la plantilla")
        self.assertFalse(mails.filtered(lambda m: "assigned to you" in m.subject))
        # La actividad sí se crea, para la lista de tareas del responsable
        self.assertEqual(len(self.asset_role.activity_ids), 1)
        self.assertEqual(len(self.asset_plain.activity_ids), 1)

    def test_alert_already_sent_in_another_language(self):
        """Un aviso de hoy con el resumen en otro idioma (por ejemplo, de la versión
        anterior, que lo escribía siempre en español) cuenta como enviado
        """
        self.env["mail.activity"].create(
            {
                "res_model_id": self.env.ref("Inventario.model_inventory_asset").id,
                "res_id": self.asset_role.id,
                "activity_type_id": self.env.ref("mail.mail_activity_data_todo").id,
                "summary": "¡Mantenimiento HOY!",
                "user_id": self.user_role.id,
                "date_deadline": self.asset_role.proximo_mantenimiento,
            }
        )
        mails = self._run_cron()
        self.assertFalse(self._mail_to(mails, self.user_role))
        self.assertEqual(len(self.asset_role.activity_ids), 1)
        self.assertTrue(self._mail_to(mails, self.user_plain))

    def test_cron_twice_sends_once(self):
        self._run_cron()
        self.assertFalse(self._run_cron())

    def test_recipient_language(self):
        if not self.env["res.lang"]._lang_get("es_ES"):
            self.skipTest("El español no está instalado en la base de datos de tests")
        # Usuarios creados ya en español: si el idioma cambia en la misma transacción
        # que el envío, Odoo elige el del diseño con el valor anterior
        user_role = self._create_user("inv_role_es", self.group_inventory, lang="es_ES")
        user_plain = self._create_user("inv_plain_es", lang="es_ES")
        self._create_asset("Servidor de copias", user_role)
        asset_plain = self._create_asset("Portátil de recepción", user_plain)
        mails = self._run_cron()
        for user in (user_role, user_plain):
            mail = self._mail_to(mails, user)
            self.assertTrue(mail.subject.startswith("[Mantenimiento]"), mail.subject)
            self.assertIn("Un saludo", mail.body_html)
            self.assertIn('lang="es_ES"', mail.body_html)
        self.assertEqual(asset_plain.activity_ids.summary, "¡Mantenimiento HOY!")

    def test_recipient_without_email(self):
        self.user_role.partner_id.email = False
        mails = self._run_cron()
        self.assertFalse(self._mail_to(mails, self.user_role))
        self.assertIn("was not sent", self.asset_role.message_ids[0].body)
        self.assertTrue(self._mail_to(mails, self.user_plain))

    # Plantillas editables

    def test_updates_keep_edited_templates(self):
        for xmlid in (TEMPLATE, TEMPLATE_RESTRICTED):
            module, name = xmlid.split(".")
            data = self.env["ir.model.data"].search(
                [("module", "=", module), ("name", "=", name)]
            )
            self.assertTrue(data.noupdate, xmlid)

    def test_only_template_editors_see_the_menu(self):
        editor = self._create_user(
            "inv_editor", self.group_inventory, self.group_editor
        )
        action = self.env.ref("Inventario.action_inventory_mail_templates")
        templates = (
            self.env["mail.template"].with_user(editor).search(safe_eval(action.domain))
        )
        self.assertEqual(
            templates, self.env.ref(TEMPLATE) | self.env.ref(TEMPLATE_RESTRICTED)
        )
        menu = self.env.ref("Inventario.menu_config_mail_templates")
        self.assertIn(menu.id, menu.with_user(editor)._visible_menu_ids())
        if not self.user_role.has_group("mail.group_mail_template_editor"):
            self.assertNotIn(
                menu.id, menu.with_user(self.user_role)._visible_menu_ids()
            )

    def test_edited_template_is_used(self):
        self.env.ref(TEMPLATE).write(
            {
                "subject": "Revisa {{ object.nombre }}",
                "body_html": "<p>Texto del cliente</p>",
            }
        )
        mail = self._mail_to(self._run_cron(), self.user_role)
        self.assertEqual(mail.subject, "Revisa Servidor de nóminas")
        self.assertIn("Texto del cliente", mail.body_html)

    def test_broken_template_is_restored_and_sent(self):
        template = self.env.ref(TEMPLATE_RESTRICTED)
        original = template.subject
        template.subject = "{{ object.no_existe }}"
        with mute_logger(
            "odoo.addons.mail.models.mail_render_mixin",
            "odoo.addons.Inventario.models.inventory_asset_mail",
        ):
            mails = self._run_cron()
        self.assertEqual(template.subject, original)
        self.assertEqual(len(self._mail_to(mails, self.user_plain)), 1)
        restored = mails.filtered(lambda m: "Email template restored" in m.subject)
        self.assertIn(self.user_role.partner_id, restored.recipient_ids)

    def test_deleted_template_does_not_block_the_cron(self):
        self.env.ref(TEMPLATE).unlink()
        mails = self._run_cron()
        self.assertFalse(self._mail_to(mails, self.user_role))
        self.assertIn("template no longer exists", self.asset_role.message_ids[0].body)
        self.assertTrue(self._mail_to(mails, self.user_plain))
