from flask import Flask, render_template, request, redirect, session
from flask_mysqldb import MySQL

app = Flask(__name__)
app.secret_key = 'supersecretkey'  # Needed for sessions

# Default MySQL config (no user logged in yet)
app.config['MYSQL_HOST'] = 'sql12.freesqldatabase.com'
app.config['MYSQL_USER'] = 'sql12807456'
app.config['MYSQL_PASSWORD'] = 's3tjVdJrnJ'  # paste the actual password here
app.config['MYSQL_DB'] = 'sql12807456'
app.config['MYSQL_PORT'] = 3306
app.config['MYSQL_CONNECT_TIMEOUT'] = 30



mysql = MySQL(app)

# -------------------- LOGIN SYSTEM -------------------- #


@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        # Match against your MySQL users
        if username == 'admin_user' and password == 'admin123':
            session['role'] = 'Admin'
            session['username'] = username
            app.config['MYSQL_USER'] = 'admin_user'
            app.config['MYSQL_PASSWORD'] = 'admin123'
            return redirect('/dashboard')

        elif username == 'cashier' and password == 'cashier123':
            session['role'] = 'Cashier'
            session['username'] = username
            app.config['MYSQL_USER'] = 'cashier'
            app.config['MYSQL_PASSWORD'] = 'cashier123'
            return redirect('/dashboard')

        else:
            return render_template('login.html', error="Invalid username or password")

    return render_template('login.html')

# -------------------- DELETE ROUTES (Admin only) -------------------- 


@app.route('/delete_product/<int:product_id>', methods=['POST', 'GET'])
def delete_product(product_id):
    if 'username' not in session:
        return redirect('/')
    if session['role'] != 'Admin':
        return "Access Denied: Only admin can delete products."

    try:
        cur = mysql.connection.cursor()
        # Instead of deleting, mark inactive
        cur.execute("UPDATE Product SET is_active = FALSE WHERE product_id = %s", (product_id,))
        mysql.connection.commit()
        cur.close()
        return redirect('/products')
    except Exception as e:
        return f"Error: {str(e)}"

# -------------------- DELETE CUSTOMER ROUTE (Admin only) -------------------- #
@app.route('/delete_customer/<int:customer_id>', methods=['POST', 'GET'])
def delete_customer(customer_id):
    if 'username' not in session:
        return redirect('/')
    
    # Allow only admin to delete
    if session['role'] != 'Admin':
        return "Access Denied: Only admin can delete customers."

    try:
        cur = mysql.connection.cursor()
        # Soft delete: mark inactive instead of removing record
        cur.execute("UPDATE Customer SET is_active = FALSE WHERE customer_id = %s", (customer_id,))
        mysql.connection.commit()
        cur.close()
        return redirect('/customers')
    except Exception as e:
        return f"Error: {str(e)}"

# -------------------- DELETE INVOICE (Admin only) -------------------- #
@app.route('/delete_invoice/<int:invoice_id>', methods=['POST', 'GET'])
def delete_invoice(invoice_id):
    if 'username' not in session:
        return redirect('/')
    
    # Only Admin can delete invoices
    if session['role'] != 'Admin':
        return "Access Denied: Only admin can delete invoices."

    try:
        cur = mysql.connection.cursor()
        # Soft delete: mark invoice inactive instead of removing
        cur.execute("UPDATE Invoice SET is_active = FALSE WHERE invoice_id = %s", (invoice_id,))
        mysql.connection.commit()
        cur.close()
        return redirect('/invoices')
    except Exception as e:
        return f"Error: {str(e)}"

# -------------------- ADD PRODUCT (Admin + Cashier) -------------------- #
@app.route('/add_product', methods=['GET', 'POST'])
def add_product():
    if 'username' not in session:
        return redirect('/')
    
    # Both Admin and Cashier can add products
    if session['role'] not in ['Admin', 'Cashier']:
        return "Access Denied: You don't have permission to add products."

    if request.method == 'POST':
        name = request.form['name']
        category = request.form['category']
        price = request.form['price']
        stock_qty = request.form['stock_qty']

        try:
            cur = mysql.connection.cursor()
            cur.execute(
                "INSERT INTO Product (name, category, price, stock_qty, is_active) VALUES (%s, %s, %s, %s, TRUE)",
                (name, category, price, stock_qty)
            )
            mysql.connection.commit()
            cur.close()
            return redirect('/products')
        except Exception as e:
            return f"Error: {str(e)}"

    return render_template('add_product.html', role=session['role'])

# -------------------- ADD INVOICE (Admin only) -------------------- #
@app.route('/add_invoice', methods=['GET', 'POST'])
def add_invoice():
    if 'username' not in session:
        return redirect('/')
    
    # Only Admin can add invoices
    if session['role'] != 'Admin':
        return "Access Denied: Only admin can add invoices."

    if request.method == 'POST':
        customer_id = request.form['customer_id']
        invoice_date = request.form['invoice_date']
        net_amount = request.form['net_amount']

        try:
            cur = mysql.connection.cursor()
            cur.execute(
                "INSERT INTO Invoice (customer_id, invoice_date, net_amount, is_active) VALUES (%s, %s, %s, TRUE)",
                (customer_id, invoice_date, net_amount)
            )
            mysql.connection.commit()
            cur.close()
            return redirect('/invoices')
        except Exception as e:
            return f"Error: {str(e)}"

    # Get customer list for dropdown
    cur = mysql.connection.cursor()
    cur.execute("SELECT customer_id, name FROM Customer WHERE is_active = TRUE")
    customers = cur.fetchall()
    cur.close()

    return render_template('add_invoice.html', customers=customers, role=session['role'])



@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# -------------------- DASHBOARD -------------------- #

@app.route('/dashboard')
def dashboard():
    if 'username' not in session:
        return redirect('/')
    return render_template('index.html',
                           username=session['username'],
                           role=session['role'])



# -------------------- EXISTING ROUTES -------------------- #

@app.route('/products')
def products():
    if 'username' not in session:
        return redirect('/')
    cur = mysql.connection.cursor()
    cur.execute("SELECT product_id, name, category, price, stock_qty FROM Product WHERE is_active = TRUE")
    data = cur.fetchall()
    cur.close()
    return render_template('products.html', products=data, role=session['role'])


@app.route('/customers')
def customers():
    if 'username' not in session:
        return redirect('/')
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM Customer WHERE is_active = TRUE")
    data = cur.fetchall()
    cur.close()
    return render_template('customers.html', customers=data, role=session['role'])




@app.route('/add_customer', methods=['GET', 'POST'])
def add_customer():
    if 'username' not in session:
        return redirect('/')
    
    if session['role'] in ['Cashier', 'Admin']:
        if request.method == 'POST':
            name = request.form['name']
            phone = request.form['phone']
            email = request.form['email']
            cur = mysql.connection.cursor()
            cur.execute("INSERT INTO Customer (name, phone, email, is_active) VALUES (%s, %s, %s, TRUE)", 
                        (name, phone, email))
            mysql.connection.commit()
            cur.close()
            return redirect('/customers')
        return render_template('add_customer.html', role=session['role'])
    else:
        return "Access Denied"


@app.route('/invoices')
def invoices():
    if 'username' not in session:
        return redirect('/')
    cur = mysql.connection.cursor()
    query = """SELECT i.invoice_id, c.name, i.invoice_date, i.net_amount 
               FROM Invoice i JOIN Customer c ON i.customer_id = c.customer_id
               WHERE i.is_active = TRUE"""
    cur.execute(query)
    data = cur.fetchall()
    cur.close()
    return render_template('invoices.html', invoices=data, role=session['role'])

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(e):
    return render_template('500.html'), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
