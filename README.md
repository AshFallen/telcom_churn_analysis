# 📊 Telco Customer Churn Dashboard

## 🔎 Project Overview

This project analyzes customer churn for a telecom company using the **Kaggle Telco Customer Churn dataset**. The goal is to identify drivers of churn, measure financial impact, and provide actionable recommendations to improve retention and revenue stability.

The full pipeline was built with:

* **Python (ETL):** Data cleaning, transformation, and preprocessing.
* **PostgreSQL:** Database for storing cleaned data.
* **Power BI:** Interactive dashboard with KPIs, customer profiling, churn analysis, and insights.

---

## ⚙️ Tech Stack

* **Python:** pandas, numpy, psycopg2 (ETL, cleaning, table creation)
* **PostgreSQL:** database to store cleaned tables
* **Power BI:** visualization, executive dashboards, insights
* **Dataset:** [Kaggle – Telco Customer Churn](https://www.kaggle.com/blastchar/telco-customer-churn)

---

## 🗂️ Project Workflow

1. **Data Extraction & Cleaning (Python)**

   * Removed duplicates, handled missing values, corrected data types.
   * Added new features such as Tenure Groups, Is New Customer, and Total Services.

2. **Database Integration (PostgreSQL + Python)**

   * Created the database schema in PostgreSQL.
   * Used Python to create tables (`fact_customer_churn`, `dim_customer`, `dim_services`, `dim_contract`).
   * Loaded the cleaned dataset from Python into PostgreSQL.

3. **Visualization (Power BI)**
   Dashboard structured into multiple pages:

   * **Summary:** KPIs (Revenue, Customer Count, Churn Rate, Lost Revenue).
   * **Customer Profile:** Who is churning (demographics, household factors).
   * **Services & Contracts:** Why customers churn (contract terms, add-ons, billing).
   * **Revenue Impact:** How much churn costs (lost revenue by service/payment).
   * **Insights & Recommendations:** Actionable strategies split into:

     * *Retention Drivers* (contract terms, tenure, services).
     * *Financial Risks* (payment methods, revenue concentration).

---

## 📈 Key Insights

* **Month-to-Month customers churn the most** → Target them with retention incentives.
* **New customers are at highest risk** → Early onboarding programs can reduce churn.
* **More services = less churn** → Bundling services improves retention.
* **Electronic check users churn more** → Billing method influences loyalty.
* **A few customers drive most revenue loss** → Prioritize high-value customers with dedicated support.

---

## ✅ Recommendations

* Promote **longer-term contracts** through discounts and loyalty programs.
* Improve **onboarding & early engagement** for new customers.
* Bundle add-on services (security, tech support, device protection) to increase stickiness.
* Shift customers away from **electronic checks** to auto-pay or credit card.
* Build a **“churn watchlist”** of high-value customers for proactive retention.

---

## 🖼️ Preview

### Dashboard Screenshots

* **Summary Page**
  ![Summary Page](docs/screenshots/summary.png)

* **Customer Profile**
  ![Customer Profile](docs/screenshots/customer_profile.png)

* **Services & Contracts**
  ![Services Page](docs/screenshots/services.png)

* **Revenue Impact**
  ![Revenue Impact](docs/screenshots/revenue.png)

* **Insights – Retention Drivers**
  ![Retention Drivers](docs/screenshots/retention.png)

* **Insights – Financial Risks**
  ![Financial Risks](docs/screenshots/financial_risk.png)

### Full PDF Export

* [📄 Download Dashboard PDF](docs/telco_churn_dashboard.pdf)

---

## 🚀 How to Run

1. Clone this repository.
2. Run the Python ETL scripts to clean the dataset and load it into PostgreSQL.
3. Open the Power BI `.pbix` file to explore the interactive dashboard.
