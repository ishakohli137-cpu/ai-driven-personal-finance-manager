/* ============================================================================
   Budget Management Controller (Monthly & Category Budgets + 75/90/100% Alerts)
   ============================================================================ */

(function () {
  const { apiFetch, requireAuth, formatCurrency, escapeHtml, showToast } = window.FinanceApp;
  let activeBudgets = [];

  function defaultMonth() {
    const now = new Date();
    return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
  }

  function renderAlerts(alerts) {
    const container = document.getElementById("budgetAlertsContainer");
    if (!alerts || !alerts.length) {
      container.innerHTML = "";
      return;
    }
    container.innerHTML = alerts
      .map(
        (a) => `
        <div class="alert-banner ${a.severity === "alert" ? "alert" : "warning"}">
          <i class="bi bi-exclamation-triangle-fill"></i>
          <div>
            <strong>${escapeHtml(a.level)} Budget Threshold Notification:</strong>
            ${escapeHtml(a.message)}
          </div>
        </div>
      `
      )
      .join("");
  }

  function renderActiveBudgets(budgets) {
    const grid = document.getElementById("budgetsGrid");
    if (!budgets || !budgets.length) {
      grid.innerHTML = `<div class="surface-card empty-state"><i class="bi bi-bullseye"></i>No budgets created for this month yet. Create an overall or category budget on the left.</div>`;
      return;
    }

    grid.innerHTML = budgets
      .map((b) => {
        const pct = Math.min(b.utilization_pct, 100);
        const fillClass = b.utilization_pct >= 90 ? "danger" : b.utilization_pct >= 75 ? "warn" : "safe";
        const badgeClass =
          b.utilization_pct >= 100
            ? "badge-expense"
            : b.utilization_pct >= 75
            ? "badge-warning"
            : "badge-income";

        return `
          <div class="surface-card">
            <div class="d-flex justify-content-between align-items-start mb-2">
              <div>
                <h3 style="margin:0;font-size:1rem;font-weight:700;">${escapeHtml(b.category)}</h3>
                <div class="text-muted" style="font-size:0.8rem;">Month: ${escapeHtml(b.budget_month)}</div>
              </div>
              <span class="badge-pill ${badgeClass}">${b.utilization_pct.toFixed(1)}% · ${escapeHtml(b.status)}</span>
            </div>

            <div class="progress-track my-2">
              <div class="progress-fill ${fillClass}" style="width:${pct}%;"></div>
            </div>

            <div class="d-flex justify-content-between" style="font-size:0.84rem;">
              <span>Spent: <strong>${formatCurrency(b.amount_spent)}</strong></span>
              <span>Limit: <strong>${formatCurrency(b.amount_limit)}</strong></span>
            </div>
            <div class="mt-1" style="font-size:0.82rem;color:${b.remaining_amount < 0 ? "#dc2626" : "var(--text-secondary)"};">
              Remaining: <strong>${formatCurrency(b.remaining_amount)}</strong>
            </div>
            ${b.notes ? `<div class="text-muted mt-1" style="font-size:0.78rem;">${escapeHtml(b.notes)}</div>` : ""}

            <div class="d-flex gap-2 mt-3 justify-content-end">
              <button type="button" class="btn-fintech btn-fintech-outline btn-edit-budget" data-id="${b.budget_id}" style="padding:0.3rem 0.65rem;font-size:0.78rem;">Edit</button>
              <button type="button" class="btn-fintech btn-fintech-danger btn-del-budget" data-id="${b.budget_id}" style="padding:0.3rem 0.65rem;font-size:0.78rem;">Delete</button>
            </div>
          </div>
        `;
      })
      .join("");

    grid.querySelectorAll(".btn-edit-budget").forEach((btn) =>
      btn.addEventListener("click", () => startEdit(Number(btn.dataset.id)))
    );
    grid.querySelectorAll(".btn-del-budget").forEach((btn) =>
      btn.addEventListener("click", () => deleteBudget(Number(btn.dataset.id)))
    );
  }

  function renderHistory(history) {
    const tbody = document.getElementById("budgetHistoryBody");
    if (!history || !history.length) {
      tbody.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-muted">No budget history yet.</td></tr>`;
      return;
    }
    tbody.innerHTML = history
      .map(
        (b) => `
        <tr>
          <td>${escapeHtml(b.budget_month)}</td>
          <td><strong>${escapeHtml(b.category)}</strong></td>
          <td class="text-end">${formatCurrency(b.amount_limit)}</td>
          <td class="text-end">${formatCurrency(b.amount_spent)}</td>
          <td class="text-end ${b.remaining_amount < 0 ? "text-expense" : "text-income"}">${formatCurrency(b.remaining_amount)}</td>
          <td>${b.utilization_pct.toFixed(1)}% (${escapeHtml(b.status)})</td>
        </tr>
      `
      )
      .join("");
  }

  async function loadBudgets() {
    const month = document.getElementById("budgetMonthFilter").value || defaultMonth();
    try {
      const res = await apiFetch(`/budgets?month=${encodeURIComponent(month)}`);
      activeBudgets = res.budgets || [];
      renderAlerts(res.alerts || []);
      renderActiveBudgets(activeBudgets);
      renderHistory(res.history || []);
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  function startEdit(budgetId) {
    const b = activeBudgets.find((item) => item.budget_id === budgetId);
    if (!b) return;
    document.getElementById("editingBudgetId").value = b.budget_id;
    document.getElementById("budgetCategory").value = b.category;
    document.getElementById("budgetMonth").value = b.budget_month;
    document.getElementById("budgetLimit").value = b.amount_limit;
    document.getElementById("budgetNotes").value = b.notes || "";
    document.getElementById("budgetFormTitle").textContent = "Edit Budget";
    document.getElementById("budgetSubmitBtn").textContent = "Update Budget";
    document.getElementById("cancelBudgetEditBtn").classList.remove("d-none");
  }

  function resetForm() {
    document.getElementById("budgetForm").reset();
    document.getElementById("editingBudgetId").value = "";
    document.getElementById("budgetMonth").value = document.getElementById("budgetMonthFilter").value || defaultMonth();
    document.getElementById("budgetFormTitle").textContent = "Create / Update Monthly Budget";
    document.getElementById("budgetSubmitBtn").textContent = "Save Budget";
    document.getElementById("cancelBudgetEditBtn").classList.add("d-none");
  }

  async function deleteBudget(budgetId) {
    if (!confirm("Delete this budget?")) return;
    try {
      await apiFetch(`/budgets/${budgetId}`, { method: "DELETE" });
      showToast("Budget deleted.", "success");
      await loadBudgets();
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  document.addEventListener("DOMContentLoaded", async () => {
    await requireAuth("budgets", "Budget Management");
    const m = defaultMonth();
    document.getElementById("budgetMonthFilter").value = m;
    document.getElementById("budgetMonth").value = m;
    await loadBudgets();

    document.getElementById("budgetMonthFilter").addEventListener("change", loadBudgets);
    document.getElementById("cancelBudgetEditBtn").addEventListener("click", resetForm);

    document.getElementById("budgetForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const editId = document.getElementById("editingBudgetId").value;
      const body = {
        category: document.getElementById("budgetCategory").value,
        budget_month: document.getElementById("budgetMonth").value,
        amount_limit: document.getElementById("budgetLimit").value,
        notes: document.getElementById("budgetNotes").value.trim(),
      };
      try {
        if (editId) {
          await apiFetch(`/budgets/${editId}`, { method: "PUT", body });
          showToast("Budget updated.", "success");
        } else {
          await apiFetch("/budgets", { method: "POST", body });
          showToast("Budget saved.", "success");
        }
        resetForm();
        await loadBudgets();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });
})();
