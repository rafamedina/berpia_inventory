"""Códigos de los datos maestros y número del activo.

Forman el ID estandarizado y no se pueden repetir.
"""

from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestMasterDataValidation(TransactionCase):
    def setUp(self):
        super().setUp()
        self.Category = self.env["inventory.category"]
        self.Subcategory = self.env["inventory.subcategory"]
        self.Location = self.env["inventory.location"]
        self.Asset = self.env["inventory.asset"]

        self.cat = self.Category.create({"nombre": "EQUIPOS", "codigo": "HW"})
        self.subcat = self.Subcategory.create(
            {"nombre": "Portátil", "codigo": "LAP", "categoria_id": self.cat.id}
        )
        self.loc = self.Location.create({"nombre": "Oficina", "codigo": "OFC"})

    def test_codes_cannot_contain_dots_or_spaces(self):
        for model, vals in [
            (self.Category, {"nombre": "Con punto", "codigo": "A.B"}),
            (self.Location, {"nombre": "Con espacio", "codigo": "A B"}),
            (
                self.Subcategory,
                {"nombre": "Con punto", "codigo": "X.Y", "categoria_id": self.cat.id},
            ),
        ]:
            with (
                self.subTest(model=model._name),
                self.assertRaises(ValidationError),
                self.env.cr.savepoint(),
            ):
                model.create(vals)

    def test_category_and_location_codes_are_unique_including_archived(self):
        self.cat.action_archive()
        self.loc.action_archive()
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            self.Category.create({"nombre": "Otra", "codigo": "HW"})
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            self.Location.create({"nombre": "Otra", "codigo": "OFC"})

    def test_subcategory_code_unique_within_its_category(self):
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            self.Subcategory.create(
                {"nombre": "Otra", "codigo": "LAP", "categoria_id": self.cat.id}
            )

        # En otra categoría el ID estandarizado ya es distinto: se permite
        other_cat = self.Category.create({"nombre": "MÓVILES", "codigo": "MOV"})
        self.Subcategory.create(
            {"nombre": "Otra", "codigo": "LAP", "categoria_id": other_cat.id}
        )

    def test_asset_number_unique_including_archived(self):
        asset = self.Asset.create({"nombre": "Portátil 1"})
        asset.action_archive()
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            # Otro año de inclusión: el ID estandarizado cambia, pero el número no se
            # puede repetir
            self.Asset.create(
                {
                    "nombre": "Portátil 2",
                    "uuid_activo": asset.uuid_activo,
                    "anio_inclusion": "1999",
                }
            )
