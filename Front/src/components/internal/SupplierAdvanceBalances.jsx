const money = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });

export default function SupplierAdvanceBalances({ balances }) {
  return (
    <div role="status" className="space-y-1 text-xs text-gray-700">
      {balances?.failed ? (
        <p>Não foi possível consultar os saldos deste fornecedor.</p>
      ) : balances ? (
        <>
          <p>Saldo positivo atual <strong>{money.format(balances.positive)}</strong></p>
          <p>Saldo devedor atual <strong>{money.format(balances.debt)}</strong></p>
        </>
      ) : (
        <p>Consultando os saldos do fornecedor...</p>
      )}
    </div>
  );
}
