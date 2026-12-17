from odoo import api, fields, models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    vehicle_line_id = fields.Many2one(
        "sale.order.line",
        string="Línea de vehículo",
        index=True,
        ondelete="cascade",
        copy=False,
    )
    plate_line_ids = fields.One2many(
        "sale.order.line",
        "vehicle_line_id",
        string="Líneas de matrícula",
    )

    def _sync_vehicle_plate_lines(self):
        SaleLine = self.env["sale.order.line"]
        for line in self:
            if line.display_type or not line.product_id.is_vehicle:
                line.plate_line_ids.unlink()
                continue
            plate_product = line.product_id.plate_product_id
            if not plate_product:
                line.plate_line_ids.unlink()
                continue
            plate_lines = line.plate_line_ids
            plate_line = plate_lines[:1]
            if plate_lines[1:]:
                plate_lines[1:].unlink()
            if not plate_line:
                plate_line = line.order_id.order_line.filtered(
                    lambda other: other != line
                    and not other.display_type
                    and not other.vehicle_line_id
                    and other.product_id == plate_product
                )[:1]
                if plate_line:
                    plate_line.vehicle_line_id = line
            if not plate_line:
                plate_line = SaleLine.create(
                    {
                        "order_id": line.order_id.id,
                        "product_id": plate_product.id,
                        "product_uom_qty": line.product_uom_qty,
                        "vehicle_line_id": line.id,
                    }
                )
            vals = {}
            if plate_line.product_id != plate_product:
                vals["product_id"] = plate_product.id
            if plate_line.product_uom_qty != line.product_uom_qty:
                vals["product_uom_qty"] = line.product_uom_qty
            if vals:
                plate_line.write(vals)

    @api.onchange("product_id")
    def _onchange_vehicle_plate_product(self):
        if (
            not self.product_id.is_vehicle
            or not self.product_id.plate_product_id
            or self.plate_line_ids
            or not self.order_id
        ):
            return
        self.order_id.order_line = [
            (
                0,
                0,
                {
                    "product_id": self.product_id.plate_product_id.id,
                    "product_uom_qty": self.product_uom_qty,
                },
            )
        ]

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines._sync_vehicle_plate_lines()
        return lines

    def write(self, vals):
        result = super().write(vals)
        if {"product_id", "product_uom_qty"} & set(vals):
            self._sync_vehicle_plate_lines()
        return result

    def _prepare_invoice_line(self, **optional_values):
        vals = super()._prepare_invoice_line(**optional_values)
        if not self.product_id.is_vehicle:
            return vals
        lots = self.move_ids.move_line_ids.filtered(
            lambda line: line.state == "done" and line.lot_id
        ).lot_id
        if len(lots) == 1:
            vals["vehicle_lot_id"] = lots.id
            if lots.plate_lot_id:
                vals["plate_lot_id"] = lots.plate_lot_id.id
        return vals
