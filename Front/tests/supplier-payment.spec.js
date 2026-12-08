import { expect, test } from "@playwright/test";

const supplierApi = "http://127.0.0.1:5001/api/suppliers/3";

async function signIn(context, role, id) {
	await context.addInitScript(({ role, id }) => {
		localStorage.setItem("fx_auth_token", `test-${id}`);
		localStorage.setItem("fx_auth_user", JSON.stringify({ id, role, email: `user${id}@example.test` }));
	}, { role, id });
}

test("equipe cadastra conta sem Pix e fornecedor consulta os dados", async ({ page, browser, request }) => {
	const headers = { Authorization: "Bearer test-2" };
	const fixture = await request.put(supplierApi, {
		headers,
		data: {
			cpf: "52998224725", phone: "11912345678", vehicle_plate: "FOB",
			rua: "Rua Teste", numero: "1", bairro: "Centro", cidade: "São Paulo",
			estado: "SP", pais: "Brasil", cep: "01001-000",
		},
	});
	expect(fixture.ok()).toBeTruthy();

	try {
		await signIn(page.context(), "employee", 2);
		await page.goto("/suppliers");
		await page.getByRole("button", { name: "Editar fornecedor Fornecedor 3" }).click();
		await page.getByLabel(/Forma de pagamento/).selectOption("bank");
		await page.getByLabel(/^Banco/).fill("Banco Fictício");
		await page.getByLabel(/^Agência/).fill("0001");
		await page.getByLabel(/^Conta com dígito/).fill("12345-6");
		await page.getByLabel(/^Tipo de conta/).selectOption("corrente");
		await page.getByLabel(/^Titular/).fill("Titular Fictício");
		await expect(page.getByPlaceholder("Chave Pix", { exact: true })).toHaveCount(0);
		await page.getByRole("button", { name: "Salvar", exact: true }).click();
		await expect(page.getByRole("heading", { name: "Editar Fornecedor" })).toHaveCount(0);
		await page.getByText("Fornecedor 3", { exact: true }).click();
		await expect(page.getByText("Banco Fictício", { exact: true })).toBeVisible();

		await page.goto("/orders");
		await page.getByRole("button", { name: /Nova compra de sucata/ }).click();
		const form = page.locator("form");
		await form.getByPlaceholder("Pesquisar Fornecedor...").fill("Fornecedor 3");
		await form.getByText(/Fornecedor 3/).click();
		await expect(form.getByText("Conta bancária do fornecedor")).toBeVisible();
		await expect(form.getByText("12345-6", { exact: true })).toBeVisible();

		await page.goto("/supplier-history/3");
		await page.getByText("Ver cadastro completo").click();
		await expect(page.getByText("Banco Fictício", { exact: true })).toBeVisible();

		const supplierContext = await browser.newContext();
		try {
			await signIn(supplierContext, "supplier", 5);
			const portal = await supplierContext.newPage();
			await portal.goto("/account");
			await expect(portal.getByText("Banco Fictício", { exact: true })).toBeVisible();
			await expect(portal.getByRole("button", { name: "Editar chave Pix" })).toHaveCount(0);
			await portal.goto("/supplier-portal");
			await portal.getByRole("button", { name: "Minha Conta", exact: true }).click();
			await expect(portal.getByText("Banco Fictício", { exact: true })).toBeVisible();
			await expect(portal.getByRole("button", { name: "Editar chave Pix" })).toHaveCount(0);
		} finally {
			await supplierContext.close();
		}
	} finally {
		await request.put(supplierApi, { headers, data: { bank_account: null, pix_key_type: "cpf" } });
	}
});
