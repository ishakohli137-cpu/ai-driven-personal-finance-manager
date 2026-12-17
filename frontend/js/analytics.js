/* ============================================================================
   Financial Analytics Controller (Daily/Weekly/Monthly/Yearly + Filters)
   ============================================================================ */

(function () {
  const { apiFetch, requireAuth, formatCurrency, escapeHtml, showToast } = window.FinanceApp;
  const charts = {};

  function renderChart(key, canvasId, config) {
    if (charts[key]) charts[key].destroy();
    charts[key] = new Chart(document.getElementById(canvasId), config);
  }

  function renderAnalytics(data) {
    const k = data.kpis;
    document.getElementById("anaTotalExp").textContent = formatCurrency(k.total_expenses);
    document.getElementById("anaTotalInc").textContent = formatCurrency(k.total_income);
    document.getElementById("anaAvgTx").textContent = formatCurrency(k.average_transaction);
    document.getElementById("anaTxCount").textContent = `${k.transaction_count} expense transactions`;
    document.getElementById("anaHighest").textContent = formatCurrency(k.highest_expense);
    document.getElementById("anaHighestDesc").textContent = k.highest_expense_desc || "—";
    document.getElementById("anaLowest").textContent = formatCurrency(k.lowest_expense);
    document.getElementById("anaLowestDesc").textContent = k.lowest_expense_desc || "—";

    renderChart("daily", "chartDaily", {
      type: "bar",
      data: {
        labels: data.daily.map((d) => d.label),
        datasets: [{ label: "Daily Spending", data: data.daily.map((d) => d.total), backgroundColor: "#3b82f6", borderRadius: 4 }],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } },
    });

    renderChart("weekly", "chartWeekly", {
      type: "line",
      data: {
        labels: data.weekly.map((w) => w.label),
        datasets: [{ label: "Weekly Spending", data: data.weekly.map((w) => w.total), borderColor: "#8b5cf6", backgroundColor: "rgba(139,92,246,0.12)", fill: true, tension: 0.3 }],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } },
    });

    renderChart("monthly", "chartMonthly", {
      type: "bar",
      data: {
        labels: data.income_vs_expenses.map((m) => m.month),
        datasets: [
          { label: "Income", data: data.income_vs_expenses.map((m) => m.income), backgroundColor: "#10b981", borderRadius: 5 },
          { label: "Expenses", data: data.income_vs_expenses.map((m) => m.expenses), backgroundColor: "#ef4444", borderRadius: 5 },
          { label: "Savings", data: data.income_vs_expenses.map((m) => m.savings), backgroundColor: "#2563eb", borderRadius: 5 },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
    });

    renderChart("yearly", "chartYearly", {
      type: "bar",
      data: {
        labels: data.yearly.map((y) => y.label),
        datasets: [{ label: "Yearly Expenses", data: data.yearly.map((y) => y.total), backgroundColor: "#f59e0b", borderRadius: 6 }],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } },
    });

    renderChart("catBreak", "chartCatBreakdown", {
      type: "doughnut",
      data: {
        labels: data.category_breakdown.map((c) => c.category),
        datasets: [
          {
            data: data.category_breakdown.map((c) => c.total),
            backgroundColor: ["#2563eb", "#10b981", "#8b5cf6", "#f59e0b", "#ef4444", "#06b6d4", "#ec4899", "#6366f1", "#14b8a6", "#64748b"],
          },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "right" } } },
    });

    const catTbody = document.getElementById("anaCategoryTableBody");
    if (!data.category_breakdown.length) {
      catTbody.innerHTML = `<tr><td colspan="5" class="text-center py-4 text-muted">No expense data in selected range.</td></tr>`;
    } else {
      catTbody.innerHTML = data.category_breakdown
        .map(
          (c) => `
          <tr>
            <td><strong>${escapeHtml(c.category)}</strong></td>
            <td>${c.count}</td>
            <td class="text-end">${formatCurrency(c.average)}</td>
            <td class="text-end text-expense">${formatCurrency(c.total)}</td>
            <td class="text-end">${c.percentage.toFixed(1)}%</td>
          </tr>
        `
        )
        .join("");
    }

    const budgetTbody = document.getElementById("anaBudgetPerfBody");
    const budgets = data.budget_performance || [];
    if (!budgets.length) {
      budgetTbody.innerHTML = `<tr><td colspan="5" class="text-center py-4 text-muted">No budgets configured yet.</td></tr>`;
    } else {
      budgetTbody.innerHTML = budgets
        .slice(0, 10)
        .map(
          (b) => `
          <tr>
            <td>${escapeHtml(b.budget_month)}</td>
            <td><strong>${escapeHtml(b.category)}</strong></td>
            <td class="text-end">${formatCurrency(b.amount_limit)}</td>
            <td class="text-end">${formatCurrency(b.amount_spent)}</td>
            <td class="text-end">${b.utilization_pct.toFixed(1)}% (${escapeHtml(b.status)})</td>
          </tr>
        `
        )
        .join("");
    }
  }

  async function loadAnalytics() {
    const params = new URLSearchParams();
    const s = document.getElementById("anaStartDate").value;
    const e = document.getElementById("anaEndDate").value;
    const c = document.getElementById("anaCategory").value;
    if (s) params.set("start_date", s);
    if (e) params.set("end_date", e);
    if (c && c !== "All") params.set("category", c);

    try {
      const qs = params.toString();
      const data = await apiFetch(`/analytics${qs ? `?${qs}` : ""}`);
      renderAnalytics(data);
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  document.addEventListener("DOMContentLoaded", async () => {
    await requireAuth("analytics", "Financial Analytics");
    await loadAnalytics();

    document.getElementById("analyticsFilterForm").addEventListener("submit", (e) => {
      e.preventDefault();
      loadAnalytics();
    });
    document.getElementById("resetAnalyticsBtn").addEventListener("click", () => {
      document.getElementById("analyticsFilterForm").reset();
      loadAnalytics();
    });
  });
})();
