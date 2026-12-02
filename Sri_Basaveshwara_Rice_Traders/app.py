from flask import Flask, render_template, request, redirect, jsonify
import mysql.connector
import random

app = Flask(__name__)


# ==========================================================
# PASSWORDS
# ==========================================================

HISTORY_PASSWORD = "ramesh@123"
PRICE_PASSWORD = "ramesh@123"
WEBSITE_PASSWORD = "ramesh@123"


# ==========================================================
# DATABASE CONNECTION
# ==========================================================

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="root",
    database="rice_shop_db"
)


# ==========================================================
# PASSWORD SETTINGS STORAGE
# ==========================================================

def initialize_password_settings():
    global WEBSITE_PASSWORD, PRICE_PASSWORD, HISTORY_PASSWORD

    cursor = db.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS password_settings (
            id INT PRIMARY KEY,
            website_password VARCHAR(255) NOT NULL,
            price_password VARCHAR(255) NOT NULL,
            history_password VARCHAR(255) NOT NULL DEFAULT 'ramesh@123'
        )
        """
    )

    # Safely upgrade an existing password_settings table.
    cursor.execute(
        """
        SELECT COUNT(*)
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE()
          AND TABLE_NAME = 'password_settings'
          AND COLUMN_NAME = 'history_password'
        """
    )
    if cursor.fetchone()[0] == 0:
        cursor.execute(
            "ALTER TABLE password_settings "
            "ADD COLUMN history_password VARCHAR(255) NOT NULL DEFAULT 'ramesh@123'"
        )

    cursor.execute(
        """
        INSERT IGNORE INTO password_settings
        (id, website_password, price_password, history_password)
        VALUES (1, %s, %s, %s)
        """,
        (WEBSITE_PASSWORD, PRICE_PASSWORD, HISTORY_PASSWORD)
    )

    db.commit()

    cursor.execute(
        """
        SELECT website_password, price_password, history_password
        FROM password_settings
        WHERE id = 1
        """
    )

    settings = cursor.fetchone()
    if settings:
        WEBSITE_PASSWORD = settings[0]
        PRICE_PASSWORD = settings[1]
        HISTORY_PASSWORD = settings[2]

    cursor.close()


initialize_password_settings()


# ==========================================================
# HOME / ADD BRAND
# ==========================================================

@app.route("/", methods=["GET", "POST"])
def home():

    if request.method == "POST":

        brand_name = request.form["brand_name"].strip()
        price_text = request.form.get("price", "").strip()

        # Check empty brand name
        if not brand_name:
            return """
            <script>
                alert("Please enter a brand name.");
                window.location.href = "/";
            </script>
            """

        try:
            price = float(price_text)
            if price < 0:
                raise ValueError
        except (ValueError, TypeError):
            return """
            <script>
                alert("Please enter a valid price.");
                window.location.href = "/";
            </script>
            """

        cursor = db.cursor()

        # ==================================================
        # CHECK WHETHER BRAND ALREADY EXISTS
        # ==================================================

        cursor.execute(
            """
            SELECT id
            FROM brands
            WHERE LOWER(TRIM(brand_name)) = LOWER(TRIM(%s))
            """,
            (brand_name,)
        )

        existing_brand = cursor.fetchone()

        if existing_brand:

            cursor.close()

            return """
            <script>
                alert("Brand already exists!");
                window.location.href = "/";
            </script>
            """

        # ==================================================
        # ADD NEW BRAND
        # ==================================================

        cursor.execute(
            """
            INSERT INTO brands
            (
                brand_name,
                price
            )
            VALUES (%s, %s)
            """,
            (brand_name, price)
        )

        db.commit()
        cursor.close()

        return redirect("/")


    # ======================================================
    # DISPLAY ALL BRANDS
    # ======================================================

    cursor = db.cursor()

    cursor.execute(
        """
        SELECT
            b.id,
            b.brand_name,
            b.price,
            COALESCE(bs.number_of_bags, 0),
            COALESCE(bs.weight_per_bag, 0)
        FROM brands b
        LEFT JOIN brand_stock bs
            ON b.id = bs.brand_id
        ORDER BY b.id
        """
    )

    brands = cursor.fetchall()

    cursor.close()

    return render_template(
        "index.html",
        brands=brands
    )


# ==========================================================
# VERIFY WEBSITE PASSWORD
# ==========================================================

@app.route("/verify-website-password", methods=["POST"])
def verify_website_password():

    data = request.get_json()

    if not data:
        return jsonify({
            "success": False,
            "message": "Invalid request."
        })

    password = data.get("password", "")

    if password == WEBSITE_PASSWORD:

        return jsonify({
            "success": True
        })

    return jsonify({
        "success": False,
        "message": "Incorrect password."
    })


# ==========================================================
# FORGOT WEBSITE PASSWORD
# ==========================================================

@app.route("/forgot-website-password", methods=["POST"])
def forgot_website_password():

    data = request.get_json()

    if not data:
        return jsonify({
            "success": False,
            "message": "Invalid request."
        })

    mobile_number = data.get("mobile_number", "").strip()

    if not mobile_number:
        return jsonify({
            "success": False,
            "message": "Please enter mobile number."
        })

    cursor = db.cursor()

    cursor.execute(
        """
        SELECT id
        FROM security_settings
        WHERE mobile_number = %s
        LIMIT 1
        """,
        (mobile_number,)
    )

    result = cursor.fetchone()

    if not result:

        cursor.close()

        return jsonify({
            "success": False,
            "message": "Mobile number not registered."
        })

    otp = str(random.randint(100000, 999999))

    cursor.execute(
        """
        UPDATE security_settings
        SET otp = %s, otp_verified = 0
        WHERE id = %s
        """,
        (otp, result[0])
    )

    db.commit()
    cursor.close()

    return jsonify({
        "success": True,
        "message": "OTP generated successfully.",
        "otp": otp
    })


# ==========================================================
# VERIFY WEBSITE OTP
# ==========================================================

@app.route("/verify-website-otp", methods=["POST"])
def verify_website_otp():

    data = request.get_json()

    if not data:
        return jsonify({
            "success": False,
            "message": "Invalid request."
        })

    mobile_number = data.get("mobile_number", "").strip()
    otp = data.get("otp", "").strip()

    cursor = db.cursor()

    cursor.execute(
        """
        SELECT id
        FROM security_settings
        WHERE mobile_number = %s
        AND otp = %s
        LIMIT 1
        """,
        (mobile_number, otp)
    )

    result = cursor.fetchone()

    if not result:

        cursor.close()

        return jsonify({
            "success": False,
            "message": "Incorrect OTP."
        })

    cursor.execute(
        """
        UPDATE security_settings
        SET otp_verified = 1
        WHERE id = %s
        """,
        (result[0],)
    )

    db.commit()
    cursor.close()

    return jsonify({
        "success": True,
        "message": "OTP verified successfully."
    })


# ==========================================================
# RESET WEBSITE PASSWORD
# ==========================================================

@app.route("/reset-website-password", methods=["POST"])
def reset_website_password():

    data = request.get_json()

    if not data:
        return jsonify({
            "success": False,
            "message": "Invalid request."
        })

    mobile_number = data.get("mobile_number", "").strip()
    new_password = data.get("new_password", "").strip()

    if len(new_password) < 4:
        return jsonify({
            "success": False,
            "message": "Password must contain at least 4 characters."
        })

    cursor = db.cursor()

    cursor.execute(
        """
        SELECT id
        FROM security_settings
        WHERE mobile_number = %s
        AND otp_verified = 1
        LIMIT 1
        """,
        (mobile_number,)
    )

    result = cursor.fetchone()

    if not result:

        cursor.close()

        return jsonify({
            "success": False,
            "message": "Please verify OTP first."
        })

    global WEBSITE_PASSWORD

    WEBSITE_PASSWORD = new_password

    cursor.execute(
        """
        UPDATE password_settings
        SET website_password = %s
        WHERE id = 1
        """,
        (new_password,)
    )

    cursor.execute(
        """
        UPDATE security_settings
        SET otp = NULL, otp_verified = 0
        WHERE id = %s
        """,
        (result[0],)
    )

    db.commit()
    cursor.close()

    return jsonify({
        "success": True,
        "message": "Website Password changed successfully."
    })


# ==========================================================
# VERIFY PRICE PASSWORD
# ==========================================================

@app.route("/verify-price-password", methods=["POST"])
def verify_price_password():

    data = request.get_json()

    if not data:
        return jsonify({
            "success": False,
            "message": "Invalid request."
        })

    password = data.get("password", "")

    if password == PRICE_PASSWORD:

        return jsonify({
            "success": True
        })

    return jsonify({
        "success": False,
        "message": "Incorrect price password."
    })


# ==========================================================
# FORGOT PRICE PASSWORD
# ==========================================================

@app.route("/forgot-price-password", methods=["POST"])
def forgot_price_password():

    data = request.get_json()

    if not data:
        return jsonify({
            "success": False,
            "message": "Invalid request."
        })

    mobile_number = data.get("mobile_number", "").strip()

    if not mobile_number:
        return jsonify({
            "success": False,
            "message": "Please enter mobile number."
        })

    cursor = db.cursor()

    cursor.execute(
        """
        SELECT id
        FROM security_settings
        WHERE mobile_number = %s
        LIMIT 1
        """,
        (mobile_number,)
    )

    result = cursor.fetchone()

    if not result:

        cursor.close()

        return jsonify({
            "success": False,
            "message": "Mobile number not registered."
        })

    otp = str(random.randint(100000, 999999))

    cursor.execute(
        """
        UPDATE security_settings
        SET otp = %s, otp_verified = 0
        WHERE id = %s
        """,
        (otp, result[0])
    )

    db.commit()
    cursor.close()

    return jsonify({
        "success": True,
        "message": "OTP generated successfully.",
        "otp": otp
    })


# ==========================================================
# VERIFY PRICE OTP
# ==========================================================

@app.route("/verify-price-otp", methods=["POST"])
def verify_price_otp():

    data = request.get_json()

    if not data:
        return jsonify({
            "success": False,
            "message": "Invalid request."
        })

    mobile_number = data.get("mobile_number", "").strip()
    otp = data.get("otp", "").strip()

    cursor = db.cursor()

    cursor.execute(
        """
        SELECT id
        FROM security_settings
        WHERE mobile_number = %s
        AND otp = %s
        LIMIT 1
        """,
        (mobile_number, otp)
    )

    result = cursor.fetchone()

    if not result:

        cursor.close()

        return jsonify({
            "success": False,
            "message": "Incorrect OTP."
        })

    cursor.execute(
        """
        UPDATE security_settings
        SET otp_verified = 1
        WHERE id = %s
        """,
        (result[0],)
    )

    db.commit()
    cursor.close()

    return jsonify({
        "success": True,
        "message": "OTP verified successfully."
    })


# ==========================================================
# RESET PRICE PASSWORD
# ==========================================================

@app.route("/reset-price-password", methods=["POST"])
def reset_price_password():

    data = request.get_json()

    if not data:
        return jsonify({
            "success": False,
            "message": "Invalid request."
        })

    mobile_number = data.get("mobile_number", "").strip()
    new_password = data.get("new_password", "").strip()

    if len(new_password) < 4:
        return jsonify({
            "success": False,
            "message": "Password must contain at least 4 characters."
        })

    cursor = db.cursor()

    cursor.execute(
        """
        SELECT id
        FROM security_settings
        WHERE mobile_number = %s
        AND otp_verified = 1
        LIMIT 1
        """,
        (mobile_number,)
    )

    result = cursor.fetchone()

    if not result:

        cursor.close()

        return jsonify({
            "success": False,
            "message": "Please verify OTP first."
        })

    global PRICE_PASSWORD

    PRICE_PASSWORD = new_password

    cursor.execute(
        """
        UPDATE password_settings
        SET price_password = %s
        WHERE id = 1
        """,
        (new_password,)
    )

    cursor.execute(
        """
        UPDATE security_settings
        SET otp = NULL, otp_verified = 0
        WHERE id = %s
        """,
        (result[0],)
    )

    db.commit()
    cursor.close()

    return jsonify({
        "success": True,
        "message": "Price Password changed successfully."
    })


# ==========================================================
# ==========================================================
# FORGOT / VERIFY / RESET SELLING HISTORY PASSWORD
# (Also used by the Daily Sales password recovery panel.)
# ==========================================================

@app.route("/forgot-history-password", methods=["POST"])
def forgot_history_password():
    data = request.get_json() or {}
    mobile_number = data.get("mobile_number", "").strip()
    if not mobile_number:
        return jsonify({"success": False, "message": "Please enter mobile number."})

    cursor = db.cursor()
    cursor.execute(
        "SELECT id FROM security_settings WHERE mobile_number = %s LIMIT 1",
        (mobile_number,)
    )
    result = cursor.fetchone()
    if not result:
        cursor.close()
        return jsonify({"success": False, "message": "Mobile number not registered."})

    otp = str(random.randint(100000, 999999))
    cursor.execute(
        "UPDATE security_settings SET otp = %s, otp_verified = 0 WHERE id = %s",
        (otp, result[0])
    )
    db.commit()
    cursor.close()
    return jsonify({
        "success": True,
        "message": "OTP generated successfully.",
        "otp": otp
    })


@app.route("/verify-history-otp", methods=["POST"])
def verify_history_otp():
    data = request.get_json() or {}
    mobile_number = data.get("mobile_number", "").strip()
    otp = data.get("otp", "").strip()

    cursor = db.cursor()
    cursor.execute(
        """
        SELECT id FROM security_settings
        WHERE mobile_number = %s AND otp = %s
        LIMIT 1
        """,
        (mobile_number, otp)
    )
    result = cursor.fetchone()
    if not result:
        cursor.close()
        return jsonify({"success": False, "message": "Incorrect OTP."})

    cursor.execute(
        "UPDATE security_settings SET otp_verified = 1 WHERE id = %s",
        (result[0],)
    )
    db.commit()
    cursor.close()
    return jsonify({"success": True, "message": "OTP verified successfully."})


@app.route("/reset-history-password", methods=["POST"])
def reset_history_password():
    global HISTORY_PASSWORD
    data = request.get_json() or {}
    mobile_number = data.get("mobile_number", "").strip()
    new_password = data.get("new_password", "").strip()

    if len(new_password) < 4:
        return jsonify({
            "success": False,
            "message": "Password must contain at least 4 characters."
        })

    cursor = db.cursor()
    cursor.execute(
        """
        SELECT id FROM security_settings
        WHERE mobile_number = %s AND otp_verified = 1
        LIMIT 1
        """,
        (mobile_number,)
    )
    result = cursor.fetchone()
    if not result:
        cursor.close()
        return jsonify({"success": False, "message": "Please verify OTP first."})

    cursor.execute(
        "UPDATE password_settings SET history_password = %s WHERE id = 1",
        (new_password,)
    )
    cursor.execute(
        "UPDATE security_settings SET otp = NULL, otp_verified = 0 WHERE id = %s",
        (result[0],)
    )
    db.commit()
    cursor.close()

    HISTORY_PASSWORD = new_password
    return jsonify({
        "success": True,
        "message": "Selling History / Daily Sales password changed successfully."
    })


# UPDATE PRICE
# ==========================================================

@app.route("/update-price/<int:brand_id>", methods=["POST"])
def update_price(brand_id):

    price = request.form["price"]

    cursor = db.cursor()

    cursor.execute(
        """
        UPDATE brands
        SET price = %s
        WHERE id = %s
        """,
        (price, brand_id)
    )

    db.commit()
    cursor.close()

    return redirect("/")


# ==========================================================
# UPDATE STOCK
# ==========================================================

@app.route("/update-stock/<int:brand_id>", methods=["POST"])
def update_stock(brand_id):

    additional_bags = int(
        request.form["additional_bags"]
    )

    updated_weight = float(
        request.form["updated_weight"]
    )

    cursor = db.cursor()

    # ======================================================
    # GET CURRENT STOCK
    # ======================================================

    cursor.execute(
        """
        SELECT
            number_of_bags,
            weight_per_bag
        FROM brand_stock
        WHERE brand_id = %s
        """,
        (brand_id,)
    )

    current_stock = cursor.fetchone()

    # ======================================================
    # STOCK ALREADY EXISTS
    # ======================================================

    if current_stock:

        current_bags = current_stock[0]
        current_weight = current_stock[1]

        new_bags = (
            current_bags +
            additional_bags
        )

        if updated_weight > 0:

            new_weight = updated_weight

        else:

            new_weight = current_weight

        cursor.execute(
            """
            UPDATE brand_stock
            SET
                number_of_bags = %s,
                weight_per_bag = %s
            WHERE brand_id = %s
            """,
            (
                new_bags,
                new_weight,
                brand_id
            )
        )

    # ======================================================
    # FIRST STOCK ENTRY
    # ======================================================

    else:

        cursor.execute(
            """
            INSERT INTO brand_stock
            (
                brand_id,
                number_of_bags,
                weight_per_bag
            )
            VALUES (%s, %s, %s)
            """,
            (
                brand_id,
                additional_bags,
                updated_weight
            )
        )

    db.commit()
    cursor.close()

    return redirect("/")


# ==========================================================
# SELL RICE
# ==========================================================

@app.route("/sell/<int:brand_id>", methods=["POST"])
def sell_rice(brand_id):

    try:

        quantity = int(
            request.form["quantity"]
        )

        amount = float(
            request.form["amount"]
        )

        payment_method = request.form[
            "payment_method"
        ]

    except (ValueError, KeyError):

        return """
        <script>
            alert("Please enter valid selling information.");
            window.location.href = "/";
        </script>
        """


    # ======================================================
    # PAYMENT METHOD CHECK
    # ======================================================

    if payment_method not in [
        "Cash",
        "PhonePe"
    ]:

        return """
        <script>
            alert("Please select Cash or PhonePe.");
            window.location.href = "/";
        </script>
        """


    # ======================================================
    # QUANTITY CHECK
    # ======================================================

    if quantity <= 0:

        return """
        <script>
            alert("Quantity must be greater than 0.");
            window.location.href = "/";
        </script>
        """


    # ======================================================
    # AMOUNT CHECK
    # ======================================================

    if amount <= 0:

        return """
        <script>
            alert("Amount must be greater than 0.");
            window.location.href = "/";
        </script>
        """


    cursor = db.cursor()


    # ======================================================
    # GET AVAILABLE STOCK
    # ======================================================

    cursor.execute(
        """
        SELECT number_of_bags
        FROM brand_stock
        WHERE brand_id = %s
        """,
        (brand_id,)
    )

    stock = cursor.fetchone()


    if stock is None:

        cursor.close()

        return """
        <script>
            alert("No stock available for this brand.");
            window.location.href = "/";
        </script>
        """


    available_bags = stock[0]


    # ======================================================
    # CHECK AVAILABLE BAGS
    # ======================================================

    if quantity > available_bags:

        cursor.close()

        return f"""
        <script>
            alert("Only {available_bags} bags available.");
            window.location.href = "/";
        </script>
        """


    # ======================================================
    # FIND LAST SERIAL NUMBER
    # ======================================================

    cursor.execute(
        """
        SELECT
            COALESCE(MAX(serial_end), 0)
        FROM selling_history
        WHERE brand_id = %s
        """,
        (brand_id,)
    )

    last_serial = cursor.fetchone()[0]


    serial_start = (
        last_serial + 1
    )


    serial_end = (
        serial_start +
        quantity -
        1
    )


    # ======================================================
    # CALCULATE NEW STOCK
    # ======================================================

    new_stock = (
        available_bags -
        quantity
    )


    # ======================================================
    # UPDATE STOCK
    # ======================================================

    cursor.execute(
        """
        UPDATE brand_stock
        SET number_of_bags = %s
        WHERE brand_id = %s
        """,
        (
            new_stock,
            brand_id
        )
    )


    # ======================================================
    # INSERT INTO SALES
    # ======================================================

    cursor.execute(
        """
        INSERT INTO sales
        (
            brand_id,
            quantity,
            amount,
            payment_method
        )
        VALUES (%s, %s, %s, %s)
        """,
        (
            brand_id,
            quantity,
            amount,
            payment_method
        )
    )


    # ======================================================
    # INSERT SELLING HISTORY
    # ======================================================

    cursor.execute(
        """
        INSERT INTO selling_history
        (
            brand_id,
            serial_start,
            serial_end,
            quantity,
            amount,
            payment_method
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            brand_id,
            serial_start,
            serial_end,
            quantity,
            amount,
            payment_method
        )
    )


    db.commit()
    cursor.close()

    return redirect("/")


# ==========================================================
# GET SELLING HISTORY
# ==========================================================

@app.route("/history/<int:brand_id>", methods=["POST"])
def get_history(brand_id):

    data = request.get_json()

    password = data.get(
        "password",
        ""
    )


    # ======================================================
    # PASSWORD CHECK
    # ======================================================

    if password != HISTORY_PASSWORD:

        return jsonify({
            "success": False,
            "message": "Incorrect password."
        })


    cursor = db.cursor(
        dictionary=True
    )


    # ======================================================
    # GET BRAND
    # ======================================================

    cursor.execute(
        """
        SELECT brand_name
        FROM brands
        WHERE id = %s
        """,
        (brand_id,)
    )

    brand = cursor.fetchone()


    if brand is None:

        cursor.close()

        return jsonify({
            "success": False,
            "message": "Brand not found."
        })


    # ======================================================
    # GET HISTORY
    # ======================================================

    cursor.execute(
        """
        SELECT
            serial_start,
            serial_end,
            quantity,
            amount,
            payment_method,
            sale_date
        FROM selling_history
        WHERE brand_id = %s
        ORDER BY id
        """,
        (brand_id,)
    )

    history = cursor.fetchall()


    # ======================================================
    # GET LIFETIME TOTAL
    # ======================================================

    cursor.execute(
        """
        SELECT
            COALESCE(
                SUM(amount),
                0
            ) AS total_amount
        FROM sales
        WHERE brand_id = %s
        """,
        (brand_id,)
    )

    total = cursor.fetchone()

    cursor.close()


    return jsonify({

        "success": True,

        "brand_name":
            brand["brand_name"],

        "history":
            history,

        "total_amount":
            float(
                total["total_amount"]
            )

    })


# ==========================================================
# CLEAR CURRENT HISTORY
# ==========================================================

@app.route(
    "/clear-history/<int:brand_id>",
    methods=["POST"]
)
def clear_history(brand_id):

    data = request.get_json()

    password = data.get(
        "password",
        ""
    )


    # ======================================================
    # PASSWORD CHECK
    # ======================================================

    if password != HISTORY_PASSWORD:

        return jsonify({
            "success": False,
            "message": "Incorrect password."
        })


    cursor = db.cursor()


    # ======================================================
    # DELETE CURRENT HISTORY
    # ======================================================

    cursor.execute(
        """
        DELETE FROM selling_history
        WHERE brand_id = %s
        """,
        (brand_id,)
    )


    db.commit()

    cursor.close()


    return jsonify({
        "success": True
    })


# ==========================================================
# DELETE BRAND
# ==========================================================

@app.route(
    "/delete-brand/<int:brand_id>",
    methods=["POST"]
)
def delete_brand(brand_id):

    cursor = db.cursor()


    # ======================================================
    # DELETE SELLING HISTORY
    # ======================================================

    cursor.execute(
        """
        DELETE FROM selling_history
        WHERE brand_id = %s
        """,
        (brand_id,)
    )


    # ======================================================
    # DELETE SALES
    # ======================================================

    cursor.execute(
        """
        DELETE FROM sales
        WHERE brand_id = %s
        """,
        (brand_id,)
    )


    # ======================================================
    # DELETE STOCK
    # ======================================================

    cursor.execute(
        """
        DELETE FROM brand_stock
        WHERE brand_id = %s
        """,
        (brand_id,)
    )


    # ======================================================
    # DELETE BRAND
    # ======================================================

    cursor.execute(
        """
        DELETE FROM brands
        WHERE id = %s
        """,
        (brand_id,)
    )


    db.commit()

    cursor.close()


    return redirect("/")

# ==========================================================
# DAILY SALES
# ==========================================================

@app.route("/daily-sales", methods=["POST"])
def daily_sales():

    data = request.get_json()

    if not data:
        return jsonify({
            "success": False,
            "message": "Invalid request."
        })

    password = data.get("password", "")
    selected_date = data.get("date", "")

    # ======================================================
    # PASSWORD CHECK
    # ======================================================

    if password != HISTORY_PASSWORD:

        return jsonify({
            "success": False,
            "message": "Incorrect password."
        })

    if not selected_date:

        return jsonify({
            "success": False,
            "message": "Please select a date."
        })

    cursor = db.cursor(dictionary=True)

    # ======================================================
    # GET SALES FOR SELECTED DATE
    # ======================================================

    cursor.execute(
        """
        SELECT
            s.id,
            b.brand_name,
            s.quantity,
            s.amount,
            s.payment_method,
            s.sale_date
        FROM sales s
        JOIN brands b
            ON s.brand_id = b.id
        WHERE DATE(s.sale_date) = %s
        ORDER BY s.id
        """,
        (selected_date,)
    )

    sales = cursor.fetchall()

    # ======================================================
    # TOTAL AMOUNT
    # ======================================================

    cursor.execute(
        """
        SELECT
            COALESCE(SUM(amount), 0) AS total_amount
        FROM sales
        WHERE DATE(sale_date) = %s
        """,
        (selected_date,)
    )

    total = cursor.fetchone()

    cursor.close()

    # ======================================================
    # ADD INDEX STARTING FROM 1
    # ======================================================

    for index, sale in enumerate(sales, start=1):
        sale["index"] = index

        if sale["amount"] is not None:
            sale["amount"] = float(sale["amount"])

        if sale["sale_date"] is not None:
            sale["sale_date"] = sale["sale_date"].strftime(
                "%Y-%m-%d %H:%M:%S"
            )

    return jsonify({
        "success": True,
        "date": selected_date,
        "sales": sales,
        "total_amount": float(total["total_amount"])
    })
# ==========================================================
# RUN APPLICATION
# ==========================================================

if __name__ == "__main__":

    app.run(
        debug=True
    )