import { expect, test } from "@playwright/test";

async function signIn(page) {
  await page.addInitScript(() => {
    localStorage.setItem("fx_auth_token", "test-1");
    localStorage.setItem("fx_auth_user", JSON.stringify({ id: 1, role: "admin" }));
  });
}

for (const [path, title, placeholder] of [
  ["/orders", "Nova compra de sucata", "Pesquisar Fornecedor..."],
  ["/adiantamentos", "Novo adiantamento", "Pesquisar fornecedor..."],
]) {
  test(`${title} mostra os saldos do fornecedor selecionado`, async ({ page }) => {
    await signIn(page);

    await page.goto(path);
    await page.getByRole("button", { name: new RegExp(title) }).click();
    const form = page.locator("form");
    const supplier = form.getByPlaceholder(placeholder, { exact: true });

    await supplier.fill("Fornecedor 1");
    await form.getByText(/Fornecedor 1/, { exact: false }).click();
    await expect(form.getByText(/Saldo positivo atual/)).toContainText("50,00");
    await expect(form.getByText(/Saldo devedor atual/)).toContainText("200,00");

    await supplier.fill("Fornecedor 3");
    await form.getByText(/Fornecedor 3/, { exact: false }).click();
    await expect(form.getByText(/Saldo positivo atual/)).toContainText("0,00");
    await expect(form.getByText(/Saldo devedor atual/)).toContainText("0,00");

    if (path === "/orders") {
      await expect(form.getByLabel("Observação (opcional)")).toBeEditable();
    }
  });
}

test("compra pode gerar crédito sem adiantamento em aberto", async ({ page }) => {
  await signIn(page);
  await page.goto("/orders");
  await page.getByRole("button", { name: /Nova compra de sucata/ }).click();
  const form = page.locator("form");
  await form.getByPlaceholder("Pesquisar Fornecedor...").fill("Fornecedor 3");
  await form.getByText(/Fornecedor 3/).click();
  await form.getByRole("checkbox", { name: "Gerar saldo positivo" }).check();
  await form.getByPlaceholder("Valor total", { exact: true }).fill("2000");
  await expect(form.getByText(/Após a compra, saldo devedor/)).toHaveText(/saldo positivo R\$\s*2\.000,00/);
});

test("adiantamento mostra a prévia do pagamento com crédito e mostra os totais do fornecedor", async ({ page }) => {
  await signIn(page);
  await page.goto("/adiantamentos");
  await page.getByRole("button", { name: /Novo adiantamento/ }).click();
  const form = page.locator("form");
  await form.getByPlaceholder("Pesquisar fornecedor...").fill("Fornecedor 1");
  await form.getByText(/Fornecedor 1/).click();
  await form.getByPlaceholder("Ex.: 1500").fill("10000");
  await form.getByRole("checkbox", { name: /Somar saldo positivo/ }).check();
  await expect(form.getByText(/Total a pagar/)).toHaveText(/10\.050,00/);
  await expect(form.getByText(/Dívida gerada/)).toHaveText(/10\.000,00/);

  await page.goto("/suppliers");
  await page.getByText("Fornecedor 1", { exact: true }).click();
  await expect(page.getByText("Total adiantado", { exact: true }).locator("..")).toContainText("1.500,00");
  await expect(page.getByText("Saldo devedor", { exact: true }).locator("..")).toContainText("200,00");
});
