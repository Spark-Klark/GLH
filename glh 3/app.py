from flask import Flask, render_template, url_for, redirect, session, request, flash, g
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "GLH_OFFICIAL_2026"

def get_db():
    conn = sqlite3.connect("glh_full.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with app.app_context():
        db = get_db()

        db.execute('''CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            username TEXT NOT NULL,
            password TEXT NOT NULL,
            email TEXT NOT NULL,
            role TEXT NOT NULL,
            phone TEXT,
            address TEXT
            )''')

        db.execute('''CREATE TABLE IF NOT EXISTS producers (
            producers_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            farm_name TEXT,
            farm_location TEXT,
            productionMethod TEXT,
            description TEXT,
            isapproved boolean default 0,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
            )''')

        db.execute('''CREATE TABLE IF NOT EXISTS category (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            categoryName TEXT NOT NULL,
            description TEXT
            )''')

        db.execute('''CREATE TABLE IF NOT EXISTS product (
            product_id INTEGER PRIMARY KEY AUTOINCREMENT,
            producer_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            productName TEXT,
            description TEXT,
            price REAL NOT NULL,
            stockQuantity INTEGER,
            image TEXT,
            isapproved boolean default 0,
            created_at timestamp default CURRENT_TIMESTAMP,
            FOREIGN KEY (producer_id) REFERENCES users(user_id),
            FOREIGN KEY (category_id) REFERENCES category(category_id)
            )''')

        db.execute('''CREATE TABLE IF NOT EXISTS orders (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            orderDate timestamp default CURRENT_TIMESTAMP,
            orderStatus TEXT,
            delivery_type TEXT,
            total_amount INTEGER NOT NULL,
            earned_point INTEGER NOT NULL,
            redeem_point INTEGER NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
            )''')

        db.execute('''CREATE TABLE IF NOT EXISTS order_items (
            order_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER,
            price REAL,
            FOREIGN KEY (order_id) REFERENCES orders(order_id),
            FOREIGN KEY (product_id) REFERENCES product(product_id)
            )''')

        db.execute('''CREATE TABLE IF NOT EXISTS loyalty_points (
            loyalty_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            points INTEGER default 0,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
            )''')

        db.commit()

# def default_data_insert():
#     conn = get_db()
#     cursor = conn.cursor()

#     cursor.execute('''
#         INSERT INTO producers (user_id, farm_name, farm_location, productionMethod, description, isapproved) 
#         VALUES
#         (2, 'Green Acres Farm', 'Bristol, UK', 'Organic Farming',
#         'Green Acres Farm specializes in growing fresh vegetables using organic and environmentally friendly farming methods.', 1),
#         (4, 'Meadow Dairy Farm', 'Birmingham, UK', 'Free-range Dairy Production',
#         'Meadow Dairy produces high-quality milk, butter, and cheese from grass-fed cows raised in open pastures.', 0),
#         (5, 'Sunny Orchard', 'Kent, UK', 'Sustainable Fruit Farming',
#         'Sunny Orchard grows seasonal fruits using sustainable practices without harmful chemicals or pesticides.', 0)
#         ''')

#     cursor.execute('''
#         INSERT INTO category (categoryName, description) VALUES
#             ('Vegetables', 'Fresh locally grown vegetables sourced directly from farms.'),
#             ('Fruits', 'Seasonal fruits produced using sustainable farming methods.'),
#             ('Dairy Products', 'Milk, cheese, and other dairy items from free-range livestock.'),
#             ('Bakery', 'Freshly baked bread, cakes, and pastries from local bakers.'),
#             ('Meat & Poultry', 'Locally sourced meat and poultry products with full traceability.'),
#             ('Eggs', 'Free-range and organic eggs from local farms.'),
#             ('Honey & Preserves', 'Natural honey, jams, and preserves made by local producers.'),
#             ('Beverages', 'Locally produced drinks including juices, milk-based drinks, and herbal beverages.'),
#             ('Organic Products', 'Certified organic food items produced without synthetic chemicals.'),
#             ('Herbs & Spices', 'Fresh and dried herbs and spices grown locally.')
#         ''')  

#     conn.commit()
#     conn.close()

@app.before_request
def load_user():
    g.user = None
    if "user_id" in session:
        db = get_db()
        g.user = db.execute(
        "SELECT * FROM users WHERE user_id = ?",
        (session["user_id"],)
        ).fetchone()

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/account")
def account():
    return render_template("account.html")

@app.route("/main-user-login")
def main_user_login():
    return render_template("main-user-login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form['name']
        username = request.form['username']
        password = request.form['password']
        repeat_password = request.form['repeat_password']

        if password != repeat_password:
            return render_template("register.html", error="Passwords do not match!")

        role = request.form['role']
        email = request.form['email']
        phone = request.form['phone']
        address = request.form['address']

        hashed_pw = generate_password_hash(password, method="pbkdf2:sha256")

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM users WHERE username = ? AND role = ?", (username, role))
        if cursor.fetchone():
            flash("User already exists!")
            return render_template("register.html")

        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        if cursor.fetchone():
            flash("Email already exists!")
            return render_template("register.html")

        cursor.execute('''
            INSERT INTO users (name, username, password, role, email, phone, address)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (name, username, hashed_pw, role, email, phone, address))

        conn.commit()
        conn.close()

        return redirect(url_for('login'))

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form['username']
        password = request.form['password']
        role = request.form['role']

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM users WHERE username = ? AND role = ?", (username, role))
        user = cursor.fetchone()
        conn.close()

        if user:
            if check_password_hash(user["password"], password):
                session["user_id"] = user["user_id"]
                session["username"] = user["username"]
                session["role"] = user["role"]

                if role.lower() == "customer":
                    return redirect(url_for("home"))
                elif role.lower() == "admin":
                    return redirect(url_for("admin_base"))
                else:
                    return redirect(url_for("producer_base"))
            else:
                flash("Incorrect password!")
        else:
            flash("Username or role not found!")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for('home'))

@app.route("/producer")
def producer_list():
    producers = [
        {"farm_name": "Green Acres Farm", "farm_location": "Bristol BS40", "productionMethod": "Organic Veg", "description": "Fresh pesticide-free farming."},
        {"farm_name": "Meadow Dairy", "farm_location": "Birmingham B6", "productionMethod": "Free-range Livestock", "description": "Grass-fed diet dairy products."},
        {"farm_name": "Sunny Orchards", "farm_location": "Kent CT1", "productionMethod": "Natural Fruits", "description": "Seasonal fruits grown sustainably."},
        {"farm_name": "Riverbank Honey", "farm_location": "York YO1", "productionMethod": "Organic Beekeeping", "description": "Raw and natural honey."},
        {"farm_name": "Hilltop Cheese", "farm_location": "Leeds LS1", "productionMethod": "Artisan Cheese", "description": "Handmade cheeses from local milk."}
    ]
    return render_template("producer.html", producers=producers)

@app.route("/product")
def product_catalog():
    cart = session.get("cart", {})
    
    # Get selected categories from the checkboxes in the sidebar
    selected_categories = request.args.getlist('category')

    # I added "category" to each item so the filter works!
    all_products = [
        {"id": 1, "name": "Fresh Veggie", "price": 8.78, "status": "In Stock", "img": "fresh-veggies.jpg", "category": "Veggies"},
        {"id": 2, "name": "Fresh Range Eggs", "price": 7.68, "status": "Out of Stock", "img": "fresh-range-eggs.jpg", "category": "Dairy"},
        {"id": 3, "name": "Fruit Basket", "price": 9.00, "status": "In Stock", "img": "fruit-basket.jpg", "category": "Fruits"},
        {"id": 4, "name": "Cold Pressed Juice", "price": 5.20, "status": "In Stock", "img": "cold-pressed-juice.jpg", "category": "Fruits"},
        {"id": 5, "name": "V8 Juice", "price": 3.20, "status": "In Stock", "img": "v8_juice.jpg", "category": "Veggies"},
        {"id": 6, "name": "Root Vegetable Chips", "price": 4.34, "status": "Out of Stock", "img": "vegetable_chips.jpg", "category": "Veggies"},
        {"id": 7, "name": "Pickled Vegetables", "price": 5.00, "status": "Out of Stock", "img": "pickled_vegetable.jpg", "category": "Veggies"},
        {"id": 8, "name": "Greek Yogurt", "price": 3.10, "status": "In Stock", "img": "greek_yogurt.jpg", "category": "Dairy"},
        {"id": 9, "name": "Kefir", "price": 6.00, "status": "In Stock", "img": "kefir.jpg", "category": "Dairy"},
        {"id": 10, "name": "Frozen Veggie Medley", "price": 4.50, "status": "In Stock", "img": "medleys.jpg", "category": "Veggies"}
    ]

    # Filtering Logic
    if selected_categories:
        products = [p for p in all_products if p['category'] in selected_categories]
    else:
        products = all_products

    # Calculate cart total
    total = sum(p["price"] * qty for pid, qty in cart.items() for p in all_products if str(p["id"]) == pid)

    return render_template("product.html", products=products, cart=cart, total=total, selected_categories=selected_categories)

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/add_to_cart/<int:product_id>")
def add_to_cart(product_id):
    cart = session.get("cart", {})

    if str(product_id) in cart:
        cart[str(product_id)] += 1
    else:
        cart[str(product_id)] = 1

    session["cart"] = cart
    return redirect(url_for("product_catalog"))

@app.route("/remove_from_cart/<int:product_id>")
def remove_from_cart(product_id):
    cart = session.get("cart", {})
    cart.pop(str(product_id), None)
    session["cart"] = cart
    return redirect(url_for("product_catalog"))

@app.route("/cart")
def cart_page():
    cart = session.get("cart", {})

    products = [
        {"id": 1, "name": "Fresh Veggie", "price": 8.78},
        {"id": 2, "name": "Fresh Range Eggs", "price": 7.68},
        {"id": 3, "name": "Fruit Basket", "price": 9.00}
    ]

    total = 0

    for id, qty in cart.items():
        for p in products:
            if str(p["id"]) == id:
                total += p["price"] * qty

    return render_template("cart.html", cart=cart, products=products, total=total)

@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    if not g.user or g.user["role"] != "customer":
        return redirect(url_for("login"))

    cart = session.get("cart", {})
    if not cart:
        return redirect(url_for("product_catalog"))

    conn = get_db()
    products = [
        {"id": 1, "name": "Fresh Veggie", "price": 8.78},
        {"id": 2, "name": "Fresh Range Eggs", "price": 7.68},
        {"id": 3, "name": "Fruit Basket", "price": 9.00}
    ]

    total_amount = sum(p["price"]*qty for id, qty in cart.items() for p in products if str(p["id"])==id)
    
    if request.method == "POST":
        delivery_type = request.form["delivery_type"]
        # For simplicity, earned/redeem points = 0
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO orders (user_id, orderStatus, delivery_type, total_amount, earned_point, redeem_point)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (g.user["user_id"], "Pending", delivery_type, total_amount, 0, 0))
        order_id = cursor.lastrowid

        # Insert order items
        for id, qty in cart.items():
            for p in products:
                if str(p["id"]) == id:
                    cursor.execute('''
                        INSERT INTO order_items (order_id, product_id, quantity, price)
                        VALUES (?, ?, ?, ?)
                    ''', (order_id, p["id"], qty, p["price"]))
        conn.commit()
        session["cart"] = {}  # clear cart
        flash("Order placed successfully!")
        return redirect(url_for("order_history"))

    return render_template("checkout.html", total=total_amount)

@app.route("/order-history")
def order_history():
    if not g.user or g.user["role"] != "customer":
        return redirect(url_for("login"))

    conn = get_db()
    orders = conn.execute("""
        SELECT o.order_id, o.orderDate, o.orderStatus, o.total_amount,
               GROUP_CONCAT(p.productName || ' x' || oi.quantity, ', ') as items
        FROM orders o
        JOIN order_items oi ON o.order_id = oi.order_id
        JOIN product p ON oi.product_id = p.product_id
        WHERE o.user_id = ?
        GROUP BY o.order_id
        ORDER BY o.orderDate DESC
    """, (g.user["user_id"],)).fetchall()

    return render_template("order_history.html", orders=orders)

@app.route("/producer-registration")
def producer_reg():
    return render_template("producer_reg.html")

@app.route("/view-users")
def view_users():
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM category")
    rows = cursor.fetchall()
    conn.close()

    columns = rows[0].keys() if rows else []
    return render_template("table.html", rows=rows, columns=columns)

###########################  ADMIN SECTION #############################
@app.route("/admin/dashboard")
def admin_base():
    return render_template("admin/admin_base.html")

@app.route("/admin/category")
def category():
    return render_template("admin/category.html")

@app.route("/admin/category_list")
def category_list():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''SELECT * FROM category''')
    categories = cursor.fetchall()
    conn.close()

    # categories = [
    # {"category": "Category-1", "description": "Category-1 fresh juice"},
    # {"category": "Category-2", "description": "Test description"},
    # ]
    return render_template("admin/category_list.html", category=categories)

@app.route('/add_category', methods=['POST'])
@app.route('/add_category/<int:id>', methods=['GET', 'POST'])
def add_category():
    conn = get_db()
    cursor = conn.cursor()

    if request.method == "POST":
        name = request.form['categoryname']
        description = request.form['description']

        if id:
            conn.execute('''UPDATE category SET categoryName = ?, description = ? WHERE category_id = ? '''
                         , (name, description, id))
        else:
            conn.execute('''INSERT INTO (category categoryName) VALUES (?, ?) '''
                         , (name, description))
            
        conn.commit()
        return redirect(url_for("category_list"))
    
    category = None
    if id:
        category = conn.execute("SELECT * FROM category WHERE category_id = ?", (id)).fetchone()

    return render_template("admin/add_category.html", category=category)

@app.route("/admin/approve_producer")
def approve_producer():
    producers = [
    {"category": "Category-1", "pname": "Producer-1", "fname": "Farm-1", "location": "Address-1", "method": "Production Method-1", "status": "Approved"},
    {"category": "Category-2", "pname": "Producer-2", "fname": "Farm-2", "location": "Address-2", "method": "Production Method-2", "status": "Pending"},
    ]
    return render_template("admin/approve_producer.html", producer=producers)

@app.route("/admin/approve_product")
def approve_product():
    products = [
    {"category": "Category-1", "name": "Product-1", "price": 10, "quantity": 5, "status": "Approved"},
    {"category": "Category-2", "name": "Product-2", "price": 15, "quantity": 3, "status": "Pending"},
    ]
    return render_template("admin/approve_product.html", product=products)

@app.route("/admin/view_order")
def view_order():
    orders = [
    {"name": "Aude", "prname": "Producer-1", "pname": "Product-1", "price": 10, "quantity": 5, "status": "Pickup"},
    {"name": "Bob", "prname": "Producer-2", "pname": "Product-2", "price": 15, "quantity": 3, "status": "Delivery"},
    ]
    return render_template("admin/order_details.html", orders=orders)

###########################  PRODUCER SECTION #############################
@app.route("/producer/dashboard")
def producer_base():
    return render_template("producer/producer_base.html")

@app.route("/producer/product_list")
def product_list():
    products = [
    {"category": "Category-1", "name": "Product-1", "price": 10, "quantity": 5, "status": "Approved"},
    {"category": "Category-2", "name": "Product-2", "price": 15, "quantity": 3, "status": "Pending"},
    ]
    return render_template("producer/product_list.html", products=products)

@app.route("/producer/product")
def product():
    return render_template("producer/product.html")

UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

@app.route('/add_product', methods=['POST'])
def add_product():
    file = request.files['image']

    if file and file.filename != '' and file.filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif')):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
    return "Saved successfully"

@app.route("/producer/order_detail")
def order_list():
    orders = [
    {"name": "Aude", "pname": "Product-1", "price": 10, "quantity": 5, "status": "Pickup"},
    {"name": "Bob", "pname": "Product-2", "price": 15, "quantity": 3, "status": "Delivery"},
    ]
    return render_template("producer/order_detail.html", orders=orders)

if __name__ == "__main__":
    init_db()
    # default_data_insert()
    app.run(host="0.0.0.0", port=5000, debug=True)