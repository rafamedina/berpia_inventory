{
    "name": "Modulo de inventario de Wavext",
    "summary": "Administra el inventario de activos de la compañia Wavext",
    "description": """
Long description of module's purpose
    """,
    "author": "My Company",
    "website": "https://www.yourcompany.com",
    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    "category": "Uncategorized",
    "version": "0.1",
    "license": "LGPL-3",
    # any module necessary for this one to work correctly
    # hr_skills: no se usa directamente, pero sin ella Odoo registra errores al actualizar
    # ("Missing model hr.employee.skill.report"), porque se instala sola junto con hr
    "depends": ["base", "mail", "hr", "hr_skills"],
    # always loaded
    "data": [
        "security/security_groups.xml",
        "security/ir.model.access.csv",
        "data/ir_sequence_data.xml",
        "report/asset_label_report.xml",
        "views/asset_label_preview.xml",
        "views/inventory_category_views.xml",
        "views/inventory_subcategory_views.xml",
        "views/inventory_location_views.xml",
        "views/plans_asset_views.xml",
        "views/inventory_asset_maintenance_views.xml",
        "views/inventory_asset_views.xml",
        "views/hr_employee_views.xml",
        "views/menus.xml",
        "views/cron.xml",
    ],
}
