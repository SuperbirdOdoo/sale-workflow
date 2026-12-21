import logging

from odoo.tools.sql import column_exists, table_exists

_logger = logging.getLogger(__name__)

TAX_REL_TABLE = "account_tax_sale_order_line_rel"
OLD_TAX_REL_TABLES = (
    "account_tax_sale_order_line_rel",
    "sale_order_line_tax_rel",
    "account_tax_sale_order_line_rel_old",
)


def migrate(cr, version):
    """Preserve sale line units and taxes if the old columns are still present.

    :param cr: database cursor
    :param version: installed module version, or None on a fresh install
    """
    if not version:
        return
    _copy_product_uom(cr)
    _copy_taxes(cr)


def _copy_product_uom(cr):
    if not table_exists(cr, "sale_order_line"):
        return
    if not column_exists(cr, "sale_order_line", "product_uom"):
        return
    if not column_exists(cr, "sale_order_line", "product_uom_id"):
        cr.execute(
            "ALTER TABLE sale_order_line RENAME COLUMN product_uom TO product_uom_id"
        )
        _logger.info("Renamed sale_order_line.product_uom to product_uom_id")
        return
    cr.execute(
        """
        UPDATE sale_order_line
           SET product_uom_id = product_uom
         WHERE product_uom_id IS NULL
           AND product_uom IS NOT NULL
        """
    )
    _logger.info("Copied %s sale line unit(s) from product_uom", cr.rowcount)


def _copy_taxes(cr):
    if not table_exists(cr, TAX_REL_TABLE):
        return
    for old_table in OLD_TAX_REL_TABLES:
        if old_table == TAX_REL_TABLE or not table_exists(cr, old_table):
            continue
        if not column_exists(cr, old_table, "sale_order_line_id"):
            continue
        tax_column = (
            "account_tax_id"
            if column_exists(cr, old_table, "account_tax_id")
            else "tax_id"
            if column_exists(cr, old_table, "tax_id")
            else None
        )
        if not tax_column:
            continue
        cr.execute(
            f"""
            INSERT INTO {TAX_REL_TABLE} (sale_order_line_id, account_tax_id)
            SELECT old.sale_order_line_id, old.{tax_column}
              FROM {old_table} AS old
             WHERE NOT EXISTS (
                    SELECT 1
                      FROM {TAX_REL_TABLE} AS current
                     WHERE current.sale_order_line_id = old.sale_order_line_id
                       AND current.account_tax_id = old.{tax_column}
             )
            """
        )
        _logger.info(
            "Copied %s sale line tax relation(s) from %s", cr.rowcount, old_table
        )
