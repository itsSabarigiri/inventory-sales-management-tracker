"""
Inventory & Sales Management Tracker - Main Application
This is the core Flask application file that handles all routes and functionality
"""

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
from config import Config
import os

# =====================================================
# Initialize Flask Application
# =====================================================
app = Flask(__name__)
app.config.from_object(Config)

# =====================================================
# Initialize Database and Authentication
# =====================================================
db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# =====================================================
# Database Models (Tables)
# =====================================================

class User(UserMixin, db.Model):
    __tablename__='users'
    """
    User model for authentication
    Represents the 'users' table in database
    """
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    # Relationship to sales (one user can have many sales)
    sales = db.relationship('Sale', backref='creator', lazy=True)
    
    def set_password(self, password):
        """Hash and set the user's password"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Verify password against hashed password"""
        return check_password_hash(self.password_hash, password)

class Product(db.Model):
    __tablename__='products'
    """
    Product model for inventory management
    Represents the 'products' table in database
    """
    id = db.Column(db.Integer, primary_key=True)
    product_name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    quantity_in_stock = db.Column(db.Integer, nullable=False, default=0)
    low_stock_threshold = db.Column(db.Integer, nullable=False, default=10)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # Relationship to sales (one product can have many sales)
    sales = db.relationship('Sale', backref='product', lazy=True)
    
    def is_low_stock(self):
        """Check if product quantity is below threshold"""
        return self.quantity_in_stock < self.low_stock_threshold

class Sale(db.Model):
    __tablename__='sales'
    """
    Sale model for tracking transactions
    Represents the 'sales' table in database
    """
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity_sold = db.Column(db.Integer, nullable=False)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    sale_date = db.Column(db.DateTime, default=datetime.now)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
# =====================================================
# Flask-Login User Loader
# =====================================================
@login_manager.user_loader
def load_user(user_id):
    """Load user by ID for Flask-Login"""
    return User.query.get(int(user_id))

# =====================================================
# Authentication Routes
# =====================================================

@app.route('/register', methods=['GET', 'POST'])
def register():
    """
    User Registration Route
    Creates new user account with hashed password
    """
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        # Get form data
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        
        # Server-side validation
        if not username or not email or not password:
            flash('All fields are required!', 'error')
            return render_template('register.html')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters!', 'error')
            return render_template('register.html')
        
        # Check if user already exists
        if User.query.filter_by(username=username).first():
            flash('Username already exists!', 'error')
            return render_template('register.html')
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered!', 'error')
            return render_template('register.html')
        
        # Create new user
        user = User(username=username, email=email)
        user.set_password(password)  # Hash password
        
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """
    User Login Route
    Authenticates user and creates session
    """
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Validation
        if not username or not password:
            flash('Username and password are required!', 'error')
            return render_template('login.html')
        
        # Find user
        user = User.query.filter_by(username=username).first()
        
        # Check password
        if not user or not user.check_password(password):
            flash('Invalid username or password!', 'error')
            return render_template('login.html')
        
        # Login user
        login_user(user)
        flash('Login successful!', 'success')
        return redirect(url_for('dashboard'))
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    """User Logout Route"""
    logout_user()
    flash('Logged out successfully!', 'success')
    return redirect(url_for('login'))

# =====================================================
# Dashboard Route
# =====================================================

@app.route('/')
@app.route('/dashboard')
@login_required
def dashboard():
    """
    Dashboard Route
    Shows summary statistics and low stock alerts
    """
    # Get dashboard statistics
    total_products = Product.query.count()
    total_inventory = db.session.query(
        db.func.sum(Product.quantity_in_stock)
    ).scalar() or 0
    total_sales = Sale.query.count()
    total_revenue = db.session.query(
        db.func.sum(Sale.total_amount)
    ).scalar() or 0
    
    # Get low stock products
    low_stock_products = Product.query.filter(
        Product.quantity_in_stock < Product.low_stock_threshold
    ).all()
    
    # Get recent sales (last 5)
    recent_sales = Sale.query.order_by(
        Sale.sale_date.desc()
    ).limit(5).all()
    
    return render_template(
        'dashboard.html',
        total_products=total_products,
        total_inventory=total_inventory,
        total_sales=total_sales,
        total_revenue=total_revenue,
        low_stock_products=low_stock_products,
        recent_sales=recent_sales
    )

# =====================================================
# Product Management Routes
# =====================================================

@app.route('/products')
@login_required
def products():
    """View all products list"""
    products = Product.query.all()
    return render_template('products.html', products=products)

@app.route('/add_product', methods=['GET', 'POST'])
@login_required
def add_product():
    """
    Add New Product Route
    Creates a new product in inventory
    """
    if request.method == 'POST':
        # Get form data
        product_name = request.form.get('product_name')
        category = request.form.get('category')
        price = float(request.form.get('price'))
        quantity = int(request.form.get('quantity_in_stock'))
        threshold = int(request.form.get('low_stock_threshold', 10))
        
        # Validation
        if not product_name or not category:
            flash('Product name and category are required!', 'error')
            return render_template('add_product.html')
        
        if price < 0 or quantity < 0:
            flash('Price and quantity cannot be negative!', 'error')
            return render_template('add_product.html')
        
        # Create product
        product = Product(
            product_name=product_name,
            category=category,
            price=price,
            quantity_in_stock=quantity,
            low_stock_threshold=threshold
        )
        
        db.session.add(product)
        db.session.commit()
        
        flash('Product added successfully!', 'success')
        return redirect(url_for('products'))
    
    return render_template('add_product.html')

@app.route('/edit_product/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_product(id):
    """
    Edit Product Route
    Updates existing product information
    """
    product = Product.query.get_or_404(id)
    
    if request.method == 'POST':
        # Get form data
        product.product_name = request.form.get('product_name')
        product.category = request.form.get('category')
        product.price = float(request.form.get('price'))
        product.quantity_in_stock = int(request.form.get('quantity_in_stock'))
        product.low_stock_threshold = int(request.form.get('low_stock_threshold', 10))
        
        # Validation
        if product.price < 0 or product.quantity_in_stock < 0:
            flash('Price and quantity cannot be negative!', 'error')
            return render_template('edit_product.html', product=product)
        
        db.session.commit()
        flash('Product updated successfully!', 'success')
        return redirect(url_for('products'))
    
    return render_template('edit_product.html', product=product)

@app.route('/delete_product/<int:id>')
@login_required
def delete_product(id):
    """
    Delete Product Route
    Removes product from inventory
    """
    product = Product.query.get_or_404(id)
    db.session.delete(product)
    db.session.commit()
    
    flash('Product deleted successfully!', 'success')
    return redirect(url_for('products'))

@app.route('/update_stock/<int:id>', methods=['POST'])
@login_required
def update_stock(id):
    """
    Update Stock Quantity Route
    Manually adjusts product stock quantity
    """
    product = Product.query.get_or_404(id)
    new_quantity = int(request.form.get('new_quantity'))
    
    # Validation: prevent negative stock
    if new_quantity < 0:
        flash('Stock quantity cannot be negative!', 'error')
        return redirect(url_for('products'))
    
    product.quantity_in_stock = new_quantity
    db.session.commit()
    
    flash('Stock updated successfully!', 'success')
    return redirect(url_for('products'))

# =====================================================
# Sales Management Routes
# =====================================================

@app.route('/sales')
@login_required
def sales():
    """View sales history"""
    sales_records = Sale.query.order_by(Sale.sale_date.desc()).all()
    return render_template('sales.html', sales=sales_records)

@app.route('/record_sale', methods=['GET', 'POST'])
@login_required
def record_sale():
    """
    Record New Sale Route
    Creates a sale transaction and reduces stock
    """
    if request.method == 'POST':
        product_id = int(request.form.get('product_id'))
        quantity_sold = int(request.form.get('quantity_sold'))
        
        # Get product
        product = Product.query.get_or_404(product_id)
        
        # Validation: prevent selling more than available
        if quantity_sold <= 0:
            flash('Quantity must be greater than 0!', 'error')
            return render_template('sales.html')
        
        if quantity_sold > product.quantity_in_stock:
            flash(f'Only {product.quantity_in_stock} items available in stock!', 'error')
            return render_template('sales.html')
        
        # Calculate total amount
        total_amount = product.price * quantity_sold
        
        # Create sale record
        sale = Sale(
            product_id=product_id,
            quantity_sold=quantity_sold,
            total_amount=total_amount,
            created_by=current_user.id
        )
        
        # Automatically reduce stock
        product.quantity_in_stock -= quantity_sold
        
        db.session.add(sale)
        db.session.commit()
        
        flash('Sale recorded successfully!', 'success')
        return redirect(url_for('sales'))
    
    # GET request: show form with products
    products = Product.query.filter(Product.quantity_in_stock > 0).all()
    return render_template('sales.html', products=products)

# =====================================================
# Reports Routes
# =====================================================

@app.route('/reports')
@login_required
def reports():
    """
    Reports Route
    Shows sales reports and revenue summary
    """
    # Daily Sales Report (last 7 days)
    seven_days_ago = datetime.now() - timedelta(days=7)
    daily_sales = Sale.query.filter(
        Sale.sale_date >= seven_days_ago
    ).order_by(Sale.sale_date.desc()).all()
    
    # Monthly Sales Report (last 12 months)
    monthly_sales = db.session.query(
        db.func.year(Sale.sale_date),
        db.func.month(Sale.sale_date),
        db.func.sum(Sale.total_amount)
    ).group_by(
        db.func.year(Sale.sale_date),
        db.func.month(Sale.sale_date)
    ).order_by(
        db.func.year(Sale.sale_date).desc(),
        db.func.month(Sale.sale_date).desc()
    ).limit(12).all()
    
    # Revenue Summary
    total_revenue = db.session.query(
        db.func.sum(Sale.total_amount)
    ).scalar() or 0
    total_sales_count = Sale.query.count()
    average_sale = total_revenue / total_sales_count if total_sales_count > 0 else 0
    
    # Top Selling Products
    top_products = db.session.query(
        Product.product_name,
        db.func.sum(Sale.quantity_sold).label('total_sold'),
        db.func.sum(Sale.total_amount).label('revenue')
    ).join(
        Sale, Product.id == Sale.product_id
    ).group_by(
        Product.id
    ).order_by(
        db.func.sum(Sale.quantity_sold).desc()
    ).limit(5).all()
    
    return render_template(
        'reports.html',
        daily_sales=daily_sales,
        monthly_sales=monthly_sales,
        total_revenue=total_revenue,
        total_sales_count=total_sales_count,
        average_sale=average_sale,
        top_products=top_products
    )

# =====================================================
# Error Handlers
# =====================================================

@app.errorhandler(404)
def not_found_error(error):
    return render_template('base.html', error='Page not found'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('base.html', error='Internal server error'), 500

# =====================================================
# Application Initialization
# =====================================================

if __name__ == '__main__':
    """
    Main entry point for the application
    Creates database tables if they don't exist
    """
    with app.app_context():
        db.create_all()  # Create tables
        print("Database tables created successfully!")
    
    app.run(debug=True, host='0.0.0.0', port=5000)