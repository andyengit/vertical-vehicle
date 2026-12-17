from odoo import _, api, models
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = "account.move"

    def _link_vehicle_plate_lines(self):
        for move in self:
            product_lines = move.invoice_line_ids.filtered(
                lambda line: line.display_type == "product"
            )
            plate_lines = product_lines.filtered(
                lambda line: line.product_id.is_plate and not line.vehicle_line_id
            )
            for plate_line in plate_lines:
                vehicle_sale_lines = plate_line.sale_line_ids.vehicle_line_id
                if not vehicle_sale_lines:
                    continue
                vehicle_lines = product_lines.filtered(
                    lambda line: line.product_id.is_vehicle
                    and line.sale_line_ids & vehicle_sale_lines
                )
                if len(vehicle_lines) == 1:
                    plate_line.vehicle_line_id = vehicle_lines

    @api.model_create_multi
    def create(self, vals_list):
        moves = super().create(vals_list)
        moves._link_vehicle_plate_lines()
        return moves

    def _check_vehicle_plates(self):
        errors = []
        for line in self.invoice_line_ids.filtered(
            lambda item: item.display_type == "product"
            and item.product_id.is_vehicle
            and item.quantity
        ):
            needed = int(abs(line.quantity))
            plated = line._get_vehicle_lots().filtered("plate_lot_id")
            missing = needed - len(plated)
            if missing > 0:
                errors.append(
                    _("%s: faltan %s matrícula(s).")
                    % (line.product_id.display_name, missing)
                )
        if errors:
            raise UserError(
                _(
                    "No se puede confirmar la factura. "
                    "Cada vehículo debe tener matrícula.\n%s"
                )
                % "\n".join(errors)
            )

    def action_post(self):
        self._check_vehicle_plates()
        return super().action_post()
