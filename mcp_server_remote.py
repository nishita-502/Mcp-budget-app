from __future__ import annotations

from calendar import monthrange
from datetime import date, time

from fastmcp import FastMCP
from sqlalchemy import or_

from app import PAYMENT_MODES, Transaction, app, db


mcp = FastMCP("budget-tracker")


def _transaction_to_dict(transaction: Transaction) -> dict[str, object]:
    return {
        "id": transaction.id,
        "date": transaction.date.isoformat(),
        "time": transaction.time.isoformat(timespec="seconds"),
        "description": transaction.description,
        "price": transaction.price,
        "mode_of_payment": transaction.mode_of_payment,
    }


def _parse_period(filter_period: str) -> tuple[date, date] | None:
    if not filter_period:
        return None

    try:
        if len(filter_period) == 10:
            selected_date = date.fromisoformat(filter_period)
            return selected_date, selected_date
        if len(filter_period) == 7:
            year, month = (int(value) for value in filter_period.split("-"))
            start = date(year, month, 1)
            return start, date(year, month, monthrange(year, month)[1])
        if len(filter_period) == 4:
            year = int(filter_period)
            return date(year, 1, 1), date(year, 12, 31)
    except (TypeError, ValueError):
        pass

    raise ValueError("filter_period must be YYYY-MM-DD, YYYY-MM, or YYYY.")


def _validate_transaction(
    description: str, price: float, mode_of_payment: str
) -> str | None:
    if not description.strip():
        return "Description is required."
    if price < 0:
        return "Price must be non-negative."
    if mode_of_payment not in PAYMENT_MODES:
        return f"mode_of_payment must be one of: {', '.join(PAYMENT_MODES)}."
    return None


@mcp.tool()
def add_transaction(
    description: str, price: float, mode_of_payment: str
) -> str:
    """Create a transaction with the current date and time."""
    error = _validate_transaction(description, price, mode_of_payment)
    if error:
        return error

    with app.app_context():
        transaction = Transaction(
            description=description.strip(),
            price=price,
            mode_of_payment=mode_of_payment,
        )
        db.session.add(transaction)
        db.session.commit()
        return f"Transaction {transaction.id} added."


@mcp.tool()
def get_transactions(filter_period: str | None = None) -> list[dict[str, object]]:
    """Return transactions, optionally filtered by YYYY-MM-DD, YYYY-MM, or YYYY."""
    period = _parse_period(filter_period)
    with app.app_context():
        query = db.select(Transaction)
        if period:
            start, end = period
            query = query.where(Transaction.date.between(start, end))
        query = query.order_by(Transaction.date.desc(), Transaction.time.desc())
        transactions = db.session.execute(query).scalars().all()
        return [_transaction_to_dict(transaction) for transaction in transactions]


@mcp.tool()
def update_transaction(
    transaction_id: int,
    description: str | None = None,
    price: float | None = None,
    mode_of_payment: str | None = None,
) -> str:
    """Update one or more editable fields of an existing transaction."""
    if description is None and price is None and mode_of_payment is None:
        return "Provide at least one field to update."
    if description is not None and not description.strip():
        return "Description cannot be empty."
    if price is not None and price < 0:
        return "Price must be non-negative."
    if mode_of_payment is not None and mode_of_payment not in PAYMENT_MODES:
        return f"mode_of_payment must be one of: {', '.join(PAYMENT_MODES)}."

    with app.app_context():
        transaction = db.session.get(Transaction, transaction_id)
        if transaction is None:
            return f"Transaction {transaction_id} was not found."
        if description is not None:
            transaction.description = description.strip()
        if price is not None:
            transaction.price = price
        if mode_of_payment is not None:
            transaction.mode_of_payment = mode_of_payment
        db.session.commit()
        return f"Transaction {transaction_id} updated."


@mcp.tool()
def delete_transaction(identifier: str) -> str:
    """Delete one transaction found by id, date, time, or description keywords."""
    identifier = identifier.strip()
    if not identifier:
        return "An identifier is required."

    with app.app_context():
        query = db.select(Transaction)
        if identifier.isdigit():
            query = query.where(Transaction.id == int(identifier))
        else:
            conditions = [Transaction.description.ilike(f"%{identifier}%")]
            try:
                selected_date = date.fromisoformat(identifier)
                conditions.append(Transaction.date == selected_date)
            except ValueError:
                pass
            try:
                selected_time = time.fromisoformat(identifier)
                conditions.append(Transaction.time == selected_time)
            except ValueError:
                pass
            search_term = f"%{identifier}%"
            conditions.extend(
                [
                    Transaction.date.cast(db.String).ilike(search_term),
                    Transaction.time.cast(db.String).ilike(search_term),
                ]
            )
            query = query.where(or_(*conditions))

        matches = db.session.execute(
            query.order_by(Transaction.date.desc(), Transaction.time.desc())
        ).scalars().all()
        if not matches:
            return f'No transaction matched "{identifier}".'
        if len(matches) > 1:
            return f'"{identifier}" matched {len(matches)} transactions; use an id or more specific value.'

        transaction = matches[0]
        transaction_id = transaction.id
        db.session.delete(transaction)
        db.session.commit()
        return f"Transaction {transaction_id} deleted."


if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8000)
