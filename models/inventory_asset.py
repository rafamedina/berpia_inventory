from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class InventoryAsset(models.Model):
    _name = "inventory.asset"
    _description = "Inventario de Activos"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "nombre"

    active = fields.Boolean(string="Activo", default=True, tracking=True)
    nombre = fields.Char(string="Nombre", required=True, tracking=True)
    descripcion = fields.Text(string="Descripción")
    detalles_adicionales = fields.Text(string="Detalles adicionales")

    tipo = fields.Char(string="Tipo")
    localizacion = fields.Char(string="Localización (Texto libre)")

    hardware = fields.Char(string="Hardware")
    os = fields.Char(string="Sistema Operativo")
    version = fields.Char(string="Versión S.O. / App")
    notas = fields.Text(string="Observaciones")

    ultimomantenimiento = fields.Date(string="Ultimo Mantenimiento", readonly=True)
    proximo_mantenimiento = fields.Date(string="Próximo Mantenimiento", tracking=True)

    # Filtro automático
    plan_id = fields.Many2one(
        "plans.asset",
        string="Plan de Mantenimiento",
        tracking=True,
        domain="[('subcategoria_id', '=', subcategoria_id)]",
    )

    # --- Seguimiento de Mantenimiento ---
    estado_mantenimiento_proceso = fields.Selection(
        [
            ("no_iniciado", "No Iniciado"),
            ("en_proceso", "En Proceso"),
            ("realizado", "Realizado"),
        ],
        string="Estado Proceso Mant.",
        default="no_iniciado",
        tracking=True,
        copy=False,
    )

    mantenimiento_activo_id = fields.Many2one("inventory.asset.maintenance", string="Mantenimiento Actual", readonly=True, copy=False)

    # Campo relacionado para mostrar y editar las líneas del mantenimiento activo desde el activo
    checklist_activo_ids = fields.One2many(
        "inventory.asset.maintenance.line",
        related="mantenimiento_activo_id.checklist_line_ids",
        readonly=False,
        string="Tareas del Mantenimiento en Proceso",
    )

    mantenimiento_history_ids = fields.One2many(
        "inventory.asset.maintenance",
        "asset_id",
        string="Historial de Mantenimientos",
        domain=[("state", "=", "done")],
    )

    # ==========================================
    # CAMPOS RELACIONALES (Sustituyen a las listas fijas)
    # ==========================================
    categoria_id = fields.Many2one("inventory.category", string="Categoría", tracking=True)
    subcategoria_id = fields.Many2one(
        "inventory.subcategory",
        string="Subcategoría",
        tracking=True,
        domain="[('categoria_id', '=', categoria_id)]",
    )
    ubicacion_id = fields.Many2one("inventory.location", string="Localización", tracking=True)

    @api.onchange("categoria_id")
    def _onchange_categoria_id(self):
        """Clear subcategory when category changes"""
        if self.categoria_id:
            self.subcategoria_id = False

    estado_mantenimiento = fields.Selection(
        [("normal", "Normal"), ("proximo", "Próximo"), ("vencido", "Vencido")],
        compute="_compute_estado_mantenimiento",
        string="Estado",
    )

    @api.depends("proximo_mantenimiento")
    def _compute_estado_mantenimiento(self):
        hoy = fields.Date.today()
        for activo in self:
            if not activo.proximo_mantenimiento:
                activo.estado_mantenimiento = "normal"
            elif activo.proximo_mantenimiento < hoy:
                activo.estado_mantenimiento = "vencido"
            elif activo.proximo_mantenimiento <= (hoy + timedelta(days=7)):
                activo.estado_mantenimiento = "proximo"
            else:
                activo.estado_mantenimiento = "normal"

    def action_maintenance_done(self):
        todo_type = self.env.ref("mail.mail_activity_data_todo")
        for asset in self:
            dias = int(asset.plan_id.periodicidad) if asset.plan_id and asset.plan_id.periodicidad else 30
            hoy = fields.Date.today()
            asset.ultimomantenimiento = hoy
            asset.proximo_mantenimiento = hoy + timedelta(days=dias)
            asset._message_log(body=f"✅ Tarea completada. Próxima fecha: {asset.proximo_mantenimiento}")
            # Comparamos por registro y no por nombre, que cambia según versión e idioma
            activity_ids = asset.activity_ids.filtered(lambda a: a.activity_type_id == todo_type)
            if activity_ids:
                activity_ids.action_done()

    # --- Nuevas Acciones de Mantenimiento Integrado ---
    def action_start_maintenance(self):
        """
        Inicia un proceso de mantenimiento:
        1. Cambia estado a 'en_proceso'
        2. Crea una instancia de mantenimiento con checklist basado en el plan
        """
        for asset in self:
            if not asset.plan_id:
                raise UserError("Selecciona primero un plan de mantenimiento para este activo.")

            if asset.mantenimiento_activo_id:
                raise UserError("⚠️ Ya hay un mantenimiento en proceso para este activo.")

            # Crear la instancia
            maintenance = self.env["inventory.asset.maintenance"].create(
                {
                    "asset_id": asset.id,
                    "plan_id": asset.plan_id.id,
                    "fecha_inicio": fields.Date.today(),
                    "state": "in_progress",
                }
            )

            # Copiar tareas del plan al checklist de la instancia
            lines = []
            for task in asset.plan_id.tarea_ids:
                lines.append((0, 0, {"name": task.name, "is_done": False}))

            maintenance.write({"checklist_line_ids": lines})

            # Actualizar el activo
            asset.write(
                {
                    "estado_mantenimiento_proceso": "en_proceso",
                    "mantenimiento_activo_id": maintenance.id,
                }
            )

            asset._message_log(body=f"🛠️ Mantenimiento iniciado usando el plan: {asset.plan_id.nombre}")

    def action_finish_maintenance(self):
        """
        Finaliza el proceso de mantenimiento:
        1. Verifica que haya un mantenimiento activo
        2. Cambia estado a 'realizado'
        3. Actualiza fechas de mantenimiento del activo
        4. Cierra la instancia de mantenimiento
        """
        for asset in self:
            if not asset.mantenimiento_activo_id:
                raise UserError("⚠️ No hay ningún mantenimiento en proceso para finalizar.")

            # Validar que todo el checklist esté hecho (opcional, pero recomendado)
            if not all(asset.mantenimiento_activo_id.checklist_line_ids.mapped("is_done")):
                asset._message_log(body="ℹ️ Finalizando mantenimiento con tareas pendientes.")

            # Cerrar la instancia
            instance = asset.mantenimiento_activo_id
            if instance.state != "done":
                instance.write({"state": "done", "fecha_fin": fields.Date.today()})

            # Actualizar fechas del activo (reutilizando lógica de action_maintenance_done)
            asset.action_maintenance_done()

            # Limpiar activo y marcar como realizado
            asset.write(
                {
                    "estado_mantenimiento_proceso": "realizado",
                    "mantenimiento_activo_id": False,
                }
            )

            asset._message_log(body="✅ Proceso de mantenimiento finalizado y registrado en el historial.")

    def action_archive(self):
        for record in self:
            if record.tipo_propietario == "empleado" and record.propietario_empleado_id:
                raise UserError(f"⛔ No puedes dar de baja '{record.nombre}' porque todavía pertenece a {record.propietario_empleado_id.name}.")
            elif record.tipo_propietario == "departamento" and record.propietario_departamento_id:
                raise UserError(
                    f"⛔ No puedes dar de baja '{record.nombre}' porque pertenece al departamento de {record.propietario_departamento_id.name}."
                )
        return super(InventoryAsset, self).action_archive()

    def unlink(self):
        for record in self:
            if record.tipo_propietario == "empleado" and record.propietario_empleado_id:
                raise UserError(f"⛔ No puedes eliminar '{record.nombre}' porque tiene un propietario asignado.")
            elif record.tipo_propietario == "departamento" and record.propietario_departamento_id:
                raise UserError(f"⛔ No puedes eliminar '{record.nombre}' porque tiene un departamento asignado.")
            if (record.history_ids or record.mantenimiento_history_ids) and not self.env.user.has_group("base.group_erp_manager"):
                raise UserError(f"⛔ No puedes eliminar '{record.nombre}' porque se perdería su historial. Archívalo en su lugar.")
        return super(InventoryAsset, self).unlink()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("uuid_activo", "Nuevo") == "Nuevo":
                vals["uuid_activo"] = self.env["ir.sequence"].next_by_code("inventory.asset.sequence") or "Nuevo"

            # Manual unique check before hitting the database
            # We must compute the identifier first if it's based on values in vals
            # For simplicity, we can just rely on the fact that if we are providing
            # a uuid_activo and anio_inclusion that already exists, it will fail.
            if "identificador_final" in vals:
                duplicate = self.search([("identificador_final", "=", vals["identificador_final"])], limit=1)
                if duplicate:
                    raise ValidationError(f"El Identificador Estandarizado '{vals['identificador_final']}' ya está en uso.")

        records = super(InventoryAsset, self).create(vals_list)
        for record in records:
            record._compute_identificador_final()

            # Registro inicial en el historial si hay empleados asignados al crear
            if record.responsable_empleado_id:
                self.env["inventory.asset.history"].sudo().create(
                    {
                        "asset_id": record.id,
                        "new_employee_id": record.responsable_empleado_id.id,
                        "role": "responsible",
                        "date": fields.Date.today(),
                    }
                )
            if record.propietario_empleado_id:
                self.env["inventory.asset.history"].sudo().create(
                    {
                        "asset_id": record.id,
                        "new_employee_id": record.propietario_empleado_id.id,
                        "role": "owner",
                        "date": fields.Date.today(),
                    }
                )

        return records

    def write(self, vals):
        """
        Sobrescribimos write para capturar cambios en el responsable y propietario
        y registrarlos en el historial de trazabilidad.
        """
        for record in self:
            # Detectar cambio de responsable
            if "responsable_empleado_id" in vals:
                old_id = record.responsable_empleado_id.id
                new_id = vals.get("responsable_empleado_id")
                if old_id != new_id:
                    self.env["inventory.asset.history"].sudo().create(
                        {
                            "asset_id": record.id,
                            "old_employee_id": old_id,
                            "new_employee_id": new_id,
                            "role": "responsible",
                            "date": fields.Date.today(),
                        }
                    )

            # Detectar cambio de propietario
            if "propietario_empleado_id" in vals:
                old_id = record.propietario_empleado_id.id
                new_id = vals.get("propietario_empleado_id")
                if old_id != new_id:
                    self.env["inventory.asset.history"].sudo().create(
                        {
                            "asset_id": record.id,
                            "old_employee_id": old_id,
                            "new_employee_id": new_id,
                            "role": "owner",
                            "date": fields.Date.today(),
                        }
                    )

        return super(InventoryAsset, self).write(vals)
