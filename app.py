from __future__ import annotations

from calendar import monthrange
from datetime import date, datetime
from math import isfinite
from pathlib import Path

from flask import Flask, flash, redirect, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_


db = SQLAlchemy()


class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, default=date.today)
    time = db.Column(db.Time, nullable=False, default=lambda: datetime.now().time())
    description = db.Column(db.String(200), nullable=False)
    price = db.Column(db.Float, nullable=False)
    mode_of_payment = db.Column(db.String(40), nullable=False)


PAYMENT_MODES = ("cash", "upi lite", "bank account using upi")


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "change-this-secret-key"
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"sqlite:///{Path(app.instance_path) / 'budget.db'}"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    with app.app_context():
        db.create_all()

    @app.get("/")
    def dashboard():
        query = Transaction.query
        selected_date = request.args.get("date", "").strip()
        selected_month = request.args.get("month", "").strip()
        selected_year = request.args.get("year", "").strip()
        search = request.args.get("q", "").strip()

        if selected_date:
            try:
                query = query.filter(Transaction.date == date.fromisoformat(selected_date))
            except ValueError:
                flash("Enter a valid date.", "error")
        elif selected_month:
            try:
                year, month = (int(value) for value in selected_month.split("-"))
                start = date(year, month, 1)
                end = date(year, month, monthrange(year, month)[1])
                query = query.filter(Transaction.date.between(start, end))
            except (ValueError, TypeError):
                flash("Enter a valid month.", "error")
        elif selected_year:
            try:
                year = int(selected_year)
                query = query.filter(
                    Transaction.date.between(date(year, 1, 1), date(year, 12, 31))
                )
            except ValueError:
                flash("Enter a valid year.", "error")

        if search:
            search_term = f"%{search}%"
            query = query.filter(
                or_(
                    Transaction.description.ilike(search_term),
                    Transaction.date.cast(db.String).ilike(search_term),
                    Transaction.time.cast(db.String).ilike(search_term),
                )
            )

        transactions = query.order_by(
            Transaction.date.desc(), Transaction.time.desc()
        ).all()
        total = sum(transaction.price for transaction in transactions)
        return render_template(
            "dashboard.html",
            transactions=transactions,
            total=total,
            selected_date=selected_date,
            selected_month=selected_month,
            selected_year=selected_year,
            search=search,
        )

    @app.route("/transactions/new", methods=["GET", "POST"])
    def create_transaction():
        if request.method == "POST":
            description = request.form.get("description", "").strip()
            price_text = request.form.get("price", "").strip()
            mode = request.form.get("mode_of_payment", "").strip()
            error = validate_transaction(description, price_text, mode)
            if error:
                flash(error, "error")
                return render_template(
                    "transaction_form.html",
                    transaction=None,
                    payment_modes=PAYMENT_MODES,
                    form_data=request.form,
                )

            transaction = Transaction(
                description=description,
                price=float(price_text),
                mode_of_payment=mode,
            )
            db.session.add(transaction)
            db.session.commit()
            flash("Transaction added.", "success")
            return redirect(url_for("dashboard"))

        return render_template(
            "transaction_form.html",
            transaction=None,
            payment_modes=PAYMENT_MODES,
            form_data={},
        )

    @app.route("/transactions/<int:transaction_id>/edit", methods=["GET", "POST"])
    def edit_transaction(transaction_id: int):
        transaction = db.get_or_404(Transaction, transaction_id)
        if request.method == "POST":
            description = request.form.get("description", "").strip()
            price_text = request.form.get("price", "").strip()
            mode = request.form.get("mode_of_payment", "").strip()
            error = validate_transaction(description, price_text, mode)
            if error:
                flash(error, "error")
                return render_template(
                    "transaction_form.html",
                    transaction=transaction,
                    payment_modes=PAYMENT_MODES,
                    form_data=request.form,
                )

            transaction.description = description
            transaction.price = float(price_text)
            transaction.mode_of_payment = mode
            db.session.commit()
            flash("Transaction updated.", "success")
            return redirect(url_for("dashboard"))

        return render_template(
            "transaction_form.html",
            transaction=transaction,
            payment_modes=PAYMENT_MODES,
            form_data={},
        )

    @app.post("/transactions/<int:transaction_id>/delete")
    def delete_transaction(transaction_id: int):
        transaction = db.get_or_404(Transaction, transaction_id)
        db.session.delete(transaction)
        db.session.commit()
        flash("Transaction deleted.", "success")
        return redirect(url_for("dashboard"))

    return app


def validate_transaction(description: str, price_text: str, mode: str) -> str | None:
    if not description:
        return "Description is required."
    try:
        price = float(price_text)
    except ValueError:
        return "Price must be a valid number."
    if not isfinite(price) or price < 0:
        return "Price must be a finite, non-negative number."
    if mode not in PAYMENT_MODES:
        return "Choose a valid mode of payment."
    return None


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
