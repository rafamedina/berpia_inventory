# El modelo se reparte a propósito en varios archivos inventory_asset_*.py, por temas
# pylint: disable=consider-merging-classes-inherited
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class InventoryAsset(models.Model):
    """Planificación y ciclo de mantenimiento del activo."""

    _inherit = "inventory.asset"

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

    mantenimiento_activo_id = fields.Many2one(
        "inventory.asset.maintenance",
        string="Mantenimiento Actual",
        readonly=True,
        copy=False,
    )

    # Campo relacionado para mostrar y editar las líneas del mantenimiento activo desde
    # el activo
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
            dias = (
                int(asset.plan_id.periodicidad)
                if asset.plan_id and asset.plan_id.periodicidad
                else 30
            )
            hoy = fields.Date.today()
            asset.ultimomantenimiento = hoy
            asset.proximo_mantenimiento = hoy + timedelta(days=dias)
            asset._message_log(
                body=(
                    "✅ Tarea completada. Próxima fecha: "
                    f"{asset.proximo_mantenimiento}"
                )
            )
            # Comparamos por registro y no por nombre, que cambia según versión e idioma
            activity_ids = asset.activity_ids.filtered(
                lambda a: a.activity_type_id == todo_type
            )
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
                raise UserError(
                    _("Selecciona primero un plan de mantenimiento para este activo.")
                )

            if asset.mantenimiento_activo_id:
                raise UserError(
                    _("⚠️ Ya hay un mantenimiento en proceso para este activo.")
                )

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

            asset._message_log(
                body=f"🛠️ Mantenimiento iniciado usando el plan: {asset.plan_id.nombre}"
            )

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
                raise UserError(
                    _("⚠️ No hay ningún mantenimiento en proceso para finalizar.")
                )

            # Validar que todo el checklist esté hecho (opcional, pero recomendado)
            if not all(
                asset.mantenimiento_activo_id.checklist_line_ids.mapped("is_done")
            ):
                asset._message_log(
                    body="ℹ️ Finalizando mantenimiento con tareas pendientes."
                )

            # Cerrar la instancia
            instance = asset.mantenimiento_activo_id
            if instance.state != "done":
                instance.write({"state": "done", "fecha_fin": fields.Date.today()})

            # Actualizar fechas del activo (reutilizando lógica de
            # action_maintenance_done)
            asset.action_maintenance_done()

            # Limpiar activo y marcar como realizado
            asset.write(
                {
                    "estado_mantenimiento_proceso": "realizado",
                    "mantenimiento_activo_id": False,
                }
            )

            asset._message_log(
                body=(
                    "✅ Proceso de mantenimiento finalizado y registrado en el "
                    "historial."
                )
            )
