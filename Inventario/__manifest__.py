{
    "name": "berpia-inventario",
    "version": "18.0.1.1.0",
    "category": "Berpia",
    "summary": "Berpia Inventory Module",
    "author": "Wavext",
    "website": "https://www.wavext.io",
    "license": "OPL-1",
    # hr_skills: no se usa directamente, pero sin ella Odoo registra errores al
    # actualizar ("Missing model hr.employee.skill.report"), porque se instala sola
    # junto con hr
    "depends": ["base", "mail", "hr", "hr_skills"],
    "external_dependencies": {"python": ["qrcode"]},
    "data": [
        "security/security_groups.xml",
        "security/ir.model.access.csv",
        "data/ir_sequence_data.xml",
        "data/mail_layout_data.xml",
        "data/mail_template_data.xml",
        "report/asset_label_report.xml",
        "views/asset_label_preview.xml",
        "views/inventory_category_views.xml",
        "views/inventory_subcategory_views.xml",
        "views/inventory_location_views.xml",
        "views/plans_asset_views.xml",
        "views/inventory_asset_maintenance_views.xml",
        "views/inventory_asset_views.xml",
        "views/hr_employee_views.xml",
        "views/mail_template_views.xml",
        "views/menus.xml",
        "views/cron.xml",
    ],
    "application": True,
}
