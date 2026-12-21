# El modelo se reparte a propósito en varios archivos inventory_asset_*.py, por temas
# pylint: disable=consider-merging-classes-inherited
import base64
from io import BytesIO

import qrcode

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class InventoryAsset(models.Model):
    """Identificador estandarizado y código QR del activo."""

    _inherit = "inventory.asset"

    @api.constrains("identificador_final")
    def _check_identificador_final_unique(self):
        for record in self:
            if record.identificador_final:
                # Incluye los archivados: un activo dado de baja conserva su ID
                duplicate = self.with_context(active_test=False).search(
                    [
                        ("identificador_final", "=", record.identificador_final),
                        ("id", "!=", record.id),
                    ],
                    limit=1,
                )
                if duplicate:
                    raise ValidationError(
                        _(
                            "El Identificador Estandarizado '%(id)s' ya está en uso "
                            "por otro activo.",
                            id=record.identificador_final,
                        )
                    )

    @api.constrains("uuid_activo")
    def _check_uuid_activo_unique(self):
        """El número del activo no se puede repetir, aunque se importe o el otro activo
        esté archivado
        """
        for record in self:
            if record.uuid_activo and record.uuid_activo != "Nuevo":
                domain = [
                    ("uuid_activo", "=", record.uuid_activo),
                    ("id", "!=", record.id),
                ]
                if self.with_context(active_test=False).search_count(domain, limit=1):
                    raise ValidationError(
                        _(
                            "El Identificador Único '%(uuid)s' ya está en uso por otro "
                            "activo.",
                            uuid=record.uuid_activo,
                        )
                    )

    uuid_activo = fields.Char(
        string="Identificador Único (UUID)", default="Nuevo", readonly=True, copy=False
    )
    anio_inclusion = fields.Char(
        string="Año de inclusión", default=lambda self: str(fields.Date.today().year)
    )
    identificador_final = fields.Char(
        string="ID Estandarizado", compute="_compute_identificador_final", store=True
    )

    @api.depends(
        "categoria_id",
        "subcategoria_id",
        "ubicacion_id",
        "uuid_activo",
        "anio_inclusion",
    )
    def _compute_identificador_final(self):
        for record in self:
            # Ahora cogemos el .codigo del registro que se haya seleccionado en la tabla
            cat = record.categoria_id.codigo if record.categoria_id else "XXX"
            sub = record.subcategoria_id.codigo if record.subcategoria_id else "XXX"
            ubi = record.ubicacion_id.codigo if record.ubicacion_id else "XXX"
            uid = record.uuid_activo or "0000"
            anio = record.anio_inclusion or "XXXX"
            record.identificador_final = f"{cat}.{sub}.{ubi}.{uid}.{anio}"

    # Campo QR: ahora de tipo Binary para almacenar la imagen real
    qr_code = fields.Binary(string="Código QR", compute="_compute_qr_code")

    @api.depends("identificador_final")
    def _compute_qr_code(self):
        """
        Genera una imagen PNG del código QR que contiene la URL de la ficha del activo.
        """
        base_url = self.env["ir.config_parameter"].sudo().get_param("web.base.url")
        for record in self:
            if record.id:
                # URL de la ficha del producto en Odoo
                url = (
                    f"{base_url}/web#id={record.id}&model=inventory.asset"
                    "&view_type=form"
                )

                # Generación del código QR
                qr = qrcode.QRCode(
                    version=1,
                    error_correction=qrcode.constants.ERROR_CORRECT_L,
                    box_size=10,
                    border=4,
                )
                qr.add_data(url)
                qr.make(fit=True)

                img = qr.make_image(fill_color="black", back_color="white")

                # Guardar la imagen en un buffer para convertirla a base64
                stream = BytesIO()
                img.save(stream, format="PNG")
                record.qr_code = base64.b64encode(stream.getvalue())
            else:
                record.qr_code = False
