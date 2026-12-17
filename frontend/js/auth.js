/* ============================================================================
   Shared API Client, Auth Guard, Navigation Shell, Profile & Settings Logic
   ============================================================================ */

(function () {
  const host = window.location.hostname || "127.0.0.1";
  const isFlaskOrigin = window.location.port === "5000";
  const API_BASE = isFlaskOrigin ? "/api" : `http://${host}:5000/api`;

  const state = {
    user: null,
    preferences: {
      currency: "INR",
      currency_symbol: "₹",
      default_payment_method: "UPI",
      budget_alert_75: true,
      budget_alert_90: true,
      budget_alert_100: true,
      auto_categorize_enabled: true,
      low_confidence_threshold: 0.45,
      theme: "light",
    },
  };

  function escapeHtml(value) {
    if (value === null || value === undefined) return "";
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatCurrency(amount) {
    const sym = (state.preferences && state.preferences.currency_symbol) || "₹";
    const num = Number(amount || 0);
    const absFormatted = Math.abs(num).toLocaleString("en-IN", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    });
    return num < 0 ? `-${sym}${absFormatted}` : `${sym}${absFormatted}`;
  }

  function showToast(message, type = "info") {
    let container = document.getElementById("toastContainer");
    if (!container) {
      container = document.createElement("div");
      container.id = "toastContainer";
      container.className = "toast-container";
      document.body.appendChild(container);
    }
    const toast = document.createElement("div");
    toast.className = `toast-item ${type}`;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 4000);
  }

  async function apiFetch(path, options = {}) {
    const config = {
      method: options.method || "GET",
      credentials: "include",
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
    };
    if (options.body !== undefined) {
      config.body = typeof options.body === "string" ? options.body : JSON.stringify(options.body);
    }
    const response = await fetch(`${API_BASE}${path}`, config);
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const error = new Error(payload.error || `Request failed (${response.status})`);
      error.status = response.status;
      error.payload = payload;
      throw error;
    }
    return payload;
  }

  function applyTheme(theme) {
    if (theme === "dark") {
      document.body.classList.add("theme-dark");
    } else {
      document.body.classList.remove("theme-dark");
    }
  }

  function renderAppShell(activeKey, pageTitle) {
    const navItems = [
      { section: "Overview" },
      { key: "dashboard", href: "dashboard.html", icon: "bi-grid-1x2-fill", label: "Dashboard" },
      { key: "transactions", href: "transactions.html", icon: "bi-arrow-left-right", label: "Transactions" },
      { key: "income", href: "income.html", icon: "bi-wallet2", label: "Income" },
      { key: "expenses", href: "expenses.html", icon: "bi-receipt-cutoff", label: "Expenses" },
      { key: "budgets", href: "budgets.html", icon: "bi-bullseye", label: "Budgets" },
      { section: "Intelligence & Reports" },
      { key: "analytics", href: "analytics.html", icon: "bi-bar-chart-line-fill", label: "Analytics" },
      { key: "ml_insights", href: "ml_insights.html", icon: "bi-cpu-fill", label: "ML Insights" },
      { key: "predictions", href: "predictions.html", icon: "bi-graph-up-arrow", label: "Expense Predictions" },
      { section: "Account" },
      { key: "profile", href: "profile.html", icon: "bi-person-circle", label: "Profile" },
      { key: "settings", href: "settings.html", icon: "bi-gear-fill", label: "Settings" },
    ];

    const sidebarEl = document.getElementById("appSidebar");
    if (sidebarEl) {
      const navHtml = navItems
        .map((item) => {
          if (item.section) {
            return `<div class="sidebar-section-label">${escapeHtml(item.section)}</div>`;
          }
          const activeClass = item.key === activeKey ? "active" : "";
          return `
            <a class="sidebar-link ${activeClass}" href="${item.href}">
              <i class="bi ${item.icon}"></i>
              <span>${escapeHtml(item.label)}</span>
            </a>
          `;
        })
        .join("");

      sidebarEl.innerHTML = `
        <div class="sidebar-brand">
          <div class="sidebar-logo">AI</div>
          <div>
            <div class="sidebar-brand-text">FinSight AI</div>
            <div class="sidebar-brand-sub">Personal Finance ML</div>
          </div>
        </div>
        <nav class="sidebar-nav">${navHtml}</nav>
        <div class="sidebar-footer">
          <button type="button" id="logoutBtn" class="btn-fintech btn-fintech-outline w-100" style="color:#e2e8f0;border-color:rgba(255,255,255,0.18);">
            <i class="bi bi-box-arrow-right"></i> Logout
          </button>
        </div>
      `;
    }

    const topbarEl = document.getElementById("appTopbar");
    if (topbarEl) {
      const userName = (state.user && state.user.full_name) || "User";
      const initials = userName
        .split(" ")
        .filter(Boolean)
        .slice(0, 2)
        .map((p) => p[0].toUpperCase())
        .join("") || "U";

      topbarEl.innerHTML = `
        <div class="topbar-left">
          <button type="button" class="sidebar-toggle-btn" id="sidebarToggleBtn" aria-label="Toggle Menu">
            <i class="bi bi-list"></i>
          </button>
          <h1 class="topbar-title">${escapeHtml(pageTitle)}</h1>
        </div>
        <div class="topbar-right">
          <a href="expenses.html" class="btn-fintech btn-fintech-primary" style="padding:0.42rem 0.85rem;font-size:0.8rem;">
            <i class="bi bi-plus-lg"></i> Add Expense
          </a>
          <a href="profile.html" class="user-chip" style="text-decoration:none;color:inherit;">
            <span class="user-avatar">${escapeHtml(initials)}</span>
            <span class="user-name-label">${escapeHtml(userName)}</span>
          </a>
        </div>
      `;
    }

    const toggleBtn = document.getElementById("sidebarToggleBtn");
    if (toggleBtn && sidebarEl) {
      toggleBtn.addEventListener("click", () => sidebarEl.classList.toggle("open"));
    }

    const logoutBtn = document.getElementById("logoutBtn");
    if (logoutBtn) {
      logoutBtn.addEventListener("click", logout);
    }
  }

  async function requireAuth(activeKey, pageTitle) {
    try {
      const res = await apiFetch("/auth/me");
      state.user = res.user;
      if (res.preferences) {
        state.preferences = res.preferences;
        applyTheme(res.preferences.theme);
      }
      renderAppShell(activeKey, pageTitle);
      return res;
    } catch (err) {
      window.location.href = "login.html";
      throw err;
    }
  }

  async function logout() {
    try {
      await apiFetch("/auth/logout", { method: "POST" });
    } catch (_err) {
      // Proceed to login even if session expired
    }
    window.location.href = "login.html";
  }

  function initLoginPage() {
    const form = document.getElementById("loginForm");
    const errBox = document.getElementById("authError");
    if (!form) return;

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      errBox.classList.add("d-none");
      const btn = form.querySelector("button[type=submit]");
      btn.disabled = true;

      try {
        await apiFetch("/auth/login", {
          method: "POST",
          body: {
            email: document.getElementById("email").value.trim(),
            password: document.getElementById("password").value,
          },
        });
        window.location.href = "dashboard.html";
      } catch (err) {
        errBox.textContent = err.message;
        errBox.classList.remove("d-none");
      } finally {
        btn.disabled = false;
      }
    });
  }

  function initRegisterPage() {
    const form = document.getElementById("registerForm");
    const errBox = document.getElementById("authError");
    if (!form) return;

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      errBox.classList.add("d-none");

      const password = document.getElementById("password").value;
      const confirm = document.getElementById("confirmPassword").value;
      if (password !== confirm) {
        errBox.textContent = "Passwords do not match.";
        errBox.classList.remove("d-none");
        return;
      }

      const btn = form.querySelector("button[type=submit]");
      btn.disabled = true;
      try {
        await apiFetch("/auth/register", {
          method: "POST",
          body: {
            full_name: document.getElementById("fullName").value.trim(),
            email: document.getElementById("email").value.trim(),
            password,
            phone: document.getElementById("phone").value.trim(),
            occupation: document.getElementById("occupation").value.trim(),
            monthly_income_goal: document.getElementById("incomeGoal").value || 0,
          },
        });
        window.location.href = "dashboard.html";
      } catch (err) {
        errBox.textContent = err.message;
        errBox.classList.remove("d-none");
      } finally {
        btn.disabled = false;
      }
    });
  }

  async function initProfilePage() {
    const res = await requireAuth("profile", "My Profile & Security");
    const u = res.user;
    document.getElementById("profFullName").value = u.full_name || "";
    document.getElementById("profEmail").value = u.email || "";
    document.getElementById("profPhone").value = u.phone || "";
    document.getElementById("profOccupation").value = u.occupation || "";
    document.getElementById("profIncomeGoal").value = u.monthly_income_goal ?? 0;

    document.getElementById("profileForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        const updated = await apiFetch("/auth/profile", {
          method: "PUT",
          body: {
            full_name: document.getElementById("profFullName").value.trim(),
            phone: document.getElementById("profPhone").value.trim(),
            occupation: document.getElementById("profOccupation").value.trim(),
            monthly_income_goal: document.getElementById("profIncomeGoal").value || 0,
          },
        });
        state.user = updated.user;
        renderAppShell("profile", "My Profile & Security");
        showToast("Profile updated successfully.", "success");
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    document.getElementById("passwordForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const newPass = document.getElementById("newPassword").value;
      const confirmPass = document.getElementById("confirmNewPassword").value;
      if (newPass !== confirmPass) {
        showToast("New passwords do not match.", "error");
        return;
      }
      try {
        await apiFetch("/auth/change-password", {
          method: "PUT",
          body: {
            current_password: document.getElementById("currentPassword").value,
            new_password: newPass,
          },
        });
        e.target.reset();
        showToast("Password changed successfully.", "success");
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  }

  async function initSettingsPage() {
    const res = await requireAuth("settings", "Application Settings");
    const p = res.preferences || state.preferences;

    document.getElementById("prefCurrency").value = p.currency || "INR";
    document.getElementById("prefPayment").value = p.default_payment_method || "UPI";
    document.getElementById("prefTheme").value = p.theme || "light";
    document.getElementById("prefThreshold").value = p.low_confidence_threshold ?? 0.45;
    document.getElementById("prefAutoCat").checked = Boolean(p.auto_categorize_enabled);
    document.getElementById("prefAlert75").checked = Boolean(p.budget_alert_75);
    document.getElementById("prefAlert90").checked = Boolean(p.budget_alert_90);
    document.getElementById("prefAlert100").checked = Boolean(p.budget_alert_100);

    document.getElementById("settingsForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        const updated = await apiFetch("/auth/preferences", {
          method: "PUT",
          body: {
            currency: document.getElementById("prefCurrency").value,
            default_payment_method: document.getElementById("prefPayment").value,
            theme: document.getElementById("prefTheme").value,
            low_confidence_threshold: parseFloat(document.getElementById("prefThreshold").value),
            auto_categorize_enabled: document.getElementById("prefAutoCat").checked,
            budget_alert_75: document.getElementById("prefAlert75").checked,
            budget_alert_90: document.getElementById("prefAlert90").checked,
            budget_alert_100: document.getElementById("prefAlert100").checked,
          },
        });
        state.preferences = updated.preferences;
        applyTheme(updated.preferences.theme);
        showToast("Preferences saved successfully.", "success");
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  }

  window.FinanceApp = {
    state,
    apiFetch,
    requireAuth,
    logout,
    formatCurrency,
    escapeHtml,
    showToast,
  };

  document.addEventListener("DOMContentLoaded", () => {
    const page = document.body.dataset.page;
    if (page === "login") initLoginPage();
    else if (page === "register") initRegisterPage();
    else if (page === "profile") initProfilePage();
    else if (page === "settings") initSettingsPage();
  });
})();
