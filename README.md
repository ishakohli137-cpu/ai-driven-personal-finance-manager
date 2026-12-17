# AI-Driven Personal Finance Manager

A complete, locally runnable full-stack **BCA Final-Year Academic Project** that helps users track income and expenses, manage monthly budgets, inspect visual analytics, and receive personalized recommendations powered by **three genuine local Scikit-learn Machine Learning models** — with zero external AI APIs or cloud dependencies.

---

## 1. Project Introduction & Problem Statement

Many individuals and students track expenses manually in spreadsheets or notes without clear visibility into where money goes, whether monthly spending is trending upward, or how their overall spending habits compare to healthy savings profiles. Existing commercial apps often rely on paid cloud APIs or external banking integrations.

**AI-Driven Personal Finance Manager (FinSight AI)** solves this locally by combining:
- A clean **HTML5 / CSS3 / Bootstrap 5 / JavaScript / Chart.js** fintech web interface.
- A **Python Flask REST API** backend with secure session authentication and parameterized MySQL queries.
- A **MySQL 8.0** relational database storing user-isolated income, expenses, budgets, forecasts, model metrics, recommendations, and preferences.
- **Three core Scikit-learn Machine Learning models** persisted locally with **Joblib**.

---

## 2. Project Objectives & Features

- **User Authentication & Security**: Registration, login, logout, PBKDF2-SHA256 password hashing (`Werkzeug`), profile updates, password change, user preferences, and strict per-user data isolation.
- **Income & Expense Management**: Full CRUD, search, multi-criteria filtering (date range, category/source, payment method, min/max amount), and sorting.
- **Automatic Expense Categorization (Model 1)**: Live category prediction as you type transaction descriptions, prediction confidence score, low-confidence manual prompt, and correction logging for future retraining.
- **Future Monthly Expense Prediction (Model 2)**: Linear Regression forecasting using actual historical monthly MySQL totals with MAE, MSE, RMSE, R², and explicit insufficient-history safeguards.
- **Spending Behavior Analysis (Model 3)**: K-Means clustering across 9 standardized monthly financial features with data-driven cluster interpretation and centroid comparisons.
- **Budget Management**: Overall monthly and category-wise budgets with utilization bars and threshold notifications at **75%**, **90%**, and **100%**.
- **Financial Analytics**: Daily, weekly, monthly, and yearly breakdowns, highest/lowest/average ticket KPIs, and interactive date/category filters.
- **Personalized Financial Recommendation Engine**: Python rule engine combining MySQL calculations with ML outputs.

> **Scope Compliance**: This project implements **exactly three** core ML algorithms (Random Forest, Linear Regression, K-Means). Anomaly detection / Isolation Forest and external LLM/financial APIs are intentionally excluded.

---

## 3. Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | HTML5, CSS3, Bootstrap 5, Bootstrap Icons, Vanilla JavaScript, Chart.js |
| **Backend** | Python 3.10+, Flask, Flask-CORS, Werkzeug, python-dotenv |
| **Database** | MySQL 8.0, `mysql-connector-python` |
| **Machine Learning** | Scikit-learn, Pandas, NumPy, Joblib |
| **Visualization & Exploration** | Chart.js (web), Matplotlib & Seaborn (Jupyter Notebook) |
| **Testing** | Pytest |

---

## 4. System & Database Architecture

```text
+-------------------------------------------------------------------+
|                     FRONTEND (frontend/)                          |
|  HTML5 + CSS3 + Bootstrap 5 + Vanilla JS + Chart.js               |
|  13 Pages (Landing, Login, Register, Dashboard, Income, Expenses, |
|  Transactions, Budgets, Analytics, ML Insights, Predictions, etc.)|
+---------------------------------+---------------------------------+
                                  | REST API (HTTP + JSON + Cookies)
                                  v
+-------------------------------------------------------------------+
|                   FLASK BACKEND (backend/)                        |
|  routes/ -> controllers/ -> services/ -> models/ -> database/     |
|  - Auth & Session Middleware     - Analytics & KPI Service        |
|  - ML Orchestration Service      - Python Rule Recommendation Eng.|
+-----------------+-------------------------------+-----------------+
                  |                               |
                  v                               v
+---------------------------------+ +-------------------------------+
|      MYSQL DATABASE (database/) | |     LOCAL ML ENGINE (ml/)     |
|  schema.sql (9 Tables):         | |  datasets/ (CSV)              |
|  users, categories, income,     | |  preprocessing/ (Pandas/NumPy)|
|  expenses, budgets, predictions,| |  training/ -> saved_models/   |
|  ml_model_metrics,              | |  evaluation/ & prediction/    |
|  recommendations,               | |  Joblib .joblib artifacts     |
|  user_preferences               | +-------------------------------+
+---------------------------------+
```

### Database Tables (`database/schema.sql`)
1. `users` — Account credentials (`password_hash`), profile info, income goal.
2. `categories` — Pre-seeded expense (10) and income (6) categories.
3. `income` — User income records (`DECIMAL(12,2)`).
4. `expenses` — User expense records plus `predicted_category`, `prediction_confidence`, and `was_corrected`.
5. `budgets` — Monthly overall and category-wise limits.
6. `predictions` — Persisted Linear Regression monthly estimates vs live actuals.
7. `ml_model_metrics` — Evaluation metrics for the three trained ML models.
8. `recommendations` — Rule-engine generated recommendations per user.
9. `user_preferences` — Currency, default payment method, alert toggles, confidence threshold, and theme.

---

## 5. Machine Learning Algorithms Explained (For Academic Viva)

### Model 1: Random Forest Classifier (Supervised Classification)
- **What it does**: Reads an expense description (e.g., `"Swiggy dinner order"`) and amount (`₹450`), and automatically predicts one of 10 categories (`Food`, `Transport`, `Shopping`, `Entertainment`, `Bills`, `Education`, `Healthcare`, `Rent`, `Travel`, `Other`).
- **How it works (Beginner-Friendly)**:
  1. `clean_description()` normalizes text to lowercase and removes noise.
  2. `TfidfVectorizer` converts words/bigrams into numerical importance scores, while `StandardScaler` scales `amount` and `log(1 + amount)`.
  3. A **Random Forest** builds 200 decision trees on different subsets of the data and lets all trees vote on the final category.
  4. The percentage of trees agreeing gives the **prediction confidence**. If confidence is below the user's threshold (default `45%`), the UI asks the user to verify manually. Any manual change is saved (`was_corrected = TRUE`) for retraining.
- **Evaluation Metrics**: Accuracy, Weighted Precision, Recall, and F1-Score (`ml/evaluation/evaluate_classification.py`).

### Model 2: Linear Regression (Supervised Regression)
- **What it does**: Looks at your past monthly expense totals stored in MySQL and predicts next month's expected expenditure as an estimate.
- **How it works (Beginner-Friendly)**:
  1. `aggregate_monthly_expenses()` sums expenses per month chronologically (`month_index = 0, 1, 2, ...`).
  2. **Linear Regression** fits the best straight line `y = mx + c` showing whether monthly spending is increasing, stable, or decreasing.
  3. Plugging in the next month index estimates next month's spending.
  4. If fewer than 3 months of history exist, the system warns the user instead of inventing a fake forecast.
- **Evaluation Metrics**: MAE (Mean Absolute Error), MSE (Mean Squared Error), RMSE (Root Mean Squared Error), and R² (`ml/evaluation/evaluate_regression.py`).

### Model 3: K-Means Clustering (Unsupervised Learning)
- **What it does**: Groups monthly financial behavior into distinct spending profiles (`Low Spending Profile`, `Moderate Spending Profile`, `High Spending Profile`) without needing pre-assigned labels.
- **How it works (Beginner-Friendly)**:
  1. Extracts 9 monthly features: `monthly_income`, `monthly_expenses`, `avg_transaction_amount`, `food_expenditure`, `shopping_expenditure`, `entertainment_expenditure`, `savings_amount`, `savings_percentage`, and `transaction_frequency`.
  2. `StandardScaler` puts all features on a common scale so large rupee amounts do not dominate percentages.
  3. **Elbow Method & Silhouette Score** evaluate `k = 2..6` to pick the cleanest cluster separation.
  4. **Data-Driven Labeling**: Instead of assuming Cluster 0 is always "Low Spending", the training script inspects each cluster's real average expenses and savings rate and labels them dynamically.

---

## 6. Installation & Setup Instructions

### Prerequisites
- **Python 3.10+** (installed with **Add Python to PATH** checked)
- **MySQL Server 8.0** (running locally)
- **Git** (optional)

### Step 1: Open Project Folder
```powershell
cd "c:\Users\Isha Kohli\OneDrive\Desktop\AI Finance Manager"
```

### Step 2: Create Python Virtual Environment & Install Dependencies
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```

### Step 3: Configure Environment Variables
```powershell
Copy-Item .env.example .env
```
Open `.env` and set your MySQL password and a strong `SECRET_KEY`:
```ini
SECRET_KEY=your-strong-random-secret-key
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DATABASE=ai_finance_manager
```

### Step 4: Initialize MySQL Database
Run `database/schema.sql` using MySQL CLI or MySQL Workbench:
```powershell
mysql -u root -p < database\schema.sql
```

### Step 5: Train & Save All Three ML Models (Joblib)
```powershell
python ml\training\train_all.py --sync-db
```
Or train each model individually:
```powershell
python ml\training\train_expense_category.py --sync-db
python ml\training\train_expense_prediction.py --sync-db
python ml\training\train_spending_clusters.py --sync-db
```
To retrain Model 1 later using user-corrected categories stored in MySQL:
```powershell
python ml\training\train_expense_category.py --include-user-corrections --sync-db
```

### Step 6: (Optional) Seed Demo User with 6 Months of Academic Sample Data
```powershell
python backend\database\seed.py
```
Demo login created by `seed.py`:
- **Email**: `demo@finmanager.local`
- **Password**: `DemoUser@123`

---

## 7. Running the Application

### Option A: Run Backend + Frontend Together via Flask (Recommended)
```powershell
python backend\app.py
```
Open your browser to: `http://127.0.0.1:5000`

### Option B: Run Frontend Separately (VS Code Live Server / Static HTTP Server)
1. Start Flask backend:
   ```powershell
   python backend\app.py
   ```
2. In a second terminal, serve `frontend/` on port `5500`:
   ```powershell
   cd frontend
   python -m http.server 5500
   ```
3. Open `http://127.0.0.1:5500/index.html` (same `127.0.0.1` hostname ensures session cookies work seamlessly with `http://127.0.0.1:5000/api`).

---

## 8. Running Tests

```powershell
pytest -v
```
- `tests/test_ml_models.py` tests Random Forest training/inference, Linear Regression training/forecasting/insufficient-history guard, and K-Means clustering.
- `tests/test_api_and_services.py` tests Flask health check, protected route auth guards, registration/login/logout, user isolation, Income CRUD, Expense CRUD + ML categorization, Budget CRUD + 90% alert, dashboard calculations, and recommendations.

---

## 9. Troubleshooting

- **`python` opens Microsoft Store or fails to run**: Install Python 3.10+ from python.org and ensure **Add python.exe to PATH** is selected during installation, then restart your terminal.
- **MySQL connection refused / Access denied**: Confirm the MySQL80 Windows service is running and `MYSQL_USER` / `MYSQL_PASSWORD` in `.env` match your MySQL credentials.
- **ML prediction returns "Model not found"**: Run `python ml\training\train_all.py` to generate `.joblib` files inside `ml/saved_models/`.
- **Session not persisting between separate frontend & backend servers**: Access both using `127.0.0.1` (e.g., `http://127.0.0.1:5500` talking to `http://127.0.0.1:5000/api`) or open `http://127.0.0.1:5000` directly.
