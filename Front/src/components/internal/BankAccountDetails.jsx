export const bankAccountTypes = {
	corrente: "Conta corrente",
	poupanca: "Conta poupança",
	pagamento: "Conta de pagamento",
};

export const bankAccountFields = [
	{ key: "bank", label: "Banco", maxLength: 100 },
	{ key: "branch", label: "Agência", maxLength: 20 },
	{ key: "account", label: "Conta com dígito", maxLength: 30 },
	{ key: "account_type", label: "Tipo de conta" },
	{ key: "holder", label: "Titular", maxLength: 150 },
];

export default function BankAccountDetails({ account }) {
	return (
		<dl className="mt-1 grid gap-x-3 gap-y-2 text-sm sm:grid-cols-2">
			{bankAccountFields.map(({ key, label }) => (
				<div key={key} className="min-w-0">
					<dt className="text-xs text-gray-600">{label}</dt>
					<dd className="break-words font-semibold text-gray-900">
						{key === "account_type" ? bankAccountTypes[account[key]] : account[key]}
					</dd>
				</div>
			))}
		</dl>
	);
}

export function BankAccountPanel({ account }) {
	return (
		<div className="rounded-xl border border-amber-100 bg-amber-50/40 p-4 md:col-span-2">
			<h3 className="text-sm font-semibold text-gray-900">Conta bancária</h3>
			<BankAccountDetails account={account} />
			<p className="mt-3 text-xs text-gray-600">Para alterar os dados bancários, fale com a equipe do Grupo FX Metálicos.</p>
		</div>
	);
}
