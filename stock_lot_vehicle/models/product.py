from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ProductTemplate(models.Model):
    _inherit = "product.template"

    is_vehicle = fields.Boolean(string="Producto de vehículo")
    is_plate = fields.Boolean(string="Matrícula")
    plate_product_id = fields.Many2one(
        "product.product",
        string="Producto de matrícula",
        domain="[('is_plate', '=', True)]",
        help="Producto que se agrega automáticamente al pedido de venta "
        "cuando se vende este vehículo.",
    )

    @api.constrains("plate_product_id")
    def _check_plate_product_id(self):
        for template in self:
            if template.plate_product_id and not template.plate_product_id.is_plate:
                raise ValidationError(
                    _(
                        "El producto de matrícula configurado debe estar marcado "
                        "como Matrícula."
                    )
                )


class ProductProduct(models.Model):
    _inherit = "product.product"

    is_vehicle = fields.Boolean(
        related="product_tmpl_id.is_vehicle",
        store=True,
        readonly=False,
    )
    is_plate = fields.Boolean(
        related="product_tmpl_id.is_plate",
        store=True,
        readonly=False,
    )
    plate_product_id = fields.Many2one(
        related="product_tmpl_id.plate_product_id",
        store=True,
        readonly=False,
        domain="[('is_plate', '=', True)]",
    )
