from flask import Blueprint, abort, g, request

from app.middlewares.auth_middleware import login_required
from app.middlewares.role_middleware import roles_required
from app.services.supplier_service import (
	create_supplier,
	delete_supplier,
	get_supplier,
	list_suppliers,
	update_supplier_balances,
	update_supplier,
)
from app.utils.response import success_response
from app.utils.security import verify_password
from app.services.supplier_history_service import get_supplier_history


supplier_bp = Blueprint("suppliers", __name__)


def _require_current_password_for_delete() -> None:
	payload = request.get_json(silent=True) or {}
	current_password = str(payload.get("current_password") or "").strip()
	current_user = getattr(g, "current_user", None)

	if not current_password:
		raise ValueError("Senha atual obrigatoria para exclusao")

	if not current_user or not verify_password(current_user.password_hash, current_password):
		raise ValueError("Senha atual invalida")


@supplier_bp.get("")
@login_required
@roles_required("admin", "employee")
def list_suppliers_route():
	return success_response("Suppliers fetched successfully", list_suppliers())


@supplier_bp.get("/<int:supplier_id>")
@login_required
@roles_required("admin", "employee", "supplier")
def get_supplier_route(supplier_id: int):
	user = g.current_user
	if user.role == "supplier" and (user.supplier is None or user.supplier.id != supplier_id):
		abort(404)
	return success_response("Supplier fetched successfully", get_supplier(supplier_id).to_dict())


@supplier_bp.get("/<int:supplier_id>/history")
@login_required
@roles_required("admin", "employee")
def get_supplier_history_route(supplier_id: int):
	return success_response("Supplier history fetched successfully", get_supplier_history(supplier_id, request.args))


@supplier_bp.post("")
@login_required
@roles_required("admin", "employee")
def create_supplier_route():
	payload = request.get_json(silent=True) or {}
	supplier = create_supplier(payload, allow_bank_account=True)
	return success_response("Supplier created successfully", supplier.to_dict(), 201)


@supplier_bp.put("/<int:supplier_id>")
@login_required
@roles_required("admin", "employee")
def update_supplier_route(supplier_id: int):
	payload = request.get_json(silent=True) or {}
	supplier = update_supplier(supplier_id, payload)
	return success_response("Supplier updated successfully", supplier.to_dict())


@supplier_bp.patch("/<int:supplier_id>/balances")
@login_required
@roles_required("admin", "employee")
def update_supplier_balances_route(supplier_id: int):
	payload = request.get_json(silent=True) or {}
	current_user = getattr(g, "current_user", None)
	data = update_supplier_balances(supplier_id, payload, current_user)
	return success_response("Supplier balances updated successfully", data)


@supplier_bp.delete("/<int:supplier_id>")
@login_required
@roles_required("admin", "employee")
def delete_supplier_route(supplier_id: int):
	_require_current_password_for_delete()
	delete_supplier(supplier_id)
	return success_response("Supplier deleted successfully", None)
