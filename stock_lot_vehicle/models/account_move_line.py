from odoo import _, api, fields, models
from odoo.exceptions import UserError


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    product_is_vehicle = fields.Boolean(related="product_id.is_vehicle")
    vehicle_lot_id = fields.Many2one(
        "stock.lot",
        string="Serial chasis",
        check_company=True,
        domain="[('product_id', '=', product_id)]",
    )
    plate_lot_id = fields.Many2one(
        "stock.lot",
        string="Matrícula",
        check_company=True,
        domain="[('product_id.is_plate', '=', True), ('id', '!=', vehicle_lot_id)]",
    )
    vehicle_line_id = fields.Many2one(
        "account.move.line",
        string="Línea de vehículo",
        index=True,
        ondelete="cascade",
        copy=False,
        check_company=True,
    )
    plate_line_ids = fields.One2many(
        "account.move.line",
        "vehicle_line_id",
        string="Líneas de matrícula",
    )
    selectable_vehicle_lot_ids = fields.Many2many(
        "stock.lot",
        compute="_compute_selectable_lot_ids",
    )
    selectable_plate_lot_ids = fields.Many2many(
        "stock.lot",
        compute="_compute_selectable_lot_ids",
    )

    @api.depends(
        "product_id",
        "sale_line_ids",
        "vehicle_line_id",
        "plate_line_ids",
    )
    def _compute_selectable_lot_ids(self):
        empty = self.env["stock.lot"]
        for line in self:
            line.selectable_vehicle_lot_ids = (
                line._get_selectable_vehicle_lots()
                if line.product_id.is_vehicle
                else empty
            )
            line.selectable_plate_lot_ids = line._get_selectable_plate_lots()

    def _get_dispatched_vehicle_lots(self):
        self.ensure_one()
        return self.sale_line_ids.move_ids.move_line_ids.filtered(
            lambda move_line: move_line.state not in ("draft", "cancel")
            and move_line.lot_id
            and move_line.product_id.is_vehicle
            and move_line.product_id == self.product_id
        ).lot_id

    def _get_selectable_vehicle_lots(self):
        self.ensure_one()
        if self.sale_line_ids:
            return self._get_dispatched_vehicle_lots()
        if not self.product_id:
            return self.env["stock.lot"]
        return self.env["stock.lot"].search(
            [("product_id", "=", self.product_id.id)]
        )

    def _get_dispatched_plate_lots(self):
        self.ensure_one()
        sale_lines = (
            self.sale_line_ids.plate_line_ids
            | self.plate_line_ids.sale_line_ids
        )
        lots = sale_lines.move_ids.move_line_ids.filtered(
            lambda move_line: move_line.state not in ("draft", "cancel")
            and move_line.lot_id
            and move_line.product_id.is_plate
        ).lot_id
        plate_product = self.product_id.plate_product_id
        if plate_product:
            lots = lots.filtered(lambda lot: lot.product_id == plate_product)
        return lots

    def _get_selectable_plate_lots(self):
        self.ensure_one()
        if self.sale_line_ids or self.plate_line_ids:
            return self._get_dispatched_plate_lots()
        domain = [("product_id.is_plate", "=", True)]
        plate_product = self.product_id.plate_product_id
        if plate_product:
            domain.append(("product_id", "=", plate_product.id))
        return self.env["stock.lot"].search(domain)

    def _get_vehicle_lots(self):
        self.ensure_one()
        lots = self.vehicle_lot_id
        lots |= self.sale_line_ids.move_ids.move_line_ids.filtered(
            lambda move_line: move_line.lot_id
            and move_line.product_id == self.product_id
        ).lot_id
        return lots

    def _prepare_plate_wizard_lines(self):
        self.ensure_one()
        lots = self._get_vehicle_lots()
        selectable_plates = self._get_selectable_plate_lots()
        selectable_vehicle_lots = self._get_selectable_vehicle_lots()
        commands = []
        for lot in lots:
            taken = (lots - lot).plate_lot_id
            available = (lot._available_plate_lots() & selectable_plates) - taken
            commands.append(
                (
                    0,
                    0,
                    {
                        "lot_id": lot.id,
                        "plate_lot_id": lot.plate_lot_id.id,
                        "available_vehicle_lot_ids": [
                            (6, 0, selectable_vehicle_lots.ids)
                        ],
                        "available_plate_ids": [(6, 0, available.ids)],
                    },
                )
            )
        return commands

    def _link_invoice_plate_lines(self):
        for line in self.filtered(
            lambda item: item.display_type == "product"
            and item.product_id.is_vehicle
        ):
            plate_lines = line.move_id.invoice_line_ids.filtered(
                lambda other: other.display_type == "product"
                and other.product_id.is_plate
                and not other.vehicle_line_id
            )
            plate_product = line.product_id.plate_product_id
            if plate_product:
                plate_lines = plate_lines.filtered(
                    lambda other: other.product_id == plate_product
                )
            if len(plate_lines) == 1:
                plate_lines.vehicle_line_id = line

    def action_assign_vehicle_plates(self):
        self.ensure_one()
        if not self.product_id.is_vehicle:
            return False
        if not self._get_vehicle_lots():
            raise UserError(
                _(
                    "Esta línea no tiene seriales de vehículo. "
                    "Asigna el lote en la entrega antes de elegir la matrícula."
                )
            )
        return {
            "type": "ir.actions.act_window",
            "name": _("Asignar vehículo"),
            "res_model": "account.move.assign.plate",
            "view_mode": "form",
            "target": "new",
            "context": {"default_move_line_id": self.id},
        }

    @api.onchange("vehicle_lot_id")
    def _onchange_vehicle_lot_id(self):
        if self.vehicle_lot_id:
            self.plate_lot_id = self.vehicle_lot_id.plate_lot_id
