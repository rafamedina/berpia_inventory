# El modelo se reparte a propósito en varios archivos inventory_asset_*.py, por temas
# pylint: disable=consider-merging-classes-inherited
"""Avisos por correo de los mantenimientos.

Asunto, textos, remitente y destinatario se definen en plantillas que el cliente puede
editar. Si una edición rompe la plantilla, se restaura la original para que el aviso
salga igualmente.
"""

import logging

from markupsafe import Markup

from odoo import _, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

TEMPLATE_FIELDS = ("subject", "body_html", "email_from", "email_to")


class InventoryAsset(models.Model):
    _inherit = "inventory.asset"

    def _send_maintenance_email(self, template_xmlid, linked=True):
        """Envía el aviso con la plantilla; si no es posible, lo anota sin bloquear.

        Con linked, el aviso queda en el historial del activo. Sin él, el correo no se
        vincula al activo: Odoo mostraría su nombre a quien no puede verlo.
        """
        self.ensure_one()
        template = self.env.ref(template_xmlid, raise_if_not_found=False)
        if not template:
            self._message_log(
                body=_(
                    "The maintenance email was not sent: the template no longer exists."
                )
            )
            return
        values = self._render_notification(template, compute_lang=not linked)
        if not (values["email_from"] and values["email_to"]):
            self._message_log(
                body=_(
                    "The maintenance email was not sent: the sender or recipient "
                    "email is missing."
                )
            )
            return
        if linked:
            self.message_post_with_source(template, subtype_xmlid="mail.mt_note")
            return
        recipient = self.responsable_aviso_id.user_id.partner_id
        self.env["mail.thread"].sudo().message_notify(
            partner_ids=recipient.ids,
            subject=values["subject"],
            body=values["body_html"],
            email_from=values["email_from"],
            email_layout_xmlid=template.email_layout_xmlid,
        )
        self._message_log(
            body=_(
                "Maintenance email sent to %(name)s, without the asset details.",
                name=recipient.name,
            )
        )

    def _render_notification(self, template, compute_lang=False):
        """Genera el aviso para comprobar la plantilla antes de enviarla; si está rota,
        la restaura.
        """
        try:
            return self._render_template_fields(template, compute_lang)
        except UserError as error:
            _logger.warning(
                "Plantilla de correo rota, se restaura la original: %s", template.name
            )
            editor = template.write_uid
            template.sudo().reset_template()
            self._notify_template_restored(template, editor, error)
            return self._render_template_fields(template, compute_lang)

    def _render_template_fields(self, template, compute_lang=False):
        """compute_lang: en el idioma del destinatario (campo lang de la plantilla)"""
        return {
            name: template._render_field(name, self.ids, compute_lang=compute_lang)[
                self.id
            ]
            for name in TEMPLATE_FIELDS
        }

    def _notify_template_restored(self, template, editor, error):
        """Avisa a los administradores de inventario y a quien editó la plantilla."""
        users = self.env.ref("Inventario.group_inventory_admin").sudo().users | editor
        body = Markup("<p>%s</p><p><code>%s</code></p>") % (
            _(
                'The template "%s" had an error and the original was restored so the '
                "notification could be sent. "
                "Fix the error before editing it again.",
                template.name,
            ),
            error,
        )
        self.env["mail.thread"].sudo().with_context(
            mail_notify_author=True
        ).message_notify(
            partner_ids=users.partner_id.ids,
            subject=_("Email template restored: %s", template.name),
            body=body,
        )
