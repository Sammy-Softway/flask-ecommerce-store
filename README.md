# DevGear — Full-Stack Flask eCommerce Store

A modular eCommerce web application for developer desk setup gear built with **Python, Flask, SQLAlchemy 2.0, and Stripe Checkout**.

## Key Features & Engineering Highlights
* **Modular Application Factory & Blueprints:** Organized into isolated `auth`, `shop`, and `checkout` blueprints with centralized environment-based configuration (`config.py`).
* **Role-Based Access Control (RBAC):** Custom `@admin_required` decorator and `Flask-Login` session management separating customer shopping flows from admin catalog CRUD operations.
* **Financial & Inventory Integrity:**
  * Stores all monetary amounts as integer cents (`price_cents`, `unit_price_cents`) to eliminate floating-point rounding errors and match Stripe's API natively.
  * Captures immutable price snapshots in `OrderItem` records at checkout so future catalog price changes never alter historical receipts.
  * Enforces server-side stock validation and idempotent order fulfillment on Stripe payment verification.
* **Security First:** CSRF protection across all WTForms and state-changing POST endpoints (`Flask-WTF`), `scrypt` password hashing (`Werkzeug`), IDOR ownership checks on cart actions, and custom `403`/`404`/`500` error handlers.
* **Custom Developer CLI Commands:** Includes `make-admin` and idempotent `seed-products` commands for rapid environment setup.

## Project Structure
```text
flask-ecommerce-store/
├── app/
│   ├── __init__.py          # Application factory, error handlers, & CLI commands
│   ├── models.py            # SQLAlchemy 2.0 relational models
│   ├── forms.py             # Flask-WTF form definitions & validators
│   ├── auth/                # Authentication routes & @admin_required decorator
│   ├── shop/                # Catalog, admin CRUD, & shopping cart routes
│   ├── checkout/            # Stripe Checkout session creation & order history
│   └── templates/           # Jinja2 templates & Bootstrap 5 UI
├── config.py                # Environment configuration loader
├── requirements.txt         # Pinned dependencies
└── run.py                   # Application entry point
```

## Local Setup & Installation

1. **Clone the repository and create a virtual environment:**
   ```bash
   git clone https://github.com/Sammy-Softway/flask-ecommerce-store.git
   cd flask-ecommerce-store
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables:**
   Copy `.env.example` to `.env` and add your keys:
   ```env
   FLASK_DEBUG=True
   FLASK_SECRET_KEY=your-random-secret-key
   STRIPE_SECRET_KEY=sk_test_your_stripe_test_key
   ```

4. **Seed sample products and run the server:**
   ```bash
   flask --app run seed-products
   python run.py
   ```

5. **Promote a registered user to admin:**
   Register an account in the browser, then run:
   ```bash
   flask --app run make-admin your_email@example.com
   ```

## Project Reflection

### 1. What was easy?
Setting up the initial project workspace, defining the WTForms validation classes, and building out the Jinja templates once the backend routes were clear. Having worked with Flask forms and Jinja syntax before, wiring up the user registration, login flows, and dynamic navbar states felt familiar and straightforward once the data models were in place.

### 2. What was hard?
Transitioning from single-file scripts to a modular Application Factory pattern with Flask Blueprints was challenging at first because it felt like a lot of upfront wiring before seeing anything render in the browser. Reading the Stripe Checkout documentation and translating it into a secure, real-world checkout flow—especially handling database sessions with `flush()`, building line items dynamically from the cart, and verifying payment status server-side before deducting stock—also took real effort to wrap my head around.

### 3. How I might improve for the next project? / What I would do differently?
Next time, I would write automated unit and integration tests using `pytest` right alongside each feature instead of relying only on manual browser testing for edge cases like stock limits, unauthorized route access, and duplicate order prevention. I would also look into adding Stripe webhooks so order fulfillment happens reliably even if a customer closes their browser right after paying, and swapping full-page cart reloads for lightweight fetch/AJAX requests for a smoother user experience.

### 4. What was my biggest learning from this project?
My biggest takeaway is how much architectural planning and best practices matter before writing route logic. Designing a normalized relational schema up front—like storing prices in integer cents and separating temporary cart items from permanent order snapshots—made every downstream feature cleaner and safer. I also learned how to break down unfamiliar API documentation into inputs, database mappings, and error handling rather than trying to read everything at once.
