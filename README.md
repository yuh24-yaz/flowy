# Flowy — runnable first version

Flowy is a small-business operations workspace built with Flask, SQLAlchemy and SQLite.

## Included
- Business workspace registration and login
- Tenant-scoped customer, product, material, order, production, payment and expense records
- Order status workflow and linked production tasks
- Material stock purchases and adjustments
- Per-product material recipes
- Dashboard alerts for low stock and overdue orders
- Basic operational analytics

## Requirements
- Python 3.10 or newer
- Internet connection for the first dependency installation

## Run on Windows (PowerShell)
1. Extract `Flowy.zip`.
2. Open the extracted `flowy` folder in VS Code.
3. Open Terminal → New Terminal.
4. Create a virtual environment:

   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

5. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

6. Start the app:

   ```powershell
   python app.py
   ```

7. Open `http://127.0.0.1:5000` in your browser and create your workspace.

## Run on macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```
Then open `http://127.0.0.1:5000`.

## First-use setup
1. Register your business workspace.
2. Add customers.
3. Add products and selling prices.
4. Add materials and opening stock.
5. Add recipe lines for products.
6. Create orders, record payments and update production.

## Important implementation notes
- The local database is created automatically as `instance/flowy.db`.
- Each account belongs to a business workspace. Queries for business records are scoped to the signed-in user's business.
- The app includes CSRF protection on POST forms and password hashing.
- This is a local-development MVP, not a production deployment. Before public hosting, configure a strong random `SECRET_KEY`, use PostgreSQL, enable HTTPS, add backups, logging, rate limiting, email verification/password reset, and review security and privacy requirements.
- Stock recipes are currently configuration records: order creation does not automatically reserve or consume stock. This is intentionally not automated until a reservation/consumption policy is chosen and tested. Analytics are operational summaries, not accounting or tax statements.
- Product/order editing, multi-item order entry, exports, role-based staff permissions and automated stock reservation are not included in this first runnable version.
