"""Acceso al módulo solo con el rol "Administrador Inventario"."""

from odoo.exceptions import AccessError
from odoo.tests.common import TransactionCase


class TestSecurityGroups(TransactionCase):
    def test_security_group_creation(self):
        """Verificar que el grupo de seguridad se ha creado correctamente."""
        group = self.env.ref("Inventario.group_inventory_admin")
        self.assertTrue(
            group, "El grupo de seguridad 'Administrador Inventario' no fue encontrado."
        )
        self.assertEqual(group.name, "Administrador Inventario")

        category = self.env.ref("Inventario.module_category_inventory")
        self.assertTrue(category, "La categoría del módulo no fue encontrada.")
        self.assertEqual(group.category_id.id, category.id)

    def test_group_users(self):
        """Verificar que el superusuario está en el grupo por defecto."""
        group = self.env.ref("Inventario.group_inventory_admin")
        admin_user = self.env.ref("base.user_admin")
        self.assertIn(
            admin_user,
            group.users,
            "El usuario administrador debería estar en el grupo.",
        )

    def test_restricted_access(self):
        """Verificar que un usuario sin el grupo no puede acceder a los activos."""
        # Creamos un usuario normal sin el grupo de inventario
        user_no_access = self.env["res.users"].create(
            {
                "name": "Test User No Access",
                "login": "test_no_access",
                "groups_id": [(6, 0, [self.env.ref("base.group_user").id])],
            }
        )

        # Intentamos crear un activo con ese usuario
        # (Usamos sudo() para crear el registro inicial, luego probamos acceso)
        asset = self.env["inventory.asset"].sudo().create({"nombre": "Asset Prueba"})

        with self.assertRaises(AccessError):
            asset.with_user(user_no_access).read(["nombre"])

    def test_granted_access(self):
        """Verificar que un usuario con el grupo SI puede acceder a los activos."""
        # Creamos un usuario con el grupo de inventario
        user_access = self.env["res.users"].create(
            {
                "name": "Test User Access",
                "login": "test_access",
                "groups_id": [
                    (
                        6,
                        0,
                        [
                            self.env.ref("base.group_user").id,
                            self.env.ref("Inventario.group_inventory_admin").id,
                        ],
                    )
                ],
            }
        )

        # Intentamos leer un activo con ese usuario
        asset = self.env["inventory.asset"].sudo().create({"nombre": "Asset Prueba"})

        # Esto NO debería lanzar AccessError
        res = asset.with_user(user_access).read(["nombre"])
        self.assertEqual(res[0]["nombre"], "Asset Prueba")

    def test_menu_visibility(self):
        """Verificar que el menú raíz solo es visible para el rol Administrador
        Inventario.
        """
        menu = self.env.ref("Inventario.menu_inventory_root")

        user_no_access = self.env["res.users"].create(
            {
                "name": "Menu No Access",
                "login": "menu_no_access",
                "groups_id": [(6, 0, [self.env.ref("base.group_user").id])],
            }
        )

        user_access = self.env["res.users"].create(
            {
                "name": "Menu Access",
                "login": "menu_access",
                "groups_id": [
                    (
                        6,
                        0,
                        [
                            self.env.ref("base.group_user").id,
                            self.env.ref("Inventario.group_inventory_admin").id,
                        ],
                    )
                ],
            }
        )

        # Verificar visibilidad (Odoo filtra los menús en la carga del cliente,
        # pero podemos verificar si el usuario tiene el grupo requerido)
        self.assertFalse(
            menu.with_user(user_no_access)._filter_visible_menus(),
            "El menú NO debería ser visible para un usuario sin el grupo.",
        )

        self.assertTrue(
            menu.with_user(user_access)._filter_visible_menus(),
            "El menú DEBERÍA ser visible para un usuario con el grupo.",
        )

    def test_only_inventory_admin_has_access(self):
        """Ningún modelo del módulo debe ser accesible sin el rol, ni siquiera para RRHH"""
        hr_manager = self.env["res.users"].create(
            {
                "name": "HR Manager",
                "login": "hr_manager_no_inventory",
                "groups_id": [(6, 0, [self.env.ref("hr.group_hr_manager").id])],
            }
        )
        inventory_admin = self.env["res.users"].create(
            {
                "name": "Inventory Admin",
                "login": "inventory_admin_acl",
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
        for model_name in (
            "inventory.asset",
            "inventory.asset.history",
            "inventory.asset.maintenance",
            "inventory.asset.maintenance.line",
            "inventory.category",
            "inventory.subcategory",
            "inventory.location",
            "plans.asset",
            "plans.task",
            "plans.alert",
        ):
            for operation in ("read", "write", "create", "unlink"):
                with self.subTest(model=model_name, operation=operation):
                    self.assertFalse(
                        self.env[model_name].with_user(hr_manager).has_access(operation)
                    )
                    # El historial de asignaciones es de solo lectura, también para el
                    # rol
                    allowed = (
                        model_name != "inventory.asset.history" or operation == "read"
                    )
                    self.assertEqual(
                        self.env[model_name]
                        .with_user(inventory_admin)
                        .has_access(operation),
                        allowed,
                    )

    def test_employee_asset_fields_require_role(self):
        """RRHH sin el rol puede leer empleados, pero no sus datos de inventario"""
        hr_user = self.env["res.users"].create(
            {
                "name": "HR User",
                "login": "hr_user_no_inventory",
                "groups_id": [(6, 0, [self.env.ref("hr.group_hr_user").id])],
            }
        )
        employee = self.env["hr.employee"].create({"name": "Empleado"})
        self.env["inventory.asset"].create(
            {"nombre": "Portátil", "responsable_empleado_id": employee.id}
        )
        self.env.flush_all()
        self.env.invalidate_all()
        employee = employee.with_user(hr_user)
        asset_fields = {
            "current_responsible_asset_ids",
            "current_owner_asset_ids",
            "asset_history_ids",
            "historical_asset_ids",
            "asset_count",
        }

        # Leer todos los campos no debe fallar ni incluir los de inventario
        self.assertFalse(asset_fields & set(employee.read()[0]))
        for field_name in asset_fields:
            with self.subTest(field=field_name), self.assertRaises(AccessError):
                employee.read([field_name])

    def test_employee_search_by_assets_requires_role(self):
        """Sin el rol no se puede deducir quién tiene activos filtrando empleados"""
        group_hr = self.env.ref("hr.group_hr_user").id
        group_inventory = self.env.ref("Inventario.group_inventory_admin").id
        hr_user = self.env["res.users"].create(
            {"name": "HR", "login": "hr_search", "groups_id": [(6, 0, [group_hr])]}
        )
        both = self.env["res.users"].create(
            {
                "name": "Both",
                "login": "both_search",
                "groups_id": [(6, 0, [group_hr, group_inventory])],
            }
        )
        employee = self.env["hr.employee"].create({"name": "Empleado"})
        self.env["inventory.asset"].create(
            {"nombre": "Portátil", "responsable_empleado_id": employee.id}
        )
        self.env.flush_all()

        domain = [("current_responsible_asset_ids", "!=", False)]
        nested = [("parent_id", "any", domain)]
        Employee = self.env["hr.employee"]
        self.assertIn(employee, Employee.with_user(both).search(domain))
        self.assertIn(
            employee, Employee.with_user(hr_user).search([("name", "=", "Empleado")])
        )
        for search_domain in (
            domain,
            ["!", *domain],
            nested,
            [("parent_id.asset_history_ids", "!=", False)],
            [("current_owner_asset_ids", "=", False)],
            [("historical_asset_ids", "!=", False)],
            [("asset_count", ">", 0)],
        ):
            with self.subTest(domain=search_domain):
                with self.assertRaises(AccessError):
                    Employee.with_user(hr_user).search(search_domain)
                with self.assertRaises(AccessError):
                    Employee.with_user(hr_user).read_group(
                        search_domain, ["id:count"], ["department_id"]
                    )
        with self.assertRaises(AccessError):
            self.env["hr.department"].with_user(hr_user).search(
                [("member_ids.current_responsible_asset_ids", "!=", False)]
            )
