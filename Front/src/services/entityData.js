import { apiRequest } from "@/services/apiClient";

let employeesCache = [];
let suppliersCache = [];

function normalizePlate(value) {
  return String(value || "").replace(/\s+/g, "").toUpperCase();
}

function parseVehiclePlatesExtra(value) {
  if (Array.isArray(value)) {
    return value.map((plate) => normalizePlate(plate)).filter(Boolean);
  }

  if (typeof value === "string") {
    const trimmed = value.trim();
    if (!trimmed) return [];
    if (trimmed.startsWith("[")) {
      try {
        const parsed = JSON.parse(trimmed);
        if (Array.isArray(parsed)) {
          return parsed.map((plate) => normalizePlate(plate)).filter(Boolean);
        }
      } catch {
        return [];
      }
    }
  }

  return [];
}

function mapEmployeeFromApi(item) {
  return {
    id: item.id,
    userId: item.user_id,
    name: item.name || "",
    phone: item.phone || "",
    email: item.email || "",
    ocupance: item.occupation || "",
  };
}

function mapSupplierFromApi(item) {
  const defaultPixType = item.is_pf ? "cpf" : "cnpj";
  const pixKeyType = item.bank_account ? "bank" : (item.pix_key_type || defaultPixType).toLowerCase();
  const vehiclePlatesExtra = parseVehiclePlatesExtra(item.vehicle_plates_extra);
  const vehiclePlate = normalizePlate(item.vehicle_plate);
  const needsFob = Boolean(item.needs_fob) || vehiclePlate === "FOB";

  return {
    id: item.id,
    userId: item.user_id,
    supplierCode: item.supplier_code,
    personType: item.is_pf ? "PF" : "PJ",
    name: item.name || "",
    companyName: item.company_name || "",
    cpf: item.cpf || "",
    cnpj: item.cnpj || "",
    vehiclePlate,
    needsFob,
    vehiclePlatesExtra: needsFob ? [] : vehiclePlatesExtra,
    referenceAddress: item.reference_address || item.endereco_unificado || "",
    rua: item.rua || "",
    numero: item.numero || "",
    bairro: item.bairro || "",
    cidade: item.cidade || "",
    estado: item.estado || "",
    pais: item.pais || "Brasil",
    cep: item.cep || "",
    email: item.email || "",
    phone: item.phone || "",
    pixKeyType,
    pixKeyValue: item.pix_key_value || "",
    bankAccount: item.bank_account ?? null,
    advanceCreditBalance: Number(item.advance_credit_balance || 0),
  };
}

function mapEmployeeToApi(payload) {
  return {
    name: payload.name,
    phone: payload.phone,
    occupation: payload.ocupance,
    email: payload.email,
    ...(payload.password ? { password: payload.password } : {}),
  };
}

function mapSupplierToApi(payload) {
  const isPf = payload.personType === "PF";
  const allowedPixTypes = isPf ? ["cpf", "phone", "email", "random"] : ["cnpj", "phone", "email", "random"];
  const normalizedPixType = (payload.pixKeyType || "").toLowerCase();
  const pixKeyType = allowedPixTypes.includes(normalizedPixType)
    ? normalizedPixType
    : isPf
      ? "cpf"
      : "cnpj";
  const needsFob = Boolean(payload.needsFob);
  const mainPlate = needsFob ? "FOB" : normalizePlate(payload.vehiclePlate);
  const extraPlates = needsFob ? [] : parseVehiclePlatesExtra(payload.vehiclePlatesExtra);

  return {
    is_pf: isPf,
    name: isPf ? payload.name : payload.companyName,
    company_name: isPf ? null : payload.companyName,
    cpf: isPf ? payload.cpf : null,
    cnpj: isPf ? null : payload.cnpj,
    vehicle_plate: mainPlate,
    needs_fob: needsFob,
    vehicle_plates_extra: JSON.stringify(extraPlates),
    rua: payload.rua,
    numero: payload.numero,
    bairro: payload.bairro,
    cidade: payload.cidade,
    estado: payload.estado,
    pais: payload.pais,
    cep: payload.cep,
    email: payload.email,
    phone: payload.phone,
    bank_account: normalizedPixType === "bank" ? payload.bankAccount : null,
    pix_key_type: normalizedPixType === "bank" ? null : pixKeyType,
    pix_key_value: normalizedPixType === "bank" ? null : payload.pixKeyValue || null,
    ...(payload.password ? { password: payload.password } : {}),
  };
}

export function getStoredEmployees() {
  return [...employeesCache];
}

export function getStoredSuppliers() {
  return [...suppliersCache];
}

export function saveEmployees(employees) {
  employeesCache = Array.isArray(employees) ? [...employees] : [];
}

export function saveSuppliers(suppliers) {
  suppliersCache = Array.isArray(suppliers) ? [...suppliers] : [];
}

export async function fetchEmployees() {
  const payload = await apiRequest("employees", { method: "GET" });
  const employees = (payload?.data || []).map(mapEmployeeFromApi);
  saveEmployees(employees);
  return employees;
}

export async function createEmployee(payload) {
  const response = await apiRequest("employees", {
    method: "POST",
    body: JSON.stringify(mapEmployeeToApi(payload)),
  });
  return mapEmployeeFromApi(response.data);
}

export async function updateEmployee(employeeId, payload) {
  const response = await apiRequest(`employees/${employeeId}`, {
    method: "PUT",
    body: JSON.stringify(mapEmployeeToApi(payload)),
  });
  return mapEmployeeFromApi(response.data);
}

export async function deleteEmployee(employeeId, currentPassword) {
  await apiRequest(`employees/${employeeId}`, {
    method: "DELETE",
    body: JSON.stringify({ current_password: currentPassword }),
  });
}

export async function fetchSuppliers() {
  const payload = await apiRequest("suppliers", { method: "GET" });
  const suppliers = (payload?.data || []).map(mapSupplierFromApi);
  saveSuppliers(suppliers);
  return suppliers;
}

export async function fetchSupplier(supplierId) {
  const payload = await apiRequest(`suppliers/${encodeURIComponent(supplierId)}`, { method: "GET" });
  return mapSupplierFromApi(payload.data);
}

export async function createSupplier(payload) {
  const response = await apiRequest("suppliers", {
    method: "POST",
    body: JSON.stringify(mapSupplierToApi(payload)),
  });
  return mapSupplierFromApi(response.data);
}

export async function updateSupplier(supplierId, payload) {
  const response = await apiRequest(`suppliers/${supplierId}`, {
    method: "PUT",
    body: JSON.stringify(mapSupplierToApi(payload)),
  });
  return mapSupplierFromApi(response.data);
}

export async function updateSupplierBalances(supplierId, payload) {
  const response = await apiRequest(`suppliers/${supplierId}/balances`, {
    method: "PATCH",
    body: JSON.stringify({
      positive_balance: payload?.positiveBalance || 0,
      negative_balance: payload?.negativeBalance || 0,
    }),
  });
  return response?.data?.supplier ? mapSupplierFromApi(response.data.supplier) : null;
}

export async function deleteSupplier(supplierId, currentPassword) {
  await apiRequest(`suppliers/${supplierId}`, {
    method: "DELETE",
    body: JSON.stringify({ current_password: currentPassword }),
  });
}
