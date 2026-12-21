"""Protección del historial, de los mantenimientos cerrados y de los datos maestros."""

from datetime import date

from odoo.exceptions import AccessError, UserError
from odoo.tests import common


class TestDataProtection(common.TransactionCase):
    """Protección del historial, de los mantenimientos cerrados y de los datos maestros"""

    def setUp(self):
        super().setUp()
        self.inventory_admin = self._create_user(
            "inv_protection", "Inventario.group_inventory_admin"
        )
        self.cat = self.env["inventory.category"].create(
            {"nombre": "EQUIPOS", "codigo": "HW"}
        )
        self.subcat = self.env["inventory.subcategory"].create(
            {"nombre": "Laptop", "codigo": "LAP", "categoria_id": self.cat.id}
        )
        self.loc = self.env["inventory.location"].create(
            {"nombre": "Oficina", "codigo": "OFI"}
        )
        self.plan = self.env["plans.asset"].create(
            {
                "nombre": "Plan",
                "categoria_id": self.cat.id,
                "subcategoria_id": self.subcat.id,
                "tarea_ids": [(0, 0, {"name": "Tarea 1"})],
            }
        )
        # Todo se ejecuta con el rol de inventario, sin derechos de administración de
        # Odoo
        self.asset = self._create_asset()

    def _create_user(self, login, *groups, **values):
        groups = [self.env.ref(xmlid).id for xmlid in ("base.group_user", *groups)]
        return self.env["res.users"].create(
            {
                "name": login,
                "login": login,
                "email": f"{login}@example.com",
                "groups_id": [(6, 0, groups)],
                **values,
            }
        )

    def _create_asset(self, **values):
        return (
            self.env["inventory.asset"]
            .with_user(self.inventory_admin)
            .create(
                {
                    "nombre": "Portátil",
                    "categoria_id": self.cat.id,
                    "subcategoria_id": self.subcat.id,
                    "ubicacion_id": self.loc.id,
                    "plan_id": self.plan.id,
                    **values,
                }
            )
        )

    def _close_maintenance(self):
        self.asset.action_start_maintenance()
        maintenance = self.asset.mantenimiento_activo_id
        self.asset.action_finish_maintenance()
        return maintenance

    # --- Historial ---
    def test_asset_with_closed_maintenance_cannot_be_deleted(self):
        maintenance = self._close_maintenance()
        with self.assertRaises(UserError):
            self.asset.unlink()
        self.assertTrue(maintenance.exists())

    def test_asset_with_assignment_history_cannot_be_deleted(self):
        employee = self.env["hr.employee"].create({"name": "Ana"})
        asset = self._create_asset(responsable_empleado_id=employee.id)
        with self.assertRaises(UserError):
            asset.unlink()

    def test_asset_deletion_still_possible(self):
        """Sin historial lo borra el rol; con historial, solo un administrador de Odoo"""
        unused_asset = self._create_asset()
        unused_asset.unlink()
        self.assertFalse(unused_asset.exists())

        self._close_maintenance()
        self.asset.with_user(self.env.ref("base.user_admin")).unlink()
        self.assertFalse(self.asset.exists())

    def test_history_is_read_only_but_still_recorded(self):
        first, second = self.env["hr.employee"].create(
            [{"name": "Ana"}, {"name": "Luis"}]
        )
        asset = self._create_asset(
            responsable_empleado_id=first.id, propietario_empleado_id=first.id
        )
        asset.write(
            {"responsable_empleado_id": second.id, "propietario_empleado_id": second.id}
        )

        history = asset.history_ids
        self.assertEqual(len(history), 4)
        self.assertEqual(history.create_uid, self.inventory_admin)
        with self.assertRaises(AccessError):
            history.unlink()
        with self.assertRaises(AccessError):
            history.write({"date": "2000-01-01"})

    def test_history_keeps_name_of_deleted_employee(self):
        first, second = self.env["hr.employee"].create(
            [{"name": "Ana"}, {"name": "Luis"}]
        )
        asset = self._create_asset(responsable_empleado_id=first.id)
        asset.responsable_empleado_id = second
        (first | second).unlink()
        self.env.invalidate_all()

        self.assertFalse(asset.history_ids.new_employee_id)
        last, initial = asset.history_ids
        self.assertEqual(
            (last.old_employee_name, last.new_employee_name), ("Ana", "Luis")
        )
        self.assertEqual(initial.new_employee_name, "Ana")

    # --- Mantenimientos cerrados ---
    def test_closed_maintenance_is_locked(self):
        maintenance = self._close_maintenance()
        line = maintenance.checklist_line_ids
        forbidden = {
            "reabrir": lambda: maintenance.write({"state": "in_progress"}),
            "cambiar fecha": lambda: maintenance.write({"fecha_fin": "2000-01-01"}),
            "borrar línea": line.unlink,
            "borrar línea desde la ficha": lambda: maintenance.write(
                {"checklist_line_ids": [(2, line.id, 0)]}
            ),
            "desmarcar línea": lambda: line.write({"is_done": True}),
            "añadir línea": lambda: maintenance.write(
                {"checklist_line_ids": [(0, 0, {"name": "Nueva"})]}
            ),
        }
        for name, action in forbidden.items():
            with self.subTest(action=name), self.assertRaises(UserError):
                action()

        # Las notas y evidencias se pueden completar después y quedan registradas
        line.write({"notes": "Nota posterior"})
        maintenance.write({"notas_generales": "Observación"})
        self.assertEqual(line.notes, "Nota posterior")

    def test_open_maintenance_is_editable(self):
        self.asset.action_start_maintenance()
        maintenance = self.asset.mantenimiento_activo_id
        maintenance.checklist_line_ids.write({"is_done": True})
        maintenance.write({"checklist_line_ids": [(0, 0, {"name": "Extra"})]})
        maintenance.checklist_line_ids[-1].unlink()
        self.assertEqual(maintenance.checklist_line_ids.mapped("is_done"), [True])

    def test_finish_asset_linked_to_closed_maintenance(self):
        """Activos duplicados con versiones antiguas: comparten un mantenimiento ya
        cerrado
        """
        maintenance = self._close_maintenance()
        self.env.flush_all()
        self.asset.sudo().write(
            {
                "estado_mantenimiento_proceso": "en_proceso",
                "mantenimiento_activo_id": maintenance.id,
            }
        )
        self.asset.action_finish_maintenance()
        self.assertFalse(self.asset.mantenimiento_activo_id)

    def test_deleting_open_maintenance_releases_asset(self):
        self.asset.action_start_maintenance()
        self.asset.mantenimiento_activo_id.unlink()
        self.env.invalidate_all()
        self.assertEqual(self.asset.estado_mantenimiento_proceso, "no_iniciado")
        self.asset.action_start_maintenance()
        self.assertEqual(self.asset.estado_mantenimiento_proceso, "en_proceso")

    def test_maintenance_buttons_depend_on_active_maintenance(self):
        """Un activo que quedó bloqueado "En proceso" debe poder iniciar otro
        mantenimiento
        """
        arch = self.env["inventory.asset"].get_view(
            self.env.ref("Inventario.view_inventory_asset_form").id
        )["arch"]
        self.assertIn('invisible="mantenimiento_activo_id"', arch)
        self.assertIn('invisible="not mantenimiento_activo_id"', arch)

    # --- Datos maestros ---
    def test_master_data_in_use_cannot_be_deleted(self):
        category = self.env["inventory.category"].create(
            {"nombre": "Otra", "codigo": "OT"}
        )
        subcategory = self.env["inventory.subcategory"].create(
            {"nombre": "Sub", "codigo": "SUB", "categoria_id": category.id}
        )
        location = self.env["inventory.location"].create(
            {"nombre": "Almacén", "codigo": "ALM"}
        )
        asset = self._create_asset(
            categoria_id=category.id,
            subcategoria_id=subcategory.id,
            ubicacion_id=location.id,
            plan_id=False,
        )
        for archived in (False, True):
            asset.active = not archived
            for record in (subcategory, category, location):
                with (
                    self.subTest(model=record._name, archived=archived),
                    self.assertRaises(UserError),
                ):
                    record.with_user(self.inventory_admin).unlink()

        # Borrar la categoría también borraría la subcategoría, aunque el activo tenga
        # otra categoría
        asset.categoria_id = self.cat
        with self.assertRaises(UserError):
            category.unlink()

        asset.unlink()
        subcategory.unlink()
        category.unlink()
        location.unlink()

    # --- Usuarios sin email ---
    def test_maintenance_without_user_email(self):
        user = self._create_user(
            "inv_no_email", "Inventario.group_inventory_admin", email=False
        )
        responsible = self.env["hr.employee"].create(
            {"name": "Ana", "user_id": self.inventory_admin.id}
        )
        self.asset.write(
            {
                "responsable_empleado_id": responsible.id,
                "proximo_mantenimiento": date.today(),
            }
        )
        self.env["inventory.asset"].check_maintenance_dates()
        self.assertTrue(self.asset.activity_ids)

        asset = self.asset.with_user(user)
        asset.action_start_maintenance()
        maintenance = asset.mantenimiento_activo_id
        maintenance.checklist_line_ids.write({"notes": "Nota", "is_done": True})
        maintenance.write({"notas_generales": "Observación"})
        asset.action_finish_maintenance()

        self.assertEqual(asset.estado_mantenimiento_proceso, "realizado")
        message = asset.message_ids.filtered(
            lambda m: "registrado en el historial" in m.body
        )
        self.assertEqual(message.author_id, user.partner_id)

    # --- Propietario ---
    def test_owned_asset_cannot_be_archived_or_deleted(self):
        """El bloqueo indica a quién pertenece el activo, y desaparece al quitar el
        propietario
        """
        employee = self.env["hr.employee"].create({"name": "Ana"})
        department = self.env["hr.department"].create({"name": "Sistemas"})
        by_department = {
            "tipo_propietario": "departamento",
            "propietario_departamento_id": department.id,
        }
        for values, owner in (
            ({"propietario_empleado_id": employee.id}, "todavía pertenece a Ana"),
            (by_department, "pertenece al departamento de Sistemas"),
        ):
            asset = self._create_asset(**values)
            with self.subTest(owner=owner):
                with self.assertRaisesRegex(
                    UserError, f"No puedes dar de baja 'Portátil' porque {owner}"
                ):
                    asset.action_archive()
                with self.assertRaisesRegex(
                    UserError, f"No puedes eliminar 'Portátil' porque {owner}"
                ):
                    asset.unlink()
                self.assertTrue(asset.active)

                asset.write(
                    {
                        "propietario_empleado_id": False,
                        "propietario_departamento_id": False,
                    }
                )
                asset.action_archive()
                self.assertFalse(asset.active)
