/* ============================================================================
   Unified Transactions Ledger Controller
   ============================================================================ */

(function () {
  const { apiFetch, requireAuth, formatCurrency, escapeHtml, showToast } = window.FinanceApp;

  function buildQuery() {
    const params = new URLSearchParams();
    const fields = {
      type: "filterType",
      category: "filterCategory",
      start_date: "filterStartDate",
      end_date: "filterEndDate",
      min_amount: "filterMinAmount",
      max_amount: "filterMaxAmount",
      search: "filterSearch",
      sort_by: "filterSort",
    };
    Object.entries(fields).forEach(([key, id]) => {
      const el = document.getElementById(id);
      if (el && el.value.trim() !== "" && el.value !== "All") {
        params.set(key, el.value.trim());
      }
    });
    return params.toString();
  }

  async function loadTransactions() {
    const tbody = document.getElementById("transactionsBody");
    tbody.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-muted">Loading transactions...</td></tr>`;
    try {
      const qs = buildQuery();
      const res = await apiFetch(`/transactions${qs ? `?${qs}` : ""}`);
      const rows = res.transactions || [];
      document.getElementById("txCountBadge").textContent = `${rows.length} records`;

      if (!rows.length) {
        tbody.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-muted">No matching transactions found.</td></tr>`;
        return;
      }

      tbody.innerHTML = rows
        .map((tx) => {
          const isIncome = tx.type === "income";
          const typeBadge = isIncome
            ? `<span class="badge-pill badge-income">Income</span>`
            : `<span class="badge-pill badge-expense">Expense</span>`;
          const amtClass = isIncome ? "text-income" : "text-expense";
          const mlTag = isIncome
            ? "—"
            : tx.predicted_category
            ? tx.was_corrected
              ? `<span class="badge-pill badge-warning">Corrected</span>`
              : `<span class="badge-pill badge-ml">ML Auto</span>`
            : `<span class="badge-pill badge-neutral">Manual</span>`;

          return `
            <tr>
              <td>${escapeHtml(tx.transaction_date)}</td>
              <td>${typeBadge}</td>
              <td>
                <strong>${escapeHtml(tx.title)}</strong>
                ${tx.notes && tx.type === "expense" ? `<div class="text-muted" style="font-size:0.78rem;">${escapeHtml(tx.notes)}</div>` : ""}
              </td>
              <td><span class="badge-pill badge-neutral">${escapeHtml(tx.category)}</span></td>
              <td>${escapeHtml(tx.payment_method)}</td>
              <td>${mlTag}</td>
              <td class="text-end ${amtClass}">${isIncome ? "+" : "-"}${formatCurrency(tx.amount)}</td>
            </tr>
          `;
        })
        .join("");
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  document.addEventListener("DOMContentLoaded", async () => {
    await requireAuth("transactions", "All Transactions");
    await loadTransactions();

    document.getElementById("txFilterForm").addEventListener("submit", (e) => {
      e.preventDefault();
      loadTransactions();
    });

    document.getElementById("resetTxFilters").addEventListener("click", () => {
      document.getElementById("txFilterForm").reset();
      loadTransactions();
    });
  });
})();
