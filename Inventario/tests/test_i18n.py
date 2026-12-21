"""Los textos se escriben en inglés y se traducen al español con i18n/es.po."""

from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestI18n(TransactionCase):
    def setUp(self):
        super().setUp()
        if not self.env["res.lang"]._lang_get("es_ES"):
            self.skipTest("El español no está instalado en la base de datos de tests")
        self.env_es = self.env(context=dict(self.env.context, lang="es_ES"))

    def test_labels_in_spanish(self):
        group = self.env_es.ref("Inventario.group_inventory_admin")
        self.assertEqual(group.name, "Administrador Inventario")
        fields = self.env_es["inventory.asset"].fields_get(["plan_id", "active"])
        self.assertEqual(fields["plan_id"]["string"], "Plan de Mantenimiento")
        self.assertEqual(fields["active"]["string"], "Activo")

    def test_messages_in_spanish(self):
        with self.assertRaisesRegex(ValidationError, "no puede contener puntos"):
            self.env_es["inventory.category"].create({"nombre": "X", "codigo": "A.B"})
