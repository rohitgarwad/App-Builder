from flask import Flask, render_template, request, redirect, url_for, flash
from models import create_app, init_db, db, Product

# Create Flask app and initialize database
app = create_app()
init_db(app)

# Secret key for flashing messages
app.secret_key = "supersecretkey"


def get_low_stock_products():
    '''Return a list of products where stock is less than or equal to the low stock threshold.'''
    return Product.query.filter(Product.stock <= Product.low_stock_threshold).all()


@app.route('/', methods=['GET'])
def index():
    # Get optional query parameters
    search = request.args.get('search', type=str, default='')
    category = request.args.get('category', type=str, default='')

    # Base query
    query = Product.query

    if search:
        # Simple case-insensitive search on name
        query = query.filter(Product.name.ilike(f"%{search}%"))
    if category:
        query = query.filter(Product.category == category)

    products = query.all()
    low_stock_products = get_low_stock_products()
    return render_template(
        'index.html',
        products=products,
        low_stock_products=low_stock_products,
        search=search,
        category=category,
    )


@app.route('/product/add', methods=['GET', 'POST'])
def add_product():
    if request.method == 'POST':
        name = request.form.get('name')
        category = request.form.get('category')
        price = request.form.get('price')
        stock = request.form.get('stock', type=int)
        low_stock_threshold = request.form.get('low_stock_threshold', type=int)

        # Basic validation – ensure required fields are present
        if not all([name, category, price]):
            flash('Name, category, and price are required.', 'danger')
            return redirect(url_for('add_product'))

        try:
            price = float(price)
        except ValueError:
            flash('Invalid price format.', 'danger')
            return redirect(url_for('add_product'))

        product = Product(
            name=name,
            category=category,
            price=price,
            stock=stock or 0,
            low_stock_threshold=low_stock_threshold or 5,
        )
        db.session.add(product)
        db.session.commit()
        flash(f'Product "{name}" added successfully.', 'success')
        return redirect(url_for('index'))
    # GET request – render empty form
    return render_template('product_form.html', product=None)


@app.route('/product/edit/<int:product_id>', methods=['GET', 'POST'])
def edit_product(product_id):
    product = Product.query.get_or_404(product_id)
    if request.method == 'POST':
        product.name = request.form.get('name')
        product.category = request.form.get('category')
        price = request.form.get('price')
        product.stock = request.form.get('stock', type=int)
        product.low_stock_threshold = request.form.get('low_stock_threshold', type=int)

        try:
            product.price = float(price)
        except (ValueError, TypeError):
            flash('Invalid price format.', 'danger')
            return redirect(url_for('edit_product', product_id=product_id))

        db.session.commit()
        flash(f'Product "{product.name}" updated successfully.', 'success')
        return redirect(url_for('index'))
    # GET – render form populated with product data
    return render_template('product_form.html', product=product)


@app.route('/product/delete/<int:product_id>', methods=['POST'])
def delete_product(product_id):
    product = Product.query.get_or_404(product_id)
    db.session.delete(product)
    db.session.commit()
    flash(f'Product "{product.name}" deleted.', 'warning')
    return redirect(url_for('index'))


@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404


if __name__ == '__main__':
    # Enable debug mode for development
    app.run(debug=True)
