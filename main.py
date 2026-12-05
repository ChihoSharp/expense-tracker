import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for
from google.cloud import firestore

app = Flask(__name__)

# Initialize Firestore client (automatically uses Cloud Run's Service Account)
db = firestore.Client()
expenses_ref = db.collection("expenses")


@app.route("/", methods=["GET"])
def index():
    # Fetch expenses ordered by newest first
    docs = expenses_ref.order_by("created_at", direction=firestore.Query.DESCENDING).stream()
    
    expenses = []
    total_amount = 0.0
    
    for doc in docs:
        item = doc.to_dict()
        item["id"] = doc.id
        expenses.append(item)
        total_amount += float(item.get("amount", 0))
        
    return render_template("index.html", expenses=expenses, total=round(total_amount, 2))


@app.route("/add", methods=["POST"])
def add_expense():
    title = request.form.get("title", "").strip()
    category = request.form.get("category", "General")
    date_str = request.form.get("date") or datetime.now().strftime("%Y-%m-%d")
    
    try:
        amount = float(request.form.get("amount", 0))
    except ValueError:
        amount = 0.0

    if title and amount > 0:
        expenses_ref.add({
            "title": title,
            "amount": round(amount, 2),
            "category": category,
            "date": date_str,
            "created_at": firestore.SERVER_TIMESTAMP
        })

    return redirect(url_for("index"))


@app.route("/delete/<expense_id>", methods=["POST"])
def delete_expense(expense_id):
    expenses_ref.document(expense_id).delete()
    return redirect(url_for("index"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
