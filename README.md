<p align="center">
  <img
    src="./assets/Thumbnail%20Size%20Guide%20YouTube%20Thumbnail%20in%20Blue%20White%20Neo%20Digital%20Style.png"
    width="100%"
    alt="Flowy — Everything in place. Everything in flow."
  >
</p>
### A workspace for keeping small-business operations connected.

Flowy is a small-business operations platform built to bring everyday business activities into one place. It connects customers, products, materials, orders, production and expenses through a single workspace.

---

## What it does

- **Business workspaces** — Registration, login and business-specific records.
- **Customer management** — Maintain customer information.
- **Product management** — Organise products and selling prices.
- **Inventory tracking** — Record materials, purchases and stock adjustments.
- **Order management** — Track orders and their status.
- **Production tracking** — Connect orders with production tasks.
- **Material recipes** — Define the materials associated with each product.
- **Dashboard alerts** — Identify low stock and overdue orders.
- **Operational analytics** — View basic business activity summaries.

## Built with

| Technology | Purpose |
|---|---|
| Python | Application logic |
| Flask | Web framework |
| SQLAlchemy | Database ORM |
| SQLite | Local database |
| HTML / CSS | Interface |


## AI Disclosure

AI tools were used as development aids during the creation of Flowy, supporting parts of the development and refinement process.

- AI assistance was used to support coding, debugging, and improving the user interface.
- Project architecture, feature decisions, and implementation were reviewed and integrated by the developer.
- Flowy's functionality is designed to support small-business operations and management.

AI-assisted development does not replace developer review, testing, or responsibility for the final implementation.

## Getting started

### Requirements
- Python 3.10+
- Internet connection for initial dependency installation

### Installation

**Windows (PowerShell)**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000` in your browser and register your business workspace.

## Project structure

```text
flowy/
├── app.py
├── requirements.txt
├── style.css
├── analytics.html
└── templates/
    ├── base.html
    ├── dashboard.html
    ├── customers.html
    ├── products.html
    ├── inventory.html
    ├── orders.html
    ├── production.html
    ├── expenses.html
    └── ...
```

## Implementation notes

- SQLite database is created automatically at `instance/flowy.db`.
- Business records are scoped to the signed-in user's workspace.
- Passwords are hashed.
- CSRF protection is included for POST forms.
- Product recipes currently store configuration information; stock is not automatically reserved or consumed when orders are created.
- Analytics are operational summaries, not accounting or tax statements.

## Current limitations

This is an early runnable version intended for local development.

Features not yet included:
- Product and order editing
- Multi-item order entry
- Data exports
- Staff roles and permissions
- Automated stock reservation

Before public deployment, additional security, privacy, database, backup and hosting work is required.


