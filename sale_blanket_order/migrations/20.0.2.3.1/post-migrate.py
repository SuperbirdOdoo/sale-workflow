import logging

from odoo import SUPERUSER_ID, api
from odoo.tools.sql import table_exists

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    """Recompute stored blanket quantities from sale line units.

    :param cr: database cursor
    :param version: installed module version, or None on a fresh install
    """
    if not version or not table_exists(cr, "sale_blanket_order_line"):
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    lines = env["sale.blanket.order.line"].search([])
    if not lines:
        return
    lines._compute_quantities()
    _logger.info("Recomputed quantities on %s blanket order line(s)", len(lines))
