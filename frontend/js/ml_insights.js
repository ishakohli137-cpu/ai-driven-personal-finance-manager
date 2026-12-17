/* ============================================================================
   ML Insights & Expense Predictions Controller
   Handles ml_insights.html (3 core ML sections) and predictions.html
   ============================================================================ */

(function () {
  const { apiFetch, requireAuth, formatCurrency, escapeHtml, showToast } = window.FinanceApp;
  const charts = {};

  function drawChart(key, canvasId, config) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    if (charts[key]) charts[key].destroy();
    charts[key] = new Chart(canvas, config);
  }

  function renderCategorizationSection(catData) {
    const metrics = catData.metrics || {};
    document.getElementById("rfAccuracy").textContent =
      metrics.accuracy != null ? `${(metrics.accuracy * 100).toFixed(1)}%` : "Run training";
    document.getElementById("rfPrecision").textContent =
      metrics.precision != null ? `${(metrics.precision * 100).toFixed(1)}%` : "—";
    document.getElementById("rfRecall").textContent =
      metrics.recall != null ? `${(metrics.recall * 100).toFixed(1)}%` : "—";
    document.getElementById("rfF1").textContent =
      metrics.f1_score != null ? `${(metrics.f1_score * 100).toFixed(1)}%` : "—";
    document.getElementById("rfAutoCount").textContent = catData.total_auto_categorized ?? 0;
    document.getElementById("rfCorrCount").textContent = catData.total_user_corrected ?? 0;

    const tbody = document.getElementById("rfPredictionsBody");
    const rows = catData.recent_predictions || [];
    if (!rows.length) {
      tbody.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-muted">No ML-categorized user expenses yet. Add expenses on the Expenses page.</td></tr>`;
    } else {
      tbody.innerHTML = rows
        .map((r) => {
          const conf = r.prediction_confidence != null ? `${(r.prediction_confidence * 100).toFixed(1)}%` : "—";
          const status = r.was_corrected
            ? `<span class="badge-pill badge-warning">Corrected by User</span>`
            : `<span class="badge-pill badge-ml">Accepted</span>`;
          return `
            <tr>
              <td>${escapeHtml(r.transaction_date)}</td>
              <td><strong>${escapeHtml(r.description)}</strong></td>
              <td><span class="badge-pill badge-neutral">${escapeHtml(r.predicted_category)}</span></td>
              <td><span class="badge-pill badge-income">${escapeHtml(r.category)}</span></td>
              <td>${conf}</td>
              <td>${status}</td>
            </tr>
          `;
        })
        .join("");
    }
  }

  function renderPredictionSection(predWrapper) {
    const forecast = predWrapper.forecast || predWrapper;
    const statusBox = document.getElementById("lrStatusBanner");
    const nextAmtEl = document.getElementById("lrPredictedAmount");
    const nextMonthEl = document.getElementById("lrTargetMonth");

    if (!forecast.has_sufficient_data) {
      nextAmtEl.textContent = "More Data Needed";
      nextMonthEl.textContent = `${forecast.months_available || 0} / ${forecast.months_required || 3} months recorded`;
      statusBox.className = "alert-banner warning";
      statusBox.innerHTML = `<i class="bi bi-info-circle-fill"></i><div>${escapeHtml(forecast.message)}</div>`;
    } else {
      nextAmtEl.textContent = formatCurrency(forecast.predicted_amount);
      nextMonthEl.textContent = `Estimated for ${forecast.target_month} (Linear Regression Estimate)`;
      statusBox.className = "alert-banner info";
      statusBox.innerHTML = `<i class="bi bi-graph-up-arrow"></i><div>${escapeHtml(forecast.message)}</div>`;
    }

    const um = forecast.user_model_metrics || forecast.baseline_model_metrics || {};
    document.getElementById("lrMae").textContent = um.mae != null ? formatCurrency(um.mae) : "—";
    document.getElementById("lrMse").textContent = um.mse != null ? Number(um.mse).toLocaleString("en-IN") : "—";
    document.getElementById("lrRmse").textContent = um.rmse != null ? formatCurrency(um.rmse) : "—";
    document.getElementById("lrR2").textContent = um.r2_score != null ? Number(um.r2_score).toFixed(4) : "—";

    const comp = forecast.comparison || [];
    const labels = comp.map((c) => c.month);
    const actuals = comp.map((c) => c.actual_amount);
    const fitted = comp.map((c) => c.fitted_amount);

    if (forecast.has_sufficient_data && forecast.target_month) {
      labels.push(`${forecast.target_month} (Est.)`);
      actuals.push(null);
      fitted.push(forecast.predicted_amount);
    }

    drawChart("lrChart", "chartLrPrediction", {
      type: "line",
      data: {
        labels,
        datasets: [
          { label: "Actual Monthly Expenses", data: actuals, borderColor: "#2563eb", backgroundColor: "#2563eb", tension: 0.25 },
          { label: "Linear Regression Trend & Forecast", data: fitted, borderColor: "#6366f1", borderDash: [6, 4], tension: 0.1 },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
    });

    const compTbody = document.getElementById("lrComparisonBody");
    if (compTbody) {
      if (!comp.length) {
        compTbody.innerHTML = `<tr><td colspan="4" class="text-center py-3 text-muted">At least 3 months of expenses are needed to display historical vs fitted comparison.</td></tr>`;
      } else {
        compTbody.innerHTML = comp
          .map((row) => {
            const diff = row.actual_amount - row.fitted_amount;
            return `
              <tr>
                <td>${escapeHtml(row.month)}</td>
                <td class="text-end">${formatCurrency(row.actual_amount)}</td>
                <td class="text-end">${formatCurrency(row.fitted_amount)}</td>
                <td class="text-end">${diff >= 0 ? "+" : ""}${formatCurrency(diff)}</td>
              </tr>
            `;
          })
          .join("");
      }
    }

    const savedBody = document.getElementById("lrSavedPredictionsBody");
    if (savedBody) {
      const saved = forecast.saved_predictions || [];
      if (!saved.length) {
        savedBody.innerHTML = `<tr><td colspan="5" class="text-center py-3 text-muted">No stored forecast snapshots yet.</td></tr>`;
      } else {
        savedBody.innerHTML = saved
          .map(
            (s) => `
            <tr>
              <td><strong>${escapeHtml(s.target_month)}</strong></td>
              <td class="text-end text-ml">${formatCurrency(s.predicted_amount)}</td>
              <td class="text-end">${s.live_actual_amount > 0 ? formatCurrency(s.live_actual_amount) : "Pending"}</td>
              <td>${s.months_used} months</td>
              <td>${s.r2_score != null ? Number(s.r2_score).toFixed(3) : "—"}</td>
            </tr>
          `
          )
          .join("");
      }
    }
  }

  function renderClusterSection(clusterWrapper) {
    const analysis = clusterWrapper.analysis || clusterWrapper;
    const banner = document.getElementById("kmStatusBanner");
    const profileEl = document.getElementById("kmProfileLabel");
    const descEl = document.getElementById("kmProfileDesc");
    const silEl = document.getElementById("kmSilhouette");

    if (!analysis.has_sufficient_data) {
      profileEl.textContent = "Insufficient Data";
      descEl.textContent = analysis.message || "";
      silEl.textContent = "—";
      banner.className = "alert-banner warning";
      banner.innerHTML = `<i class="bi bi-info-circle-fill"></i><div>${escapeHtml(analysis.message)}</div>`;
      document.getElementById("kmComparisonBody").innerHTML =
        `<tr><td colspan="4" class="text-center py-3 text-muted">Record more monthly transactions to compare against cluster averages.</td></tr>`;
      return;
    }

    profileEl.textContent = analysis.profile_label;
    descEl.textContent = analysis.profile_description;
    silEl.textContent = analysis.silhouette_score != null ? Number(analysis.silhouette_score).toFixed(4) : "—";
    banner.className = "alert-banner info";
    banner.innerHTML = `<i class="bi bi-diagram-3-fill"></i><div>${escapeHtml(analysis.message)}</div>`;

    const comparisons = analysis.comparisons || [];
    const tbody = document.getElementById("kmComparisonBody");
    tbody.innerHTML = comparisons
      .map((c) => {
        const isCurrency = !["savings_percentage", "transaction_frequency"].includes(c.feature);
        const fmt = (v) =>
          c.feature === "savings_percentage"
            ? `${Number(v).toFixed(1)}%`
            : c.feature === "transaction_frequency"
            ? `${Number(v).toFixed(0)} tx`
            : formatCurrency(v);
        return `
          <tr>
            <td><strong>${escapeHtml(c.label)}</strong></td>
            <td class="text-end">${fmt(c.user_value)}</td>
            <td class="text-end">${fmt(c.cluster_average)}</td>
            <td class="text-end">${isCurrency || c.feature === "savings_percentage" ? (c.difference >= 0 ? "+" : "") + fmt(c.difference) : c.difference}</td>
          </tr>
        `;
      })
      .join("");

    // Elbow chart
    const elbow = analysis.elbow_evaluation || [];
    if (elbow.length) {
      drawChart("elbowChart", "chartKmElbow", {
        type: "line",
        data: {
          labels: elbow.map((e) => `k=${e.k}`),
          datasets: [
            {
              label: "Silhouette Score",
              data: elbow.map((e) => e.silhouette_score),
              borderColor: "#6366f1",
              backgroundColor: "rgba(99,102,241,0.14)",
              fill: true,
              tension: 0.25,
            },
          ],
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
      });
    }
  }

  document.addEventListener("DOMContentLoaded", async () => {
    const page = document.body.dataset.page;
    if (page === "predictions") {
      await requireAuth("predictions", "Expense Predictions (Linear Regression)");
      try {
        const res = await apiFetch("/ml/expense-prediction");
        renderPredictionSection({ forecast: res.prediction });
      } catch (err) {
        showToast(err.message, "error");
      }
      return;
    }

    await requireAuth("ml_insights", "Machine Learning Insights");
    try {
      const data = await apiFetch("/ml/insights");
      renderCategorizationSection(data.categorization);
      renderPredictionSection(data.prediction);
      renderClusterSection(data.clustering);

      const recEl = document.getElementById("mlRecommendationsList");
      const recs = data.recommendations || [];
      if (recEl) {
        recEl.innerHTML = recs.length
          ? recs
              .map(
                (r) => `
              <div class="recommendation-item ${escapeHtml(r.severity)}">
                <strong>${escapeHtml(r.title)}</strong>
                <div style="font-size:0.86rem;color:var(--text-secondary);">${escapeHtml(r.message)}</div>
              </div>`
              )
              .join("")
          : `<div class="empty-state">No recommendations yet.</div>`;
      }
    } catch (err) {
      showToast(err.message, "error");
    }
  });
})();
