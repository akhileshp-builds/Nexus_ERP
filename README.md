# Nexus ERP

A simple, modular accounting Enterprise Resource Planning (ERP) application built with **React**, **Python (Django)**, and **PostgreSQL**.

Designed primarily as a collaborative team project to practice real-world Git workflows, full-stack architecture, and end-to-end API integration between a modern frontend and a relational database.

---

## 🎯 Project Purpose & Learning Goals

- **Team Collaboration:** Practicing branching strategies, pull requests, code reviews, and task division across frontend and backend teams.
- **Full-Stack Workflow:** Connecting a React SPA (Single Page Application) to a Django REST backend.
- **Database Design:** Structuring relational accounting schemas, handling transactions, and managing queries in PostgreSQL.

---

## ✨ Core Modules

- **Company & Master Setup:** Manage company profiles, chart of accounts, customers, suppliers, and inventory items.
- **Transactions:** Record sales invoices, purchase bills, receipts, and payments.
- **Financial Reports:** Generate basic Profit & Loss statements, Balance Sheets, and Ledger summaries.
- **User & Role Management:** Basic authentication and access control for team members.

---

## 🛠️ Tech Stack

- **Frontend:** React.js, JavaScript (ES6+), HTML5, CSS3
- **Backend:** Python, Django, Django REST Framework (DRF)
- **Database:** PostgreSQL
- **Version Control:** Git & GitHub

---

## 📂 Project Structure

```text
Nexus_ERP/
├── backend/                # Django project & REST API apps
│   ├── core/               # Main project settings & URLs
│   ├── accounts/           # Accounting & ledger modules
│   └── manage.py
├── frontend/               # React application
│   ├── public/
│   ├── src/
│   │   ├── components/     # Reusable UI components
│   │   ├── pages/          # Module views (Sales, Purchase, Reports)
│   │   └── services/       # Axios/Fetch API calls
│   └── package.json
└── README.md
```
