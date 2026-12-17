/* ============================================================================
   Income Management Controller (CRUD + Search & Source Filters)
   ============================================================================ */

(function () {
  const { apiFetch, requireAuth, formatCurrency, escapeHtml, showToast } = window.FinanceApp;
  let incomeRecords = [];

  function setTodayDefault() {
    const dateInput = document.getElementById("incomeDate");
    if (dateInput && !dateInput.value) {
      dateInput.value = new Date().toISOString().split("T")[0];
    }
  }

  function buildFilterQuery() {
    const params = new URLSearchParams();
    const map = {
      source: "incFilterSource",
      start_date: "incFilterStart",
      end_date: "incFilterEnd",
      search: "incFilterSearch",
      sort_by: "incFilterSort",
    };
    Object.entries(map).forEach(([k, id]) => {
      const val = document.getElementById(id).value.trim();
      if (val && val !== "All") params.set(k, val);
    });
    return params.toString();
  }

  async function loadIncome() {
    try {
      const qs = buildFilterQuery();
      const res = await apiFetch(`/income${qs ? `?${qs}` : ""}`);
      incomeRecords = res.income || [];
      document.getElementById("incomeTotalDisplay").textContent = formatCurrency(res.total_amount || 0);
      document.getElementById("incomeCountDisplay").textContent = `${incomeRecords.length} entries`;

      const tbody = document.getElementById("incomeTableBody");
      if (!incomeRecords.length) {
        tbody.innerHTML = `<tr><td colspan="5" class="text-center py-4 text-muted">No income records found. Add your first income entry.</td></tr>`;
        return;
      }

      tbody.innerHTML = incomeRecords
        .map(
          (row) => `
          <tr>
            <td>${escapeHtml(row.transaction_date)}</td>
            <td><span class="badge-pill badge-income">${escapeHtml(row.source)}</span></td>
            <td>${escapeHtml(row.description || "—")}</td>
            <td class="text-end text-income">${formatCurrency(row.amount)}</td>
            <td class="text-end">
              <button type="button" class="btn-fintech btn-fintech-outline btn-edit-income" data-id="${row.income_id}" style="padding:0.3rem 0.6rem;font-size:0.78rem;">Edit</button>
              <button type="button" class="btn-fintech btn-fintech-danger btn-delete-income" data-id="${row.income_id}" style="padding:0.3rem 0.6rem;font-size:0.78rem;">Delete</button>
            </td>
          </tr>
        `
        )
        .join("");

      tbody.querySelectorAll(".btn-edit-income").forEach((btn) =>
        btn.addEventListener("click", () => startEdit(Number(btn.dataset.id)))
      );
      tbody.querySelectorAll(".btn-delete-income").forEach((btn) =>
        btn.addEventListener("click", () => deleteIncome(Number(btn.dataset.id)))
      );
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  function startEdit(incomeId) {
    const rec = incomeRecords.find((r) => r.income_id === incomeId);
    if (!rec) return;
    document.getElementById("editingIncomeId").value = rec.income_id;
    document.getElementById("incomeSource").value = rec.source;
    document.getElementById("incomeAmount").value = rec.amount;
    document.getElementById("incomeDate").value = rec.transaction_date;
    document.getElementById("incomeDescription").value = rec.description || "";
    document.getElementById("incomeFormTitle").textContent = "Edit Income Record";
    document.getElementById("incomeSubmitBtn").textContent = "Update Income";
    document.getElementById("cancelIncomeEditBtn").classList.remove("d-none");
  }

  function resetForm() {
    document.getElementById("incomeForm").reset();
    document.getElementById("editingIncomeId").value = "";
    document.getElementById("incomeFormTitle").textContent = "Add New Income";
    document.getElementById("incomeSubmitBtn").textContent = "Save Income";
    document.getElementById("cancelIncomeEditBtn").classList.add("d-none");
    setTodayDefault();
  }

  async function deleteIncome(incomeId) {
    if (!confirm("Delete this income entry?")) return;
    try {
      await apiFetch(`/income/${incomeId}`, { method: "DELETE" });
      showToast("Income deleted.", "success");
      await loadIncome();
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  document.addEventListener("DOMContentLoaded", async () => {
    await requireAuth("income", "Income Management");
    setTodayDefault();
    await loadIncome();

    document.getElementById("incomeForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const editId = document.getElementById("editingIncomeId").value;
      const body = {
        source: document.getElementById("incomeSource").value,
        amount: document.getElementById("incomeAmount").value,
        transaction_date: document.getElementById("incomeDate").value,
        description: document.getElementById("incomeDescription").value.trim(),
      };
      try {
        if (editId) {
          await apiFetch(`/income/${editId}`, { method: "PUT", body });
          showToast("Income updated.", "success");
        } else {
          await apiFetch("/income", { method: "POST", body });
          showToast("Income added.", "success");
        }
        resetForm();
        await loadIncome();
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    document.getElementById("cancelIncomeEditBtn").addEventListener("click", resetForm);
    document.getElementById("incomeFilterForm").addEventListener("submit", (e) => {
      e.preventDefault();
      loadIncome();
    });
    document.getElementById("resetIncomeFilterBtn").addEventListener("click", () => {
      document.getElementById("incomeFilterForm").reset();
      loadIncome();
    });
  });
})();
