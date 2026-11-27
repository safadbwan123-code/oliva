from datetime import date, timedelta
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    abort,
    session,
)
import mysql.connector

# ====== غيّري الباسوورد هنا فقط ======
DB = dict(
    host="localhost",
    user="root",
    password="ssaaffaa21",
    database="oliva_db",
)
# =====================================

app = Flask(__name__)
app.secret_key = "oliva"

# Staff accounts: username -> (password, role). Change them here.
USERS = {
    "manager": ("oliva123", "Manager"),
    "staff": ("staff123", "Staff"),
}

# Staff can't open the rest or delete
STAFF_OK = {"reservations", "tables", "orders", "customers"}


def q(sql, a=(), one=False, w=False):
    con = mysql.connector.connect(**DB)
    cur = con.cursor(dictionary=True)
    try:
        cur.execute(sql, a)
        if w:
            con.commit()
            return cur.lastrowid
        return cur.fetchone() if one else cur.fetchall()
    finally:
        cur.close()
        con.close()


def tb(p=""):
    return f"CONCAT('Table ',LPAD({p}table_id,2,'0'))"


FK = {
    "customer_id": "SELECT customer_id i, name l FROM customers ORDER BY name",
    "employee_id": "SELECT employee_id i, name l FROM employees ORDER BY name",
    "table_id": f"SELECT table_id i, CONCAT({tb()},' - ',capacity,' seats') l FROM dining_tables",
}


def cnt(t, w="1=1"):
    return f"SELECT COUNT(*) FROM {t} WHERE {w}"


E = {
    "reservations": dict(
        t="reservations",
        pk="reservation_id",
        title="Reservations",
        sub="A warm welcome starts with a well-planned table.",
        sel=f"SELECT r.*, c.name AS guest, {tb('r.')} AS tbl FROM reservations r JOIN customers c USING(customer_id)",
        search="c.name",
        cols=[
            ("reservation_id", "Booking"),
            ("guest", "Guest"),
            ("tbl", "Table"),
            ("res_date", "Date"),
            ("res_time", "Time"),
            ("party_size", "Party"),
            ("status", "Status"),
        ],
        fields=[
            ("customer_id", "Guest", "fk"),
            ("table_id", "Table", "fk"),
            ("res_date", "Date", "date"),
            ("res_time", "Time", "time"),
            ("party_size", "Party size", "number"),
            ("status", "Status", ["Pending", "Confirmed", "Seated", "Cancelled"]),
        ],
        stats=[
            ("Reservations", cnt("reservations")),
            ("Confirmed", cnt("reservations", "status='Confirmed'")),
            ("Awaiting confirmation", cnt("reservations", "status='Pending'")),
        ],
    ),
    "tables": dict(
        t="dining_tables",
        pk="table_id",
        title="Tables",
        sub="Every seat, every space, ready for good company.",
        sel=f"SELECT *, {tb()} AS label FROM dining_tables",
        search=tb(),
        cols=[
            ("label", "Table"),
            ("capacity", "Seats"),
            ("location", "Location"),
            ("status", "Status"),
        ],
        fields=[
            ("capacity", "Seats", "number"),
            ("location", "Location", "text"),
            ("status", "Status", ["Available", "Occupied", "Reserved"]),
        ],
        stats=[
            ("Tables in the restaurant", cnt("dining_tables")),
            ("Available", cnt("dining_tables", "status='Available'")),
            ("Total seats", "SELECT SUM(capacity) FROM dining_tables"),
        ],
    ),
    "orders": dict(
        t="orders",
        pk="order_id",
        title="Orders",
        sub="From the first plate to the last, keep service flowing.",
        sel=f"SELECT o.*, e.name AS server, {tb('o.')} AS tbl, COALESCE((SELECT SUM(quantity*unit_price) FROM order_items WHERE order_id=o.order_id),0) AS total_amount FROM orders o JOIN employees e USING(employee_id)",
        search="CAST(o.order_id AS CHAR)",
        cols=[
            ("order_id", "Order"),
            ("tbl", "Table"),
            ("server", "Served by"),
            ("order_date", "Date"),
            ("order_time", "Time"),
            ("status", "Status"),
            ("total_amount", "Total"),
        ],
        fields=[
            ("customer_id", "Guest (optional)", "fk"),
            ("employee_id", "Served by", "fk"),
            ("table_id", "Table", "fk"),
            ("order_date", "Date", "date"),
            ("order_time", "Time", "time"),
            ("status", "Status", ["Pending", "Preparing", "Completed", "Cancelled"]),
        ],
        stats=[
            ("Orders", cnt("orders")),
            ("In the kitchen", cnt("orders", "status='Preparing'")),
            (
                "Completed sales",
                "SELECT CONCAT('EGP',FORMAT(COALESCE(SUM(quantity*unit_price),0),2)) FROM order_items JOIN orders USING(order_id) WHERE status='Completed'",
            ),
        ],
    ),
    "menu_items": dict(
        t="menu_items",
        pk="item_id",
        title="Menu Items",
        sub="Seasonal plates, thoughtful details, timeless favorites.",
        sel="SELECT * FROM menu_items",
        search="name",
        cols=[
            ("name", "Item"),
            ("category", "Category"),
            ("description", "Description"),
            ("price", "Price"),
        ],
        fields=[
            ("name", "Name", "text"),
            ("category", "Category", ["Starters", "Pasta", "Mains", "Desserts"]),
            ("description", "Description", "text"),
            ("price", "Price", "number"),
        ],
        stats=[
            ("Menu items", cnt("menu_items")),
            ("Categories", "SELECT COUNT(DISTINCT category) FROM menu_items"),
            ("Average price", "SELECT ROUND(AVG(price),2) FROM menu_items"),
        ],
    ),
    "ingredients": dict(
        t="ingredients",
        pk="ingredient_id",
        title="Ingredients",
        sub="Good food begins with a thoughtfully stocked kitchen.",
        sel="SELECT * FROM ingredients",
        search="name",
        cols=[
            ("name", "Ingredient"),
            ("stock_qty", "Stock"),
            ("unit", "Unit"),
            ("expiry_date", "Expiry date"),
        ],
        fields=[
            ("name", "Name", "text"),
            ("stock_qty", "Stock quantity", "number"),
            ("unit", "Unit", ["kg", "L", "pieces"]),
            ("expiry_date", "Expiry date", "date"),
        ],
        stats=[
            ("Ingredients tracked", cnt("ingredients")),
            ("Low stock (under 5)", cnt("ingredients", "stock_qty<5")),
            ("Units of measure", "SELECT COUNT(DISTINCT unit) FROM ingredients"),
        ],
    ),
    "employees": dict(
        t="employees",
        pk="employee_id",
        title="Employees",
        sub="The people behind every memorable visit.",
        sel="SELECT * FROM employees",
        search="name",
        cols=[
            ("name", "Name"),
            ("phone", "Phone"),
            ("role", "Role"),
        ],
        fields=[
            ("name", "Name", "text"),
            ("phone", "Phone", "text"),
            ("role", "Role", ["Manager", "Chef", "Waiter", "Host", "Bartender"]),
        ],
        stats=[
            ("Team members", cnt("employees")),
            ("Waiters", cnt("employees", "role='Waiter'")),
            ("Roles", "SELECT COUNT(DISTINCT role) FROM employees"),
        ],
    ),
    "customers": dict(
        t="customers",
        pk="customer_id",
        title="Customers",
        sub="Familiar faces and new friends around our table.",
        sel="SELECT * FROM customers",
        search="name",
        cols=[
            ("name", "Name"),
            ("phone", "Phone"),
            ("email", "Email"),
        ],
        fields=[
            ("name", "Name", "text"),
            ("phone", "Phone", "text"),
            ("email", "Email", "email"),
        ],
        stats=[
            ("Customer profiles", cnt("customers")),
            ("Email addresses", "SELECT COUNT(email) FROM customers"),
            ("Phone numbers", "SELECT COUNT(phone) FROM customers"),
        ],
    ),
}

REPORTS = {
    "Managerial reports": [
        (
            "Total sales (completed orders)",
            "SELECT CONCAT('EGP',FORMAT(SUM(quantity*unit_price),2)) AS total_sales FROM order_items JOIN orders USING(order_id) WHERE status='Completed'",
        ),
        (
            "Sales per day",
            "SELECT order_date AS day, COUNT(DISTINCT order_id) AS orders, CONCAT('EGP',FORMAT(SUM(quantity*unit_price),2)) AS sales FROM orders JOIN order_items USING(order_id) WHERE status<>'Cancelled' GROUP BY order_date",
        ),
        (
            "Best-selling items",
            "SELECT m.name AS item, SUM(oi.quantity) AS sold, CONCAT('EGP',FORMAT(SUM(oi.quantity*oi.unit_price),2)) AS revenue FROM order_items oi JOIN menu_items m USING(item_id) GROUP BY m.item_id ORDER BY SUM(oi.quantity) DESC",
        ),
    ],
    "Business reports": [
        (
            "Orders served by each employee",
            "SELECT e.name AS employee, e.role, COUNT(o.order_id) AS orders_served FROM employees e LEFT JOIN orders o USING(employee_id) GROUP BY e.employee_id ORDER BY orders_served DESC",
        ),
        (
            "Reservations with guest names",
            "SELECT r.reservation_id AS booking, c.name AS guest, r.res_date AS date, r.res_time AS time, r.party_size AS party, r.status FROM reservations r JOIN customers c USING(customer_id) ORDER BY r.res_date, r.res_time",
        ),
        (
            "Ingredients by expiry date",
            "SELECT name AS ingredient, stock_qty AS stock, unit, expiry_date FROM ingredients ORDER BY expiry_date",
        ),
    ],
}


@app.template_filter("fmt")
def fmt(v):
    if isinstance(v, timedelta):
        s = int(v.total_seconds())
        return f"{s//3600:02d}:{s%3600//60:02d}"
    if isinstance(v, date):
        return v.strftime("%d %b %Y")
    return "" if v is None else v


@app.template_filter("val")
def val(v):
    if isinstance(v, timedelta):
        return fmt(v)
    if isinstance(v, date):
        return v.isoformat()
    return "" if v is None else v


@app.context_processor
def ctx():
    return dict(E=E, today=date.today().strftime("%A, %d %B %Y"))


def get(n):
    if n not in E:
        abort(404)
    return E[n]


@app.before_request
def guard():
    ep = request.endpoint
    if ep in (None, "static", "home", "login", "logout", "reserve"):
        return
    role = session.get("role")
    if not role:
        return redirect(url_for("login"))
    n = (request.view_args or {}).get("n")
    if ep in ("order_detail", "add_item", "remove_item"):
        n = "orders"
    if ep == "reports":
        n = "reports"
    if role == "Staff" and (n not in STAFF_OK or ep == "delete"):
        flash("This area is for managers only.")
        return redirect(url_for("lst", n="reservations"))


@app.route("/")
def home():
    items = q("SELECT * FROM menu_items ORDER BY name")
    menu = {
        c: [i for i in items if i["category"] == c]
        for c in ["Starters", "Pasta", "Mains", "Desserts"]
    }
    slots = [f"{h:02d}:{m}" for h in range(17, 23) for m in ("00", "30")]
    return render_template(
        "public.html", menu=menu, slots=slots, min_date=date.today().isoformat()
    )


@app.route("/reserve", methods=["POST"])
def reserve():
    f = request.form
    try:
        c = q(
            "SELECT customer_id FROM customers WHERE email=%s",
            (f["email"],),
            one=True,
        )
        cid = (
            c["customer_id"]
            if c
            else q(
                "INSERT INTO customers (name,phone,email) VALUES (%s,%s,%s)",
                (f["name"], f["phone"], f["email"]),
                w=True,
            )
        )
        t = q(
            "SELECT table_id FROM dining_tables WHERE capacity>=%s AND table_id NOT IN (SELECT table_id FROM reservations WHERE res_date=%s AND res_time=%s AND status<>'Cancelled') ORDER BY capacity LIMIT 1",
            (f["party_size"], f["res_date"], f["res_time"]),
            one=True,
        )
        if not t:
            flash("Sorry, no table is free at that time. Please try another time or party size.")
        else:
            q(
                "INSERT INTO reservations (customer_id,table_id,res_date,res_time,party_size,status) VALUES (%s,%s,%s,%s,%s,'Pending')",
                (cid, t["table_id"], f["res_date"], f["res_time"], f["party_size"]),
                w=True,
            )
            flash("Thank you! We received your request and will confirm it soon.")
    except mysql.connector.Error as x:
        flash("Could not book: " + str(x.msg))
    return redirect(url_for("home") + "#reserve")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = request.form["username"].strip().lower()
        user = USERS.get(u)
        if user and user[0] == request.form["password"]:
            session["role"], session["user"] = user[1], u
            return redirect(url_for("lst", n="reservations"))
        flash("Wrong username or password.")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/<n>")
def lst(n):
    e = get(n)
    s = request.args.get("s", "").strip()
    sql = e["sel"]
    a = ()
    if s:
        sql += f" WHERE {e['search']} LIKE %s"
        a = (f"%{s}%",)
    rows = q(sql + f" ORDER BY {e['pk']}", a)
    stats = [list(q(x, one=True).values())[0] for _, x in e["stats"]]
    return render_template("list.html", n=n, e=e, rows=rows, s=s, stats=stats)


@app.route("/<n>/new")
def new(n):
    return render_template(
        "form.html", n=n, e=get(n), row={}, fk={k: q(v) for k, v in FK.items()}
    )


@app.route("/<n>/edit/<int:i>")
def edit(n, i):
    e = get(n)
    row = (
        q(f"SELECT * FROM {e['t']} WHERE {e['pk']}=%s", (i,), one=True)
        or abort(404)
    )
    return render_template(
        "form.html", n=n, e=e, row=row, fk={k: q(v) for k, v in FK.items()}
    )


@app.route("/<n>/save", methods=["POST"])
def save(n):
    e = get(n)
    f = request.form
    cols = [x[0] for x in e["fields"]]
    v = [f.get(c) or None for c in cols]
    i = f.get("pk")
    try:
        if i:
            q(
                f"UPDATE {e['t']} SET "
                + ",".join(c + "=%s" for c in cols)
                + f" WHERE {e['pk']}=%s",
                v + [i],
                w=True,
            )
        else:
            i = q(
                f"INSERT INTO {e['t']} ({','.join(cols)}) VALUES ({','.join(['%s']*len(cols))})",
                v,
                w=True,
            )
        flash("Saved.")
    except mysql.connector.Error as x:
        flash("Could not save: " + str(x.msg))
        return redirect(request.referrer or url_for("lst", n=n))
    return redirect(url_for("order_detail", i=i) if n == "orders" else url_for("lst", n=n))


@app.route("/<n>/delete/<int:i>", methods=["POST"])
def delete(n, i):
    e = get(n)
    try:
        q(f"DELETE FROM {e['t']} WHERE {e['pk']}=%s", (i,), w=True)
        flash("Deleted.")
    except mysql.connector.Error:
        flash("Can't delete: this record is used by other records.")
    return redirect(url_for("lst", n=n))


@app.route("/orders/<int:i>")
def order_detail(i):
    o = q(E["orders"]["sel"] + " WHERE o.order_id=%s", (i,), one=True) or abort(404)
    items = q(
        "SELECT oi.item_id, m.name, oi.quantity, oi.unit_price, oi.quantity*oi.unit_price AS line FROM order_items oi JOIN menu_items m USING(item_id) WHERE oi.order_id=%s",
        (i,),
    )
    menu = q("SELECT item_id, name, price FROM menu_items ORDER BY category, name")
    return render_template("order.html", o=o, items=items, menu=menu, n="orders")


@app.route("/orders/<int:i>/add", methods=["POST"])
def add_item(i):
    it, qty = request.form["item_id"], int(request.form.get("quantity") or 1)
    if q("SELECT 1 x FROM order_items WHERE order_id=%s AND item_id=%s", (i, it), one=True):
        q(
            "UPDATE order_items SET quantity=quantity+%s WHERE order_id=%s AND item_id=%s",
            (qty, i, it),
            w=True,
        )
    else:
        q(
            "INSERT INTO order_items (order_id,item_id,quantity,unit_price) SELECT %s,item_id,%s,price FROM menu_items WHERE item_id=%s",
            (i, qty, it),
            w=True,
        )
    return redirect(url_for("order_detail", i=i))


@app.route("/orders/<int:i>/remove/<int:it>", methods=["POST"])
def remove_item(i, it):
    q("DELETE FROM order_items WHERE order_id=%s AND item_id=%s", (i, it), w=True)
    return redirect(url_for("order_detail", i=i))


@app.route("/reports")
def reports():
    data = {g: [(t, q(s)) for t, s in L] for g, L in REPORTS.items()}
    return render_template("reports.html", data=data, n="reports")


if __name__ == "__main__":
    app.run(debug=True)