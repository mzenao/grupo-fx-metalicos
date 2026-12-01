"""Purchase observation integration tests with a disposable database."""
import io
import unittest
from unittest.mock import patch

from app.extensions import db
from app.models import Purchase, PurchaseAttachment
from tests import test_supplier_history


class PurchaseObservationTests(unittest.TestCase):
    def setUp(self):
        fixture = test_supplier_history.SupplierHistoryTests()
        # SQLite autoincrements only primary keys declared as INTEGER.
        with patch.object(Purchase.__table__.c.id, "type", db.Integer()), patch.object(
            PurchaseAttachment.__table__.c.id, "type", db.Integer()
        ):
            fixture.setUp()
        self.addCleanup(fixture.tearDown)
        self.client = fixture.client
        self.staff = {"Authorization": "Bearer test-1"}
        self.supplier = {"Authorization": "Bearer test-3"}
        self.fields = {
            "supplier_id": 1,
            "employee_id": 1,
            "material_type_id": 1,
            "weight": 10,
            "value": 30,
            "purchase_datetime": "2026-11-06T10:00:00",
        }

    def test_observation_is_saved_from_multipart_and_visible_only_to_staff(self):
        response = self.client.post(
            "/api/purchases/with-attachments",
            data={
                **self.fields,
                "observation": "  Conferir pesagem\nTicket revisado.  ",
                "files": (io.BytesIO(b"ticket"), "ticket.pdf"),
            },
            headers=self.staff,
        )
        self.assertEqual(response.status_code, 201, response.json)
        purchase = response.json["data"]
        self.assertEqual(purchase["observation"], "Conferir pesagem\nTicket revisado.")

        url = f'/api/purchases/{purchase["id"]}'
        self.assertEqual(self.client.get(url, headers=self.staff).json["data"]["observation"], purchase["observation"])
        self.assertNotIn("observation", self.client.get(url, headers=self.supplier).json["data"])
        self.assertTrue(all("observation" not in row for row in self.client.get("/api/purchases", headers=self.supplier).json["data"]))

    def test_json_creation_optional_update_and_clear(self):
        response = self.client.post("/api/purchases", json=self.fields, headers=self.staff)
        self.assertEqual(response.status_code, 201, response.json)
        self.assertIsNone(response.json["data"]["observation"])

        url = f'/api/purchases/{response.json["data"]["id"]}'
        for fields, expected in [
            ({"observation": "Nova observação"}, "Nova observação"),
            ({"weight": 15}, "Nova observação"),
            ({"observation": " "}, None),
        ]:
            edit = self.client.put(url, json=fields, headers=self.staff)
            self.assertEqual(edit.status_code, 200, edit.json)
            self.assertEqual(edit.json["data"]["observation"], expected)

    def test_observation_must_be_text(self):
        response = self.client.post(
            "/api/purchases", json={**self.fields, "observation": ["ticket"]}, headers=self.staff
        )
        self.assertEqual(response.status_code, 400, response.json)
