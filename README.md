# Stock-Updation

A Flask-based stock management system for **Sri Basaveshwara Rice Traders**. It helps manage rice brands, bag inventory, pricing, sales, payment methods, selling history, and daily sales reports.

## Features

- Add, update, search, and delete rice brands
- Track the number and weight of available bags
- Update brand prices with password protection
- Record sales by cash or PhonePe
- View brand-wise selling history
- View protected daily sales reports
- Password recovery using registered mobile numbers and OTP

## Technology Stack

- Python and Flask
- MySQL
- HTML and Jinja2 templates
- CSS
- JavaScript

## Project Structure

```text
Stock-Updation/
└── Sri_Basaveshwara_Rice_Traders/
    ├── app.py
    ├── static/
    │   └── style.css
    └── templates/
        ├── index.html
        ├── add_stock.html
        ├── sales.html
        └── stock.html
```

## Prerequisites

- Python 3.8 or newer
- MySQL Server
- `pip`

## Installation

1. Clone the repository:

```bash
git clone https://github.com/MokshithRamesh/Stock-Updation.git
cd Stock-Updation/Sri_Basaveshwara_Rice_Traders
```

2. Install the required Python packages:

```bash
pip install flask mysql-connector-python
```

## MySQL Setup

The application currently connects to MySQL with these settings:

```text
Host: localhost
User: root
Password: root
Database: rice_shop_db
```

Create the database and update the connection credentials in `app.py` if needed:

```python
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="root",
    database="rice_shop_db"
)
```

Create the required database tables, including:

- `brands`
- `brand_stock`
- `sales`
- `selling_history`
- `password_settings`
- `security_settings`

> Important: Do not commit real database passwords or credentials to the repository. For deployments, replace hardcoded credentials with environment variables.

## Running the Application

From the project directory, run:

```bash
python app.py
```

Open the local server in your browser:

```text
http://127.0.0.1:5000
```

## Security Notes

The application includes password-protected sections for website access, price changes, selling history, and daily sales. Before production use:

- Store passwords using secure hashing
- Remove hardcoded credentials
- Do not expose OTP values in API responses
- Use HTTPS and environment variables
- Validate and sanitize all user input

## License

No license is currently specified for this project.
