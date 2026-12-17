/* ============================================================================
   Expense Management Controller + Live Random Forest Auto-Categorization
   ============================================================================ */

(function () {
  const { apiFetch, requireAuth, formatCurrency, escapeHtml, showToast, state } = window.FinanceApp;
  let expenseRecords = [];
  let userOverrodeCategory = false;
  let lastPrediction = null;
  let debounceTimer = null;

  function setDefaults() {
    const dateInput = document.getElementById("expenseDate");
    if (dateInput && !dateInput.value) {
      dateInput.value = new Date().toISOString().split("T")[0];
    }
    const pmSelect = document.getElementById("expensePaymentMethod");
    if (pmSelect && state.preferences && state.preferences.default_payment_method) {
      pmSelect.value = state.preferences.default_payment_method;
    }
  }

  async function runCategoryPrediction() {
    const editingId = document.getElementById("editingExpenseId").value;
    if (editingId) return;
    if (state.preferences && state.preferences.auto_categorize_enabled === false) return;

    const desc = document.getElementById("expenseDescription").value.trim();
    const amt = document.getElementById("expenseAmount").value || 0;
    const box = document.getElementById("mlPredictionBox");

    if (desc.length < 2) {
      box.classList.add("d-none");
      lastPrediction = null;
      return;
    }

    try {
      const pred = await apiFetch("/ml/predict-category", {
        method: "POST",
        body: { description: desc, amount: amt },
      });
      lastPrediction = pred;
      box.classList.remove("d-none");

      const predCatEl = document.getElementById("mlPredictedCat");
      const confEl = document.getElementById("mlConfidenceBadge");
      const msgEl = document.getElementById("mlPredictionMsg");
      const altEl = document.getElementById("mlAlternatives");

      predCatEl.textContent = pred.predicted_category || "Other";
      const pct = pred.confidence_pct != null ? `${pred.confidence_pct}% confidence` : "—";
      confEl.textContent = pct;
      confEl.className = `badge-pill ${pred.low_confidence ? "badge-warning" : "badge-ml"}`;
      msgEl.textContent = pred.message || "";

      if (pred.alternatives && pred.alternatives.length) {
        altEl.innerHTML = pred.alternatives
          .map(
            (a) =>
              `<button type="button" class="badge-pill badge-neutral border-0 btn-pick-alt" data-cat="${escapeHtml(a.category)}" style="cursor:pointer;">${escapeHtml(a.category)} (${a.confidence_pct}%)</button>`
          )
          .join(" ");
        altEl.querySelectorAll(".btn-pick-alt").forEach((btn) =>
          btn.addEventListener("click", () => {
            document.getElementById("expenseCategory").value = btn.dataset.cat;
            userOverrodeCategory = btn.dataset.cat !== pred.predicted_category;
          })
        );
      } else {
        altEl.innerHTML = "";
      }

      if (!userOverrodeCategory && pred.predicted_category) {
        document.getElementById("expenseCategory").value = pred.predicted_category;
      }
    } catch (_err) {
      // Keep manual category selection available if prediction fails
    }
  }

  function schedulePrediction() {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(runCategoryPrediction, 320);
  }

  function buildFilterQuery() {
    const params = new URLSearchParams();
    const map = {
      category: "expFilterCategory",
      payment_method: "expFilterPayment",
      start_date: "expFilterStart",
      end_date: "expFilterEnd",
      min_amount: "expFilterMin",
      max_amount: "expFilterMax",
      search: "expFilterSearch",
      sort_by: "expFilterSort",
    };
    Object.entries(map).forEach(([k, id]) => {
      const val = document.getElementById(id).value.trim();
      if (val && val !== "All") params.set(k, val);
    });
    return params.toString();
  }

  async function loadExpenses() {
    try {
      const qs = buildFilterQuery();
      const res = await apiFetch(`/expenses${qs ? `?${qs}` : ""}`);
      expenseRecords = res.expenses || [];
      document.getElementById("expenseTotalDisplay").textContent = formatCurrency(res.total_amount || 0);
      document.getElementById("expenseCountDisplay").textContent = `${expenseRecords.length} entries`;

      const tbody = document.getElementById("expenseTableBody");
      if (!expenseRecords.length) {
        tbody.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-muted">No expenses found. Add an expense above to test ML auto-categorization!</td></tr>`;
        return;
      }

      tbody.innerHTML = expenseRecords
        .map((row) => {
          const conf = row.prediction_confidence != null ? `${(row.prediction_confidence * 100).toFixed(0)}%` : "—";
          const mlCell = row.predicted_category
            ? row.was_corrected
              ? `<span class="badge-pill badge-warning" title="Predicted: ${escapeHtml(row.predicted_category)}">Corrected (${conf})</span>`
              : `<span class="badge-pill badge-ml">Auto (${conf})</span>`
            : `<span class="badge-pill badge-neutral">Manual</span>`;

          return `
            <tr>
              <td>${escapeHtml(row.transaction_date)}</td>
              <td>
                <strong>${escapeHtml(row.description)}</strong>
                ${row.notes ? `<div class="text-muted" style="font-size:0.78rem;">${escapeHtml(row.notes)}</div>` : ""}
              </td>
              <td><span class="badge-pill badge-neutral">${escapeHtml(row.category)}</span></td>
              <td>${mlCell}</td>
              <td>${escapeHtml(row.payment_method)}</td>
              <td class="text-end text-expense">${formatCurrency(row.amount)}</td>
              <td class="text-end">
                <button type="button" class="btn-fintech btn-fintech-outline btn-edit-exp" data-id="${row.expense_id}" style="padding:0.3rem 0.6rem;font-size:0.78rem;">Edit</button>
                <button type="button" class="btn-fintech btn-fintech-danger btn-del-exp" data-id="${row.expense_id}" style="padding:0.3rem 0.6rem;font-size:0.78rem;">Delete</button>
              </td>
            </tr>
          `;
        })
        .join("");

      tbody.querySelectorAll(".btn-edit-exp").forEach((btn) =>
        btn.addEventListener("click", () => startEdit(Number(btn.dataset.id)))
      );
      tbody.querySelectorAll(".btn-del-exp").forEach((btn) =>
        btn.addEventListener("click", () => deleteExpense(Number(btn.dataset.id)))
      );
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  function startEdit(expenseId) {
    const rec = expenseRecords.find((r) => r.expense_id === expenseId);
    if (!rec) return;
    document.getElementById("editingExpenseId").value = rec.expense_id;
    document.getElementById("expenseDescription").value = rec.description;
    document.getElementById("expenseAmount").value = rec.amount;
    document.getElementById("expenseDate").value = rec.transaction_date;
    document.getElementById("expenseCategory").value = rec.category;
    document.getElementById("expensePaymentMethod").value = rec.payment_method;
    document.getElementById("expenseNotes").value = rec.notes || "";
    document.getElementById("mlPredictionBox").classList.add("d-none");
    document.getElementById("expenseFormTitle").textContent = "Edit Expense";
    document.getElementById("expenseSubmitBtn").textContent = "Update Expense";
    document.getElementById("cancelExpenseEditBtn").classList.remove("d-none");
    userOverrodeCategory = true;
  }

  function resetForm() {
    document.getElementById("expenseForm").reset();
    document.getElementById("editingExpenseId").value = "";
    document.getElementById("expenseFormTitle").textContent = "Add Expense (ML Auto-Categorized)";
    document.getElementById("expenseSubmitBtn").textContent = "Save Expense";
    document.getElementById("cancelExpenseEditBtn").classList.add("d-none");
    document.getElementById("mlPredictionBox").classList.add("d-none");
    userOverrodeCategory = false;
    lastPrediction = null;
    setDefaults();
  }

  async function deleteExpense(expenseId) {
    if (!confirm("Delete this expense record?")) return;
    try {
      await apiFetch(`/expenses/${expenseId}`, { method: "DELETE" });
      showToast("Expense deleted.", "success");
      await loadExpenses();
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  document.addEventListener("DOMContentLoaded", async () => {
    await requireAuth("expenses", "Expense Management");
    setDefaults();
    await loadExpenses();

    document.getElementById("expenseDescription").addEventListener("input", () => {
      userOverrodeCategory = false;
      schedulePrediction();
    });
    document.getElementById("expenseAmount").addEventListener("input", schedulePrediction);
    document.getElementById("predictNowBtn").addEventListener("click", () => {
      userOverrodeCategory = false;
      runCategoryPrediction();
    });

    document.getElementById("expenseCategory").addEventListener("change", () => {
      const selected = document.getElementById("expenseCategory").value;
      userOverrodeCategory = !(lastPrediction && selected === lastPrediction.predicted_category);
    });

    document.getElementById("expenseForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const editId = document.getElementById("editingExpenseId").value;
      const body = {
        description: document.getElementById("expenseDescription").value.trim(),
        amount: document.getElementById("expenseAmount").value,
        transaction_date: document.getElementById("expenseDate").value,
        category: document.getElementById("expenseCategory").value,
        payment_method: document.getElementById("expensePaymentMethod").value,
        notes: document.getElementById("expenseNotes").value.trim(),
      };
      if (!editId && lastPrediction) {
        body.predicted_category = lastPrediction.predicted_category;
        body.prediction_confidence = lastPrediction.confidence;
      }

      try {
        if (editId) {
          await apiFetch(`/expenses/${editId}`, { method: "PUT", body });
          showToast("Expense updated.", "success");
        } else {
          await apiFetch("/expenses", { method: "POST", body });
          showToast("Expense saved.", "success");
        }
        resetForm();
        await loadExpenses();
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    document.getElementById("cancelExpenseEditBtn").addEventListener("click", resetForm);
    document.getElementById("expenseFilterForm").addEventListener("submit", (e) => {
      e.preventDefault();
      loadExpenses();
    });
    document.getElementById("resetExpenseFilterBtn").addEventListener("click", () => {
      document.getElementById("expenseFilterForm").reset();
      loadExpenses();
    });
  });
})();
