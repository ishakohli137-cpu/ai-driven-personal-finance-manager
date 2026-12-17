-- ============================================================================
-- AI-DRIVEN PERSONAL FINANCE MANAGER
-- MySQL 8.0 Database Schema
-- ============================================================================

CREATE DATABASE IF NOT EXISTS ai_finance_manager
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE ai_finance_manager;

-- ----------------------------------------------------------------------------
-- 1. USERS TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(190) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    phone VARCHAR(20) NULL,
    occupation VARCHAR(100) NULL,
    monthly_income_goal DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_users_email (email)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 2. CATEGORIES TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS categories (
    category_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    type ENUM('expense', 'income') NOT NULL DEFAULT 'expense',
    description VARCHAR(255) NULL,
    color_hex VARCHAR(7) NOT NULL DEFAULT '#64748b',
    is_system BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_category_name_type (name, type),
    INDEX idx_categories_type (type)
) ENGINE=InnoDB;

-- Pre-seed supported expense categories (10 categories)
INSERT IGNORE INTO categories (name, type, description, color_hex, is_system) VALUES
('Food', 'expense', 'Groceries, dining out, cafes, and food delivery', '#10b981', TRUE),
('Transport', 'expense', 'Fuel, cab rides, metro, bus, and auto fares', '#3b82f6', TRUE),
('Shopping', 'expense', 'Clothing, electronics, online marketplaces, and retail', '#8b5cf6', TRUE),
('Entertainment', 'expense', 'Movies, streaming, gaming, and events', '#ec4899', TRUE),
('Bills', 'expense', 'Electricity, water, internet, mobile recharge, and utilities', '#f59e0b', TRUE),
('Education', 'expense', 'Tuition fees, books, courses, and stationery', '#06b6d4', TRUE),
('Healthcare', 'expense', 'Pharmacy, doctor visits, diagnostics, and medical bills', '#ef4444', TRUE),
('Rent', 'expense', 'House rent, hostel fees, and maintenance charges', '#6366f1', TRUE),
('Travel', 'expense', 'Flights, trains, hotels, and vacation expenses', '#14b8a6', TRUE),
('Other', 'expense', 'Miscellaneous personal expenses', '#64748b', TRUE);

-- Pre-seed supported income categories (6 sources)
INSERT IGNORE INTO categories (name, type, description, color_hex, is_system) VALUES
('Salary', 'income', 'Monthly salary and regular payroll income', '#16a34a', TRUE),
('Freelancing', 'income', 'Client projects, consulting, and gig work', '#0ea5e9', TRUE),
('Business', 'income', 'Business revenue and trade profits', '#7c3aed', TRUE),
('Scholarship', 'income', 'Academic scholarships, stipends, and grants', '#0891b2', TRUE),
('Investments', 'income', 'Dividends, interest, and capital gains', '#d97706', TRUE),
('Other', 'income', 'Gifts, refunds, and miscellaneous income', '#64748b', TRUE);

-- ----------------------------------------------------------------------------
-- 3. INCOME TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS income (
    income_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    source ENUM('Salary', 'Freelancing', 'Business', 'Scholarship', 'Investments', 'Other') NOT NULL,
    amount DECIMAL(12, 2) NOT NULL,
    transaction_date DATE NOT NULL,
    description VARCHAR(255) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_income_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_income_user_date (user_id, transaction_date),
    INDEX idx_income_user_source (user_id, source)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 4. EXPENSES TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS expenses (
    expense_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    description VARCHAR(255) NOT NULL,
    amount DECIMAL(12, 2) NOT NULL,
    transaction_date DATE NOT NULL,
    category ENUM('Food', 'Transport', 'Shopping', 'Entertainment', 'Bills', 'Education', 'Healthcare', 'Rent', 'Travel', 'Other') NOT NULL DEFAULT 'Other',
    predicted_category VARCHAR(50) NULL,
    prediction_confidence DECIMAL(5, 4) NULL,
    was_corrected BOOLEAN NOT NULL DEFAULT FALSE,
    payment_method ENUM('UPI', 'Credit Card', 'Debit Card', 'Cash', 'Net Banking', 'Wallet', 'Other') NOT NULL DEFAULT 'UPI',
    notes TEXT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_expenses_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_expenses_user_date (user_id, transaction_date),
    INDEX idx_expenses_user_category (user_id, category),
    INDEX idx_expenses_corrected (user_id, was_corrected)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 5. BUDGETS TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS budgets (
    budget_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    category VARCHAR(50) NOT NULL DEFAULT 'Overall',
    budget_month CHAR(7) NOT NULL,
    amount_limit DECIMAL(12, 2) NOT NULL,
    notes VARCHAR(255) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_budgets_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    UNIQUE KEY uq_user_category_month (user_id, category, budget_month),
    INDEX idx_budgets_user_month (user_id, budget_month)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 6. PREDICTIONS TABLE (Linear Regression Monthly Forecasts)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS predictions (
    prediction_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    target_month CHAR(7) NOT NULL,
    predicted_amount DECIMAL(12, 2) NOT NULL,
    actual_amount DECIMAL(12, 2) NULL,
    model_name VARCHAR(100) NOT NULL DEFAULT 'LinearRegression',
    months_used INT NOT NULL DEFAULT 0,
    r2_score DECIMAL(8, 4) NULL,
    mae_value DECIMAL(12, 2) NULL,
    rmse_value DECIMAL(12, 2) NULL,
    is_estimate BOOLEAN NOT NULL DEFAULT TRUE,
    notes VARCHAR(255) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_predictions_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    UNIQUE KEY uq_user_target_month (user_id, target_month),
    INDEX idx_predictions_user_month (user_id, target_month)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 7. ML MODEL METRICS TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ml_model_metrics (
    metric_id INT AUTO_INCREMENT PRIMARY KEY,
    model_name VARCHAR(100) NOT NULL UNIQUE,
    model_type VARCHAR(80) NOT NULL,
    metrics_json JSON NOT NULL,
    dataset_size INT NOT NULL DEFAULT 0,
    model_path VARCHAR(255) NOT NULL,
    trained_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 8. RECOMMENDATIONS TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS recommendations (
    recommendation_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    category VARCHAR(50) NOT NULL,
    severity ENUM('info', 'warning', 'success', 'alert') NOT NULL DEFAULT 'info',
    title VARCHAR(150) NOT NULL,
    message TEXT NOT NULL,
    metric_value VARCHAR(100) NULL,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_recommendations_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_recommendations_user (user_id, created_at)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 9. USER PREFERENCES TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS user_preferences (
    preference_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    currency VARCHAR(10) NOT NULL DEFAULT 'INR',
    currency_symbol VARCHAR(8) NOT NULL DEFAULT '₹',
    default_payment_method ENUM('UPI', 'Credit Card', 'Debit Card', 'Cash', 'Net Banking', 'Wallet', 'Other') NOT NULL DEFAULT 'UPI',
    budget_alert_75 BOOLEAN NOT NULL DEFAULT TRUE,
    budget_alert_90 BOOLEAN NOT NULL DEFAULT TRUE,
    budget_alert_100 BOOLEAN NOT NULL DEFAULT TRUE,
    auto_categorize_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    low_confidence_threshold DECIMAL(4, 2) NOT NULL DEFAULT 0.45,
    theme VARCHAR(20) NOT NULL DEFAULT 'light',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_preferences_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB;
