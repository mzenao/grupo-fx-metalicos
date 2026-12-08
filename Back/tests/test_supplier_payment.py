import unittest
from unittest.mock import patch

from app.extensions import db
from app.models import Purchase, PurchaseAttachment, Supplier, User
from tests import test_supplier_history


class SupplierPaymentTests(unittest.TestCase):
    def setUp(self):
        fixture = test_supplier_history.SupplierHistoryTests()
        # SQLite autoincrements only primary keys declared as INTEGER.
        with patch.object(Supplier.__table__.c.id, "type", db.Integer()), patch.object(
            User.__table__.c.id, "type", db.Integer()
        ):
            fixture.setUp()
        self.addCleanup(fixture.tearDown)
        self.client = fixture.client
        self.employee = {"Authorization": "Bearer test-2"}
        self.supplier = {"Authorization": "Bearer test-3"}
        self.bank = {
            "bank": "Banco Teste", "branch": "0001", "account": "12345-6",
            "account_type": "corrente", "holder": "Fornecedor Teste",
        }
        self.address = {"rua": "Rua Teste", "numero": "1", "bairro": "Centro", "cidade": "São Paulo", "estado": "SP", "pais": "Brasil", "cep": "01001-000"}
        supplier = db.session.get(Supplier, 1)
        supplier.vehicle_plate = "FOB"
        for field, value in self.address.items():
            setattr(supplier, field, value)
        db.session.commit()
        self.profile = {"name_or_company": "Fornecedor Teste", "document": "52998224725", "email": "user3@example.test"}

    def test_employee_creates_supplier_without_pix(self):
        response = self.client.post("/api/suppliers", headers=self.employee, json={
            "email": "conta@example.test", "password": "senha-teste", "is_pf": True,
            "name": "Titular", "cpf": "12345678909",
            "vehicle_plate": "FOB", "bank_account": self.bank, **self.address,
        })
        self.assertEqual(response.status_code, 201, response.json)
        self.assertEqual(response.json["data"]["bank_account"], self.bank)
        self.assertIsNone(response.json["data"]["pix_key_type"])
        self.assertIsNone(response.json["data"]["pix_key_value"])

    def test_switches_payment_method_and_limits_access(self):
        response = self.client.put("/api/suppliers/1", headers=self.employee, json={
            "cpf": self.profile["document"], "bank_account": self.bank,
        })
        self.assertEqual(response.status_code, 200, response.json)
        self.assertEqual(response.json["data"]["bank_account"], self.bank)
        self.assertIsNone(response.json["data"]["pix_key_value"])
        self.assertEqual(self.client.get("/api/suppliers/1", headers={"Authorization": "Bearer test-4"}).status_code, 404)
        self.assertEqual(self.client.put("/api/suppliers/1", headers=self.supplier, json={"bank_account": None}).status_code, 403)
        profile = self.client.put("/api/auth/me", headers=self.supplier, json=self.profile)
        self.assertEqual(profile.status_code, 200, profile.json)
        self.assertEqual(profile.json["data"]["supplier"]["bank_account"], self.bank)
        for payment_fields in ({"bank_account": None}, {"pix_key_type": "cpf"}):
            denied = self.client.put("/api/auth/me", headers=self.supplier, json={**self.profile, **payment_fields})
            self.assertEqual(denied.status_code, 400, denied.json)
        self.assertEqual(self.client.get("/api/auth/me", headers=self.supplier).json["data"]["supplier"]["bank_account"], self.bank)
        restored = self.client.put("/api/suppliers/1", headers=self.employee, json={"bank_account": None, "pix_key_type": "cpf"})
        self.assertEqual(restored.status_code, 200, restored.json)
        self.assertIsNone(restored.json["data"]["bank_account"])
        self.assertEqual(restored.json["data"]["pix_key_value"], self.profile["document"])

    def test_public_registration_and_incomplete_bank_accounts_are_rejected(self):
        denied = self.client.post("/api/auth/register-supplier", json={"bank_account": self.bank})
        self.assertEqual(denied.status_code, 400)
        self.assertIn("cadastro interno", denied.json["errors"]["detail"])
        response = self.client.put("/api/suppliers/1", headers=self.employee, json={
            "cpf": self.profile["document"], "bank_account": {**self.bank, "account": ""},
        })
        self.assertEqual(response.status_code, 400, response.json)
        self.assertIsNone(self.client.get("/api/suppliers/1", headers=self.employee).json["data"]["bank_account"])

    def test_purchase_confirmation_sends_observation_by_whatsapp_and_email(self):
        purchase = db.session.get(Purchase, 1)
        purchase.observation = "Carga conferida.\nTicket revisado."
        purchase.supplier.phone = "11912345678"
        db.session.add(PurchaseAttachment(id=1, purchase_id=1, file_name="ticket.pdf", file_path="https://example.test/ticket.pdf", file_type="application/pdf"))
        db.session.commit()
        with patch("app.routes.purchase_routes.ZapiService") as whatsapp, patch("app.routes.purchase_routes.ResendService") as email:
            send_email = email.return_value.send_email_with_attachments
            send_email.side_effect = [RuntimeError("temporary error"), {}]
            first = self.client.post("/api/purchases/1/send-comprovantes", headers=self.employee)
            retry = self.client.post("/api/purchases/1/send-comprovantes", headers=self.employee)

        self.assertEqual(first.status_code, 200, first.json)
        self.assertFalse(first.json["data"]["email_sent"])
        self.assertEqual(retry.status_code, 200, retry.json)
        self.assertTrue(retry.json["data"]["email_sent"])
        expected = "Observação: Carga conferida.\nTicket revisado."
        whatsapp.return_value.send_text_message.assert_called_once()
        self.assertIn(expected, whatsapp.return_value.send_text_message.call_args.kwargs["message"])
        self.assertEqual(send_email.call_count, 2)
        for call in send_email.call_args_list:
            self.assertIn(expected, call.kwargs["body_text"])
