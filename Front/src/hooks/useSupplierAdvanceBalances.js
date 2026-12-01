import { useEffect, useState } from "react";
import { fetchPendingAdvancesForSupplier } from "@/services/advancesData";
import { fetchSupplier } from "@/services/entityData";

export default function useSupplierAdvanceBalances(supplierId) {
  const [result, setResult] = useState(null);

  useEffect(() => {
    if (!supplierId) {
      setResult(null);
      return;
    }

    let active = true;
    setResult(null);
    Promise.all([fetchSupplier(supplierId), fetchPendingAdvancesForSupplier(supplierId)])
      .then(([supplier, advances]) => {
        if (!active) return;
        const openAdvances = advances.filter((advance) => Number(advance.value_remaining) > 0);
        setResult({
          supplierId,
          positive: supplier.advanceCreditBalance,
          debt: openAdvances.reduce((sum, advance) => sum + Number(advance.value_remaining), 0),
          openCount: openAdvances.length,
        });
      })
      .catch(() => {
        if (active) setResult({ supplierId, failed: true });
      });

    return () => { active = false; };
  }, [supplierId]);

  return supplierId === result?.supplierId ? result : null;
}
