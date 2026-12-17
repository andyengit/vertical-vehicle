from odoo import models

SERIALS_CAMPO = "Seriales"
FIELD_MAX_LENGTH = 255


class AccountMove(models.Model):
    _inherit = "account.move"

    def _tfhka_get_vehicle_serial_value(self, line, lot):
        """Return ``plate|motor|chassis`` for one vehicle lot."""
        plate = lot.plate_lot_id
        if lot == line.vehicle_lot_id and line.plate_lot_id:
            plate = line.plate_lot_id
        return "|".join(
            [
                (plate.name or "").strip(),
                (lot.motor_serial or "").strip(),
                (lot.name or "").strip(),
            ]
        )

    def _tfhka_build_info_adicional_item(self, line):
        entries = list(super()._tfhka_build_info_adicional_item(line))
        if not line.product_id.is_vehicle:
            return entries
        for lot in line._get_vehicle_lots():
            value = self._tfhka_get_vehicle_serial_value(line, lot)
            if not value.strip("|"):
                continue
            entries.append(
                {
                    "campo": SERIALS_CAMPO,
                    "valor": value[:FIELD_MAX_LENGTH],
                }
            )
        return entries
