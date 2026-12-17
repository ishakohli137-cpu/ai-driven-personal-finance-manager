/* ============================================================================
   Main Dashboard Controller (8 KPIs, ML Insights Strip, 6 Chart.js Charts)
   ============================================================================ */

(function () {
  const { apiFetch, requireAuth, formatCurrency, escapeHtml, showToast } = window.FinanceApp;
  const charts = {};

  function destroyChart(id) {
    if (charts[id]) {
      charts[id].destroy();
      delete charts[id];
    }
  }

  function renderKpis(summary, activeMonth) {
    document.getElementById("activeMonthBadge").textContent = `Period: ${activeMonth}`;
    document.getElementById("kpiIncome").textContent = formatCurrency(summary.total_income);
    document.getElementById("kpiExpenses").textContent = formatCurrency(summary.total_expenses);
    document.getElementById("kpiSavings").textContent = formatCurrency(summary.current_savings);
    document.getElementById("kpiSavingsPct").textContent = `${summary.savings_percentage.toFixed(1)}% savings rate`;
    document.getElementById("kpiBudget").textContent =
      summary.budget_limit > 0 ? formatCurrency(summary.remaining_budget) : "No budget";
    document.getElementById("kpiBudgetSub").textContent =
      summary.budget_limit > 0 ? `of ${formatCurrency(summary.budget_limit)} limit` : "Set a budget to track";
    document.getElementById("kpiTransactions").textContent = summary.total_transactions;
    document.getElementById("kpiTxSub").textContent = `${summary.income_transactions} income · ${summary.expense_transactions} expenses`;
    document.getElementById("kpiTopCat").textContent = summary.highest_spending_category || "None";
    document.getElementById("kpiTopCatAmt").textContent = formatCurrency(summary.highest_spending_amount);
    document.getElementById("kpiDailyAvg").textContent = formatCurrency(summary.average_daily_spending);
  }

  function renderMlInsightsStrip(ml) {
    const pred = ml.prediction || {};
    const cluster = ml.clustering || {};
    const recs = ml.recommendations || [];

    const predValEl = document.getElementById("mlNextMonthValue");
    const predSubEl = document.getElementById("mlNextMonthSub");
    if (pred.has_sufficient_data && pred.predicted_amount !== null) {
      predValEl.textContent = formatCurrency(pred.predicted_amount);
      predSubEl.textContent = `Estimate for ${pred.target_month} (${pred.months_available} months analyzed)`;
    } else {
      predValEl.textContent = "More Data Needed";
      predSubEl.textContent = pred.message || "Need at least 3 months of expenses.";
    }

    const clusterValEl = document.getElementById("mlClusterValue");
    const clusterSubEl = document.getElementById("mlClusterSub");
    if (cluster.has_sufficient_data) {
      clusterValEl.textContent = cluster.profile_label;
      clusterSubEl.textContent = cluster.profile_description || "K-Means spending profile";
    } else {
      clusterValEl.textContent = "Insufficient Activity";
      clusterSubEl.textContent = cluster.message || "Add at least 3 expenses to compute cluster.";
    }

    const recListEl = document.getElementById("dashboardRecommendations");
    if (!recs.length) {
      recListEl.innerHTML = `<div class="empty-state"><i class="bi bi-lightbulb"></i>Add income and expense records to generate personalized insights.</div>`;
    } else {
      recListEl.innerHTML = recs
        .map(
          (r) => `
          <div class="recommendation-item ${escapeHtml(r.severity)}">
            <div class="d-flex justify-content-between align-items-center mb-1">
              <strong>${escapeHtml(r.title)}</strong>
              ${r.metric_value ? `<span class="badge-pill badge-neutral">${escapeHtml(r.metric_value)}</span>` : ""}
            </div>
            <div style="font-size:0.86rem;color:var(--text-secondary);">${escapeHtml(r.message)}</div>
          </div>
        `
        )
        .join("");
    }
  }

  function renderRecentTransactions(items) {
    const tbody = document.getElementById("recentAutoTxBody");
    if (!items || !items.length) {
      tbody.innerHTML = `<tr><td colspan="6" class="text-center text-muted py-4">No expense transactions recorded yet.</td></tr>`;
      return;
    }
    tbody.innerHTML = items
      .map((tx) => {
        const conf = tx.prediction_confidence != null ? `${(tx.prediction_confidence * 100).toFixed(0)}%` : "—";
        const mlBadge = tx.predicted_category
          ? tx.was_corrected
            ? `<span class="badge-pill badge-warning" title="User corrected from ${escapeHtml(tx.predicted_category)}">Corrected (${conf})</span>`
            : `<span class="badge-pill badge-ml">Auto (${conf})</span>`
          : `<span class="badge-pill badge-neutral">Manual</span>`;
        return `
          <tr>
            <td>${escapeHtml(tx.transaction_date)}</td>
            <td><strong>${escapeHtml(tx.description)}</strong></td>
            <td><span class="badge-pill badge-neutral">${escapeHtml(tx.category)}</span></td>
            <td>${mlBadge}</td>
            <td>${escapeHtml(tx.payment_method)}</td>
            <td class="text-end text-expense">${formatCurrency(tx.amount)}</td>
          </tr>
        `;
      })
      .join("");
  }

  function renderCharts(data) {
    const series = data.charts.monthly_series || [];
    const cats = data.charts.category_distribution || [];
    const budgets = data.charts.budget_utilization || [];
    const prediction = (data.ml_insights && data.ml_insights.prediction) || {};

    const months = series.map((s) => s.month);
    const incomes = series.map((s) => s.income);
    const expenses = series.map((s) => s.expenses);
    const savings = series.map((s) => s.savings);

    // 1. Income vs Expenses
    destroyChart("incomeVsExpense");
    charts.incomeVsExpense = new Chart(document.getElementById("chartIncomeVsExpense"), {
      type: "bar",
      data: {
        labels: months,
        datasets: [
          { label: "Income", data: incomes, backgroundColor: "#10b981", borderRadius: 6 },
          { label: "Expenses", data: expenses, backgroundColor: "#ef4444", borderRadius: 6 },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
    });

    // 2. Category-wise Expense Distribution
    destroyChart("categoryDist");
    charts.categoryDist = new Chart(document.getElementById("chartCategoryDist"), {
      type: "doughnut",
      data: {
        labels: cats.length ? cats.map((c) => c.category) : ["No Expenses"],
        datasets: [
          {
            data: cats.length ? cats.map((c) => c.total_amount) : [1],
            backgroundColor: cats.length
              ? ["#2563eb", "#10b981", "#8b5cf6", "#f59e0b", "#ef4444", "#06b6d4", "#ec4899", "#6366f1", "#14b8a6", "#64748b"]
              : ["#cbd5e1"],
          },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "right" } } },
    });

    // 3. Monthly Spending Trends
    destroyChart("spendingTrends");
    charts.spendingTrends = new Chart(document.getElementById("chartSpendingTrends"), {
      type: "line",
      data: {
        labels: months,
        datasets: [
          {
            label: "Monthly Expenses",
            data: expenses,
            borderColor: "#ef4444",
            backgroundColor: "rgba(239,68,68,0.12)",
            fill: true,
            tension: 0.3,
          },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
    });

    // 4. Monthly Savings Trends
    destroyChart("savingsTrends");
    charts.savingsTrends = new Chart(document.getElementById("chartSavingsTrends"), {
      type: "line",
      data: {
        labels: months,
        datasets: [
          {
            label: "Monthly Savings",
            data: savings,
            borderColor: "#10b981",
            backgroundColor: "rgba(16,185,129,0.12)",
            fill: true,
            tension: 0.3,
          },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
    });

    // 5. Budget Utilization
    destroyChart("budgetUtil");
    charts.budgetUtil = new Chart(document.getElementById("chartBudgetUtil"), {
      type: "bar",
      data: {
        labels: budgets.length ? budgets.map((b) => b.category) : ["No Budgets"],
        datasets: [
          {
            label: "Spent",
            data: budgets.length ? budgets.map((b) => b.amount_spent) : [0],
            backgroundColor: "#f59e0b",
            borderRadius: 6,
          },
          {
            label: "Budget Limit",
            data: budgets.length ? budgets.map((b) => b.amount_limit) : [0],
            backgroundColor: "#94a3b8",
            borderRadius: 6,
          },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
    });

    // 6. Expense Prediction Chart (Linear Regression)
    destroyChart("expensePrediction");
    const hist = prediction.comparison || [];
    const predLabels = hist.map((h) => h.month);
    const actualSeries = hist.map((h) => h.actual_amount);
    const forecastSeries = hist.map((h) => h.fitted_amount);

    if (prediction.has_sufficient_data && prediction.target_month) {
      predLabels.push(`${prediction.target_month} (Est.)`);
      actualSeries.push(null);
      forecastSeries.push(prediction.predicted_amount);
    }

    charts.expensePrediction = new Chart(document.getElementById("chartExpensePrediction"), {
      type: "line",
      data: {
        labels: predLabels.length ? predLabels : months,
        datasets: [
          {
            label: "Actual Monthly Spend",
            data: predLabels.length ? actualSeries : expenses,
            borderColor: "#2563eb",
            backgroundColor: "#2563eb",
            tension: 0.25,
          },
          {
            label: "Linear Regression Trend & Estimate",
            data: predLabels.length ? forecastSeries : [],
            borderColor: "#6366f1",
            borderDash: [6, 4],
            tension: 0.1,
          },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
    });
  }

  async function loadDashboard(month = "") {
    try {
      const qs = month ? `?month=${encodeURIComponent(month)}` : "";
      const data = await apiFetch(`/dashboard${qs}`);
      const monthInput = document.getElementById("dashboardMonthFilter");
      if (monthInput && !monthInput.value) {
        monthInput.value = data.active_month;
      }
      renderKpis(data.summary, data.active_month);
      renderMlInsightsStrip(data.ml_insights);
      renderRecentTransactions(data.recent_expenses);
      renderCharts(data);
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  document.addEventListener("DOMContentLoaded", async () => {
    await requireAuth("dashboard", "Financial Dashboard");
    await loadDashboard();

    document.getElementById("applyMonthBtn").addEventListener("click", () => {
      const m = document.getElementById("dashboardMonthFilter").value;
      loadDashboard(m);
    });
  });
})();
