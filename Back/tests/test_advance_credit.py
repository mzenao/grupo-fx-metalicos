"""Integration coverage for supplier credit and advance payments."""
import io
import unittest
from decimal import Decimal
from contextlib import ExitStack
from unittest.mock import patch

from app.extensions import db
from app.models import Advance, AdvanceAttachment, Purchase, Supplier
from app.services.advance_service import delete_advance
from app.services.purchase_service import delete_purchase
from tests import test_supplier_history


class AdvanceCreditTests(unittest.TestCase):
    def setUp(self):
        fixture = test_supplier_history.SupplierHistoryTests()
        # SQLite autoincrements only primary keys declared as INTEGER.
        with ExitStack() as stack:
            for model in (Advance, AdvanceAttachment, Purchase):
                stack.enter_context(patch.object(model.__table__.c.id, "type", db.Integer()))
            fixture.setUp()
        self.addCleanup(fixture.tearDown)
        self.client = fixture.client
        self.staff = {"Authorization": "Bearer test-1"}
        self.advance_fields = {
            "supplier_id": 3,
            "employee_id": 1,
            "value_total": 10000,
            "advance_datetime": "2026-11-06T10:00:00",
        }

    def buy_on_credit(self, value):
        response = self.client.post("/api/purchases", headers=self.staff, json={
            "supplier_id": 3, "employee_id": 1, "material_type_id": 1,
            "weight": 10, "value": value, "purchase_datetime": "2026-11-04T12:00:00",
            "apply_advance": True,
        })
        self.assertEqual(response.status_code, 201, response.json)
        return response.json["data"]

    def test_accumulates_purchase_credit_and_pays_it_with_a_new_advance(self):
        first = self.buy_on_credit(1500)
        second = self.buy_on_credit(500)
        self.assertEqual(first["advance_credit_after"], 1500)
        self.assertEqual(second["advance_credit_after"], 2000)
        self.assertEqual(second["advance_abatement_value"], 0)
        response = self.client.post("/api/adiantamentos/with-attachments", headers=self.staff, data={
            **self.advance_fields,
            "credit_to_use": "2000",
            "files": (io.BytesIO(b"receipt"), "receipt.pdf"),
        })
        self.assertEqual(response.status_code, 201, response.json)
        advance = response.json["data"]
        self.assertEqual(advance["value_total"], 10000)
        self.assertEqual(advance["value_remaining"], 10000)
        self.assertEqual(advance["credit_used"], 2000)
        self.assertEqual(advance["payout_total"], 12000)
        history = self.client.get("/api/suppliers/3/history", headers=self.staff).json["data"]
        self.assertEqual(history["summary"]["advance_value"], 10000)
        self.assertEqual(history["balances"], {"positive": 0, "negative": 10000})
        edit = self.client.put(f'/api/adiantamentos/{advance["id"]}', headers=self.staff, json={
            "value_total": 11000,
        })
        self.assertEqual(edit.status_code, 200, edit.json)
        self.assertEqual(edit.json["data"]["payout_total"], 13000)
        self.assertEqual(edit.json["data"]["value_remaining"], 11000)
        with self.assertRaisesRegex(ValueError, "já foi utilizado"):
            delete_purchase(second["id"])

        abatement = self.buy_on_credit(3000)
        self.assertEqual(abatement["advance_abatement_value"], 3000)
        history = self.client.get("/api/suppliers/3/history", headers=self.staff).json["data"]
        self.assertEqual(history["summary"]["advance_value"], 11000)
        self.assertEqual(history["balances"], {"positive": 0, "negative": 8000})

        delete_advance(advance["id"])
        self.assertEqual(db.session.get(Supplier, 3).advance_credit_balance, Decimal("2000"))

    def test_insufficient_credit_is_rejected_and_optional_use_keeps_credit(self):
        self.buy_on_credit(2000)
        response = self.client.post("/api/adiantamentos", headers=self.staff, json={
            **self.advance_fields, "credit_to_use": 2001,
        })
        self.assertEqual(response.status_code, 400, response.json)
        response = self.client.post("/api/adiantamentos", headers=self.staff, json=self.advance_fields)
        self.assertEqual(response.status_code, 201, response.json)
        self.assertEqual(response.json["data"]["payout_total"], 10000)
        self.assertEqual(db.session.get(Supplier, 3).advance_credit_balance, Decimal("2000"))

    def test_upload_failure_rolls_back_the_credit_and_advance(self):
        self.buy_on_credit(2000)
        with patch("app.services.advance_service.save_attachment_file", side_effect=OSError("upload failed")):
            response = self.client.post("/api/adiantamentos/with-attachments", headers=self.staff, data={
                **self.advance_fields,
                "credit_to_use": "2000",
                "files": (io.BytesIO(b"receipt"), "receipt.pdf"),
            })
        self.assertEqual(response.status_code, 500)
        self.assertFalse(Advance.query.filter_by(supplier_id=3).count())
        self.assertEqual(db.session.get(Supplier, 3).advance_credit_balance, Decimal("2000"))

    def test_deleting_credit_purchase_reverses_available_credit(self):
        purchase = self.buy_on_credit(2000)
        delete_purchase(purchase["id"])
        self.assertEqual(db.session.get(Supplier, 3).advance_credit_balance, Decimal("0"))
