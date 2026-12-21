"""Carga los modelos. inventory_asset va antes que los archivos que lo amplían."""

from . import (
    hr_employee,
    inventory_asset,
    inventory_asset_alerts,
    inventory_asset_assignment,
    inventory_asset_history,
    inventory_asset_identifier,
    inventory_asset_maintenance,
    inventory_asset_maintenance_flow,
    inventory_asset_maintenance_line,
    inventory_asset_mail,
    inventory_category,
    inventory_location,
    inventory_subcategory,
    plans_alert,
    plans_asset,
    plans_task,
)
