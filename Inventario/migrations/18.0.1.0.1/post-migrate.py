"""Avisa en el log de los activos con el ID estandarizado repetido.

La versión actual ya no lo admite: hay que corregirlos a mano.
"""

import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return

    # El ID estandarizado debe ser único, también entre activos archivados
    cr.execute(
        "SELECT identificador_final, array_agg(id ORDER BY id) FROM inventory_asset "
        "WHERE identificador_final IS NOT NULL "
        "GROUP BY identificador_final HAVING count(*) > 1"
    )
    for identificador, ids in cr.fetchall():
        _logger.warning(
            "ID estandarizado '%s' repetido en los activos %s", identificador, ids
        )
