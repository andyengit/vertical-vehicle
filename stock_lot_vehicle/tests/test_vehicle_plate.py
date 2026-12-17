from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests import Form, TransactionCase, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestVehiclePlateSale(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.plate_product = cls.env["product.product"].create(
            {
                "name": "Plate",
                "is_storable": True,
                "tracking": "lot",
                "is_plate": True,
            }
        )
        cls.vehicle_product = cls.env["product.product"].create(
            {
                "name": "Vehicle with plate",
                "is_storable": True,
                "tracking": "serial",
                "is_vehicle": True,
                "plate_product_id": cls.plate_product.id,
            }
        )
        cls.vehicle_without_plate = cls.env["product.product"].create(
            {
                "name": "Vehicle without plate",
                "is_storable": True,
                "tracking": "serial",
                "is_vehicle": True,
            }
        )
        cls.partner = cls.env["res.partner"].create({"name": "Vehicle Customer"})

    def test_plate_product_must_be_plate(self):
        with self.assertRaises(ValidationError):
            self.env["product.product"].create(
                {
                    "name": "Invalid plate config",
                    "is_vehicle": True,
                    "plate_product_id": self.vehicle_without_plate.id,
                }
            )

    def test_vehicle_line_adds_plate_line_synced_with_quantity(self):
        order = self.env["sale.order"].create({"partner_id": self.partner.id})
        vehicle_line = self.env["sale.order.line"].create(
            {
                "order_id": order.id,
                "product_id": self.vehicle_product.id,
                "product_uom_qty": 2.0,
            }
        )
        plate_line = order.order_line - vehicle_line
        self.assertEqual(len(plate_line), 1)
        self.assertEqual(plate_line.product_id, self.plate_product)
        self.assertEqual(plate_line.product_uom_qty, 2.0)
        self.assertEqual(plate_line.vehicle_line_id, vehicle_line)
        self.assertEqual(vehicle_line.plate_line_ids, plate_line)

        vehicle_line.product_uom_qty = 5.0
        self.assertEqual(plate_line.product_uom_qty, 5.0)

        vehicle_line.unlink()
        self.assertFalse(plate_line.exists())

    def test_vehicle_line_without_plate_product_adds_nothing(self):
        order = self.env["sale.order"].create({"partner_id": self.partner.id})
        self.env["sale.order.line"].create(
            {
                "order_id": order.id,
                "product_id": self.vehicle_without_plate.id,
                "product_uom_qty": 2.0,
            }
        )
        self.assertEqual(len(order.order_line), 1)

    def test_plate_product_changed_on_vehicle_line(self):
        order = self.env["sale.order"].create({"partner_id": self.partner.id})
        vehicle_line = self.env["sale.order.line"].create(
            {
                "order_id": order.id,
                "product_id": self.vehicle_product.id,
                "product_uom_qty": 2.0,
            }
        )
        plate_line = vehicle_line.plate_line_ids
        vehicle_line.product_id = self.vehicle_without_plate
        self.assertFalse(plate_line.exists())


@tagged("post_install", "-at_install")
class TestVehiclePlateInvoice(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.plate_product = cls.env["product.product"].create(
            {
                "name": "Plate Invoice",
                "is_storable": True,
                "tracking": "lot",
                "is_plate": True,
                "invoice_policy": "order",
            }
        )
        cls.vehicle_product = cls.env["product.product"].create(
            {
                "name": "Vehicle Invoice",
                "is_storable": True,
                "tracking": "serial",
                "is_vehicle": True,
                "plate_product_id": cls.plate_product.id,
                "invoice_policy": "order",
            }
        )

    def test_invoice_links_plate_line_to_vehicle_line(self):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner_a.id,
                "order_line": [
                    Command.create(
                        {
                            "product_id": self.vehicle_product.id,
                            "product_uom_qty": 2.0,
                        }
                    )
                ],
            }
        )
        invoice_vals = order._prepare_invoice()
        invoice_vals["invoice_line_ids"] = [
            Command.create(line._prepare_invoice_line(sequence=index))
            for index, line in enumerate(order.order_line, start=0)
        ]
        invoice = self.env["account.move"].create(invoice_vals)
        vehicle_line = invoice.invoice_line_ids.filtered(
            lambda line: line.product_id == self.vehicle_product
        )
        plate_line = invoice.invoice_line_ids.filtered(
            lambda line: line.product_id == self.plate_product
        )
        self.assertEqual(len(vehicle_line), 1)
        self.assertEqual(len(plate_line), 1)
        self.assertEqual(plate_line.vehicle_line_id, vehicle_line)

    def test_onchange_vehicle_product_adds_plate_line(self):
        order_form = Form(self.env["sale.order"])
        order_form.partner_id = self.partner_a
        with order_form.order_line.new() as line:
            line.product_id = self.vehicle_product
            line.product_uom_qty = 2.0
        order = order_form.save()
        vehicle_line = order.order_line.filtered(
            lambda line: line.product_id == self.vehicle_product
        )
        plate_line = order.order_line.filtered(
            lambda line: line.product_id == self.plate_product
        )
        self.assertEqual(len(vehicle_line), 1)
        self.assertEqual(len(plate_line), 1)
        self.assertEqual(plate_line.product_uom_qty, 2.0)
        self.assertEqual(plate_line.vehicle_line_id, vehicle_line)

    def test_manual_invoice_offers_product_lots(self):
        invoice = self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": self.partner_a.id,
                "invoice_line_ids": [
                    Command.create(
                        {
                            "product_id": self.vehicle_product.id,
                            "quantity": 1.0,
                            "price_unit": 100.0,
                        }
                    )
                ],
            }
        )
        line = invoice.invoice_line_ids
        vehicle_lot = self.env["stock.lot"].create(
            {
                "name": "CHASIS-MANUAL",
                "product_id": self.vehicle_product.id,
                "motor_serial": "MOTOR-MANUAL",
            }
        )
        plate_lot = self.env["stock.lot"].create(
            {"name": "PLACA-MANUAL", "product_id": self.plate_product.id}
        )
        self.assertIn(vehicle_lot, line.selectable_vehicle_lot_ids)
        self.assertIn(plate_lot, line.selectable_plate_lot_ids)
        line.vehicle_lot_id = vehicle_lot
        line.plate_lot_id = plate_lot
        self.assertEqual(line.vehicle_lot_id, vehicle_lot)
        self.assertEqual(line.plate_lot_id, plate_lot)

    def test_plate_wizard_only_offers_dispatched_plates(self):
        order = self.env["sale.order"].create({"partner_id": self.partner_a.id})
        vehicle_so_line = self.env["sale.order.line"].create(
            {
                "order_id": order.id,
                "product_id": self.vehicle_product.id,
                "product_uom_qty": 1.0,
            }
        )
        plate_so_line = vehicle_so_line.plate_line_ids
        self.assertTrue(plate_so_line)
        vehicle_lot = self.env["stock.lot"].create(
            {
                "name": "CHASIS-DISP",
                "product_id": self.vehicle_product.id,
                "motor_serial": "MOTOR-DISP",
            }
        )
        other_vehicle_lot = self.env["stock.lot"].create(
            {
                "name": "CHASIS-OTRO",
                "product_id": self.vehicle_product.id,
                "motor_serial": "MOTOR-OTRO",
            }
        )
        dispatched_plate = self.env["stock.lot"].create(
            {"name": "PLACA-DISP", "product_id": self.plate_product.id}
        )
        other_plate = self.env["stock.lot"].create(
            {"name": "PLACA-OTRA", "product_id": self.plate_product.id}
        )
        invoice = self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": self.partner_a.id,
                "invoice_line_ids": [
                    Command.create(
                        {
                            "product_id": self.vehicle_product.id,
                            "quantity": 1.0,
                            "price_unit": 100.0,
                            "sale_line_ids": [Command.link(vehicle_so_line.id)],
                        }
                    ),
                    Command.create(
                        {
                            "product_id": self.plate_product.id,
                            "quantity": 1.0,
                            "price_unit": 10.0,
                            "sale_line_ids": [Command.link(plate_so_line.id)],
                        }
                    ),
                ],
            }
        )
        vehicle_line = invoice.invoice_line_ids.filtered(
            lambda line: line.product_id == self.vehicle_product
        )
        plate_line = invoice.invoice_line_ids.filtered(
            lambda line: line.product_id == self.plate_product
        )
        self.assertEqual(plate_line.vehicle_line_id, vehicle_line)
        stock_location = self.env.ref("stock.stock_location_stock")
        customer_location = self.env.ref("stock.stock_location_customers")
        vehicle_move = self.env["stock.move"].create(
            {
                "name": "CHASIS-DISP",
                "product_id": self.vehicle_product.id,
                "product_uom_qty": 1.0,
                "product_uom": self.vehicle_product.uom_id.id,
                "location_id": stock_location.id,
                "location_dest_id": customer_location.id,
                "sale_line_id": vehicle_so_line.id,
                "state": "done",
            }
        )
        self.env["stock.move.line"].create(
            {
                "move_id": vehicle_move.id,
                "product_id": self.vehicle_product.id,
                "product_uom_id": self.vehicle_product.uom_id.id,
                "quantity": 1.0,
                "lot_id": vehicle_lot.id,
                "location_id": stock_location.id,
                "location_dest_id": customer_location.id,
            }
        )
        move = self.env["stock.move"].create(
            {
                "name": "PLACA-DISP",
                "product_id": self.plate_product.id,
                "product_uom_qty": 1.0,
                "product_uom": self.plate_product.uom_id.id,
                "location_id": stock_location.id,
                "location_dest_id": customer_location.id,
                "sale_line_id": plate_so_line.id,
                "state": "done",
            }
        )
        self.env["stock.move.line"].create(
            {
                "move_id": move.id,
                "product_id": self.plate_product.id,
                "product_uom_id": self.plate_product.uom_id.id,
                "quantity": 1.0,
                "lot_id": dispatched_plate.id,
                "location_id": stock_location.id,
                "location_dest_id": customer_location.id,
            }
        )
        wizard = (
            self.env["account.move.assign.plate"]
            .with_context(default_move_line_id=vehicle_line.id)
            .create({})
        )
        self.assertEqual(len(wizard.line_ids), 1)
        self.assertEqual(wizard.line_ids.available_vehicle_lot_ids, vehicle_lot)
        self.assertNotIn(other_vehicle_lot, wizard.line_ids.available_vehicle_lot_ids)
        self.assertEqual(wizard.line_ids.available_plate_ids, dispatched_plate)
        self.assertNotIn(other_plate, wizard.line_ids.available_plate_ids)
        lot_ids = [
            option[0]
            for option in self.env["stock.lot"]
            .with_context(assign_vehicle_move_line_id=vehicle_line.id)
            .name_search(name="", operator="ilike", limit=10)
        ]
        self.assertEqual(lot_ids, [vehicle_lot.id])
        plate_ids = [
            option[0]
            for option in self.env["stock.lot"]
            .with_context(assign_plate_move_line_id=vehicle_line.id)
            .name_search(name="", operator="ilike", limit=10)
        ]
        self.assertEqual(plate_ids, [dispatched_plate.id])

    def test_wizard_allows_selecting_lot_and_shows_motor_serial(self):
        invoice = self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": self.partner_a.id,
                "invoice_line_ids": [
                    Command.create(
                        {
                            "product_id": self.vehicle_product.id,
                            "quantity": 1.0,
                            "price_unit": 100.0,
                        }
                    )
                ],
            }
        )
        line = invoice.invoice_line_ids
        lot_1 = self.env["stock.lot"].create(
            {
                "name": "CHASIS-SEL-1",
                "product_id": self.vehicle_product.id,
                "motor_serial": "MOTOR-SEL-1",
            }
        )
        lot_2 = self.env["stock.lot"].create(
            {
                "name": "CHASIS-SEL-2",
                "product_id": self.vehicle_product.id,
                "motor_serial": "MOTOR-SEL-2",
            }
        )
        plate = self.env["stock.lot"].create(
            {"name": "PLACA-SEL", "product_id": self.plate_product.id}
        )
        line.vehicle_lot_id = lot_1
        wizard = (
            self.env["account.move.assign.plate"]
            .with_context(default_move_line_id=line.id)
            .create({})
        )
        self.assertEqual(len(wizard.line_ids), 1)
        self.assertIn(lot_1, wizard.line_ids.available_vehicle_lot_ids)
        self.assertIn(lot_2, wizard.line_ids.available_vehicle_lot_ids)
        wizard.line_ids.lot_id = lot_2
        self.assertEqual(wizard.line_ids.motor_serial, "MOTOR-SEL-2")
        wizard.line_ids.plate_lot_id = plate
        wizard.action_assign()
        self.assertEqual(lot_2.plate_lot_id, plate)
        self.assertEqual(line.vehicle_lot_id, lot_2)
        self.assertEqual(line.plate_lot_id, plate)

    def test_assign_plate_links_invoice_line(self):
        invoice = self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": self.partner_a.id,
                "invoice_line_ids": [
                    Command.create(
                        {
                            "product_id": self.vehicle_product.id,
                            "quantity": 1.0,
                            "price_unit": 100.0,
                        }
                    ),
                    Command.create(
                        {
                            "product_id": self.plate_product.id,
                            "quantity": 1.0,
                            "price_unit": 10.0,
                        }
                    ),
                ],
            }
        )
        vehicle_line = invoice.invoice_line_ids.filtered(
            lambda line: line.product_id == self.vehicle_product
        )
        plate_line = invoice.invoice_line_ids.filtered(
            lambda line: line.product_id == self.plate_product
        )
        vehicle_lot = self.env["stock.lot"].create(
            {
                "name": "CHASIS-INV",
                "product_id": self.vehicle_product.id,
                "motor_serial": "MOTOR-INV",
            }
        )
        plate_lot = self.env["stock.lot"].create(
            {
                "name": "PLACA-INV",
                "product_id": self.plate_product.id,
            }
        )
        vehicle_line.vehicle_lot_id = vehicle_lot
        wizard = (
            self.env["account.move.assign.plate"]
            .with_context(default_move_line_id=vehicle_line.id)
            .create({})
        )
        self.assertEqual(len(wizard.line_ids), 1)
        wizard.line_ids.plate_lot_id = plate_lot
        wizard.action_assign()
        self.assertEqual(vehicle_lot.plate_lot_id, plate_lot)
        self.assertEqual(vehicle_line.plate_lot_id, plate_lot)
        self.assertEqual(plate_line.vehicle_line_id, vehicle_line)
