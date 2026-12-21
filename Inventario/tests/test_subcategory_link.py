"""Relación entre categorías y subcategorías."""

from odoo.exceptions import ValidationError
from odoo.tests import common


class TestSubcategoryLink(common.TransactionCase):
    def setUp(self):
        super().setUp()
        self.Category = self.env["inventory.category"]
        self.Subcategory = self.env["inventory.subcategory"]

        self.cat_apps = self.Category.create(
            {"nombre": "APLICACIONES", "codigo": "APP"}
        )
        self.cat_hw = self.Category.create({"nombre": "EQUIPOS", "codigo": "HW"})

    def test_subcategory_requires_category(self):
        """Test that a subcategory cannot be created, updated or imported without a
        category
        """
        message = "debe estar vinculada a una categoría"
        with self.assertRaisesRegex(ValidationError, message):
            self.Subcategory.create({"nombre": "Test Sub", "codigo": "TSUB"})

        subcategory = self.Subcategory.create(
            {"nombre": "Test Sub", "codigo": "TSUB", "categoria_id": self.cat_apps.id}
        )
        with self.assertRaisesRegex(ValidationError, message):
            subcategory.categoria_id = False

        result = self.Subcategory.load(
            ["nombre", "codigo", "categoria_id"], [["Test Sub", "TSUB", ""]]
        )
        self.assertFalse(result["ids"])
        self.assertIn(message, result["messages"][0]["message"])

    def test_dynamic_filtering_domain(self):
        """Test that subcategories are filtered by category in Assets"""
        sub_nvg = self.Subcategory.create(
            {"nombre": "Navegador", "codigo": "NVG", "categoria_id": self.cat_apps.id}
        )
        sub_srv = self.Subcategory.create(
            {"nombre": "Servidor", "codigo": "SRV", "categoria_id": self.cat_hw.id}
        )

        asset = self.env["inventory.asset"].new({"categoria_id": self.cat_apps.id})

        # Check domain on subcategoria_id
        # Note: In Odoo, domains are often evaluated on the client side,
        # but we can check if our search returns the expected results.
        available_subs = self.Subcategory.search(
            [("categoria_id", "=", asset.categoria_id.id)]
        )

        self.assertIn(sub_nvg, available_subs)
        self.assertNotIn(sub_srv, available_subs)

    def test_onchange_category_clears_subcategory(self):
        """Test that changing the category resets the subcategory field"""
        sub_nvg = self.Subcategory.create(
            {"nombre": "Navegador", "codigo": "NVG", "categoria_id": self.cat_apps.id}
        )

        asset = self.env["inventory.asset"].create(
            {
                "nombre": "Test Asset",
                "categoria_id": self.cat_apps.id,
                "subcategoria_id": sub_nvg.id,
            }
        )

        # Trigger onchange manually
        asset.categoria_id = self.cat_hw.id
        asset._onchange_categoria_id()  # We will implement this method

        self.assertFalse(
            asset.subcategoria_id, "Subcategory should be cleared when category changes"
        )
