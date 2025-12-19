from flask import Flask
from flask_sqlalchemy import SQLAlchemy

# Global SQLAlchemy instance
db = SQLAlchemy()


def create_app():
    """Create and configure a Flask application.

    Returns
    -------
    Flask
        Configured Flask application instance.
    """
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///inventory.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    return app


def init_db(app: Flask):
    """Initialize the database with the given Flask app.

    Parameters
    ----------
    app : Flask
        The Flask application to bind the SQLAlchemy instance to.
    """
    db.init_app(app)
    with app.app_context():
        db.create_all()


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    stock = db.Column(db.Integer, nullable=False, default=0)
    low_stock_threshold = db.Column(db.Integer, nullable=False, default=5)

    def __repr__(self):
        return (
            f"<Product id={self.id} name={self.name!r} "
            f"category={self.category!r} price={self.price} "
            f"stock={self.stock} low_stock_threshold={self.low_stock_threshold}>"
        )


# Export symbols for external modules
__all__ = ["db", "Product", "create_app", "init_db"]
