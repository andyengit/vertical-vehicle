from odoo import _, api, fields, models
from odoo.exceptions import UserError


class AccountMoveAssignPlate(models.TransientModel):
    _name = "account.move.assign.plate"
    _description = "Asignar vehículo"

    move_line_id = fields.Many2one("account.move.line", required=True)
    line_ids = fields.One2many(
        "account.move.assign.plate.line",
        "wizard_id",
        string="Lotes",
    )
    taken_plate_ids = fields.Char(compute="_compute_taken_plate_ids")
    taken_vehicle_lot_ids = fields.Char(compute="_compute_taken_vehicle_lot_ids")

    @api.depends("line_ids.plate_lot_id")
    def _compute_taken_plate_ids(self):
        for wizard in self:
            wizard.taken_plate_ids = ",".join(
                str(plate_id) for plate_id in wizard.line_ids.plate_lot_id.ids if plate_id
            )

    @api.depends("line_ids.lot_id")
    def _compute_taken_vehicle_lot_ids(self):
        for wizard in self:
            wizard.taken_vehicle_lot_ids = ",".join(
                str(lot_id) for lot_id in wizard.line_ids.lot_id.ids if lot_id
            )

    @api.model
    def default_get(self, fields_list):
        values = super().default_get(fields_list)
        move_line = self.env["account.move.line"].browse(
            values.get("move_line_id") or self.env.context.get("default_move_line_id")
        )
        if move_line:
            values["move_line_id"] = move_line.id
            values["line_ids"] = move_line._prepare_plate_wizard_lines()
        return values

    def action_assign(self):
        self.ensure_one()
        move_line = self.move_line_id
        selectable_lots = move_line._get_selectable_vehicle_lots()
        if len(self.line_ids.lot_id) != len(self.line_ids):
            raise UserError(_("Debe indicar el lote de cada vehículo."))
        if len(set(self.line_ids.lot_id.ids)) != len(self.line_ids):
            raise UserError(_("Un lote de vehículo solo puede asignarse una vez."))
        if selectable_lots and not (self.line_ids.lot_id <= selectable_lots):
            raise UserError(
                _("Hay lotes seleccionados que no están disponibles para esta línea.")
            )
        chosen = self.line_ids.filtered("plate_lot_id")
        if len(chosen.plate_lot_id) != len(chosen):
            raise UserError(_("Una matrícula solo puede asignarse a un lote."))
        for line in self.line_ids:
            if line.plate_lot_id and (
                line.plate_lot_id.vehicle_lot_ids - line.lot_id
            ):
                raise UserError(
                    _(
                        "La matrícula %s ya está asignada a otro lote.",
                        line.plate_lot_id.display_name,
                    )
                )
            line.lot_id.plate_lot_id = line.plate_lot_id
        if len(self.line_ids) == 1:
            move_line.vehicle_lot_id = self.line_ids.lot_id
            move_line.plate_lot_id = self.line_ids.plate_lot_id
        elif move_line.vehicle_lot_id:
            move_line.plate_lot_id = move_line.vehicle_lot_id.plate_lot_id
        move_line._link_invoice_plate_lines()
        return {"type": "ir.actions.act_window_close"}


class AccountMoveAssignPlateLine(models.TransientModel):
    _name = "account.move.assign.plate.line"
    _description = "Lote a matricular"

    wizard_id = fields.Many2one(
        "account.move.assign.plate",
        required=True,
        ondelete="cascade",
    )
    lot_id = fields.Many2one("stock.lot", string="Serial chasis", required=True)
    motor_serial = fields.Char(related="lot_id.motor_serial")
    product_id = fields.Many2one(related="lot_id.product_id")
    plate_lot_id = fields.Many2one(
        "stock.lot",
        string="Matrícula",
        domain="[('product_id.is_plate', '=', True)]",
    )
    available_vehicle_lot_ids = fields.Many2many(
        "stock.lot",
        "account_move_assign_plate_line_available_vehicle_rel",
        "wizard_line_id",
        "available_vehicle_lot_id",
        string="Lotes de vehículo disponibles",
    )
    available_plate_ids = fields.Many2many(
        "stock.lot",
        "account_move_assign_plate_line_available_rel",
        "wizard_line_id",
        "available_lot_id",
        string="Matrículas disponibles",
    )
