from odoo import Command
from odoo.tests import tagged

from odoo.addons.l10n_ve_igtf.tests.common import TestL10nVeIgtfCommon


@tagged("post_install", "-at_install")
class TestTfhkaVehicleSerials(TestL10nVeIgtfCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.vehicle_product = cls.env["product.product"].create(
            {
                "name": "MOTO HJM 150JB",
                "is_storable": True,
                "tracking": "serial",
                "is_vehicle": True,
            }
        )
        cls.plate_product = cls.env["product.product"].create(
            {
                "name": "Matrícula",
                "is_storable": True,
                "tracking": "serial",
                "is_plate": True,
            }
        )
        cls.vehicle = cls.env["stock.lot"].create(
            {
                "name": "8YW4F4G12VM002089",
                "product_id": cls.vehicle_product.id,
                "motor_serial": "162FMJSB50800251",
            }
        )
        cls.vehicle_2 = cls.env["stock.lot"].create(
            {
                "name": "8YW4F4G16VM002130",
                "product_id": cls.vehicle_product.id,
                "motor_serial": "162FMJSB50800268",
            }
        )
        cls.plate = cls.env["stock.lot"].create(
            {
                "name": "BB8K76F",
                "product_id": cls.plate_product.id,
            }
        )
        cls.plate_2 = cls.env["stock.lot"].create(
            {
                "name": "AR5X73K",
                "product_id": cls.plate_product.id,
            }
        )

    def _new_invoice(self, line_vals):
        return (
            self.env["account.move"]
            .with_company(self.company)
            .create(
                {
                    "move_type": "out_invoice",
                    "company_id": self.company.id,
                    "journal_id": self.sale_journal.id,
                    "partner_id": self.partner.id,
                    "currency_id": self.ves.id,
                    "invoice_date": self.test_date,
                    "date": self.test_date,
                    "invoice_line_ids": [Command.create(line_vals)],
                }
            )
        )

    def _vehicle_line_vals(self):
        return {
            "name": "MOTO HJM 150JB",
            "product_id": self.vehicle_product.id,
            "quantity": 1.0,
            "price_unit": 100.0,
            "account_id": self.revenue_account.id,
            "tax_ids": [Command.set(self.exempt_sale_tax.ids)],
        }

    def _serial_entries(self, invoice, line):
        return [
            entry
            for entry in invoice._tfhka_build_info_adicional_item(line)
            if entry["campo"] == "Seriales"
        ]

    def test_vehicle_line_sends_serials(self):
        invoice = self._new_invoice(
            {
                **self._vehicle_line_vals(),
                "vehicle_lot_id": self.vehicle.id,
                "plate_lot_id": self.plate.id,
            }
        )
        line = invoice.invoice_line_ids
        self.assertEqual(
            self._serial_entries(invoice, line),
            [
                {
                    "campo": "Seriales",
                    "valor": "BB8K76F|162FMJSB50800251|8YW4F4G12VM002089",
                }
            ],
        )

    def test_vehicle_line_sends_one_entry_per_lot(self):
        invoice = self._new_invoice(self._vehicle_line_vals())
        line = invoice.invoice_line_ids
        sale_line = self.env["sale.order.line"].create(
            {
                "order_id": self.env["sale.order"]
                .create({"partner_id": self.partner.id})
                .id,
                "product_id": self.vehicle_product.id,
                "product_uom_qty": 2.0,
            }
        )
        stock = self.env.ref("stock.stock_location_stock")
        suppliers = self.env.ref("stock.stock_location_suppliers")
        move = self.env["stock.move"].create(
            {
                "name": "MOTO HJM 150JB",
                "product_id": self.vehicle_product.id,
                "product_uom_qty": 2.0,
                "product_uom": self.vehicle_product.uom_id.id,
                "location_id": suppliers.id,
                "location_dest_id": stock.id,
                "sale_line_id": sale_line.id,
            }
        )
        self.env["stock.move.line"].create(
            [
                {
                    "move_id": move.id,
                    "product_id": self.vehicle_product.id,
                    "product_uom_id": self.vehicle_product.uom_id.id,
                    "quantity": 1.0,
                    "lot_id": self.vehicle.id,
                    "location_id": suppliers.id,
                    "location_dest_id": stock.id,
                },
                {
                    "move_id": move.id,
                    "product_id": self.vehicle_product.id,
                    "product_uom_id": self.vehicle_product.uom_id.id,
                    "quantity": 1.0,
                    "lot_id": self.vehicle_2.id,
                    "location_id": suppliers.id,
                    "location_dest_id": stock.id,
                },
            ]
        )
        self.vehicle.plate_lot_id = self.plate
        self.vehicle_2.plate_lot_id = self.plate_2
        line.sale_line_ids = [Command.set(sale_line.ids)]
        self.assertEqual(
            self._serial_entries(invoice, line),
            [
                {
                    "campo": "Seriales",
                    "valor": "BB8K76F|162FMJSB50800251|8YW4F4G12VM002089",
                },
                {
                    "campo": "Seriales",
                    "valor": "AR5X73K|162FMJSB50800268|8YW4F4G16VM002130",
                },
            ],
        )

    def test_non_vehicle_line_has_no_serials(self):
        invoice = self._new_invoice(
            {
                "name": "Producto normal",
                "quantity": 1.0,
                "price_unit": 100.0,
                "account_id": self.revenue_account.id,
                "tax_ids": [Command.set(self.exempt_sale_tax.ids)],
            }
        )
        line = invoice.invoice_line_ids
        self.assertEqual(self._serial_entries(invoice, line), [])
