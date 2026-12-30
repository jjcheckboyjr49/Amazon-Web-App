"""Maple Market: browse real eBay listings, "order" without buying anything.

Run:   python maple_market.py     then open http://localhost:8000
Keys:  set EBAY_APP_ID and EBAY_CERT_ID (Sandbox or Production keyset).
       Without them the app shows sample items.
"""
import streamlit as st

st.title("My Phone App")

name = st.text_input("Enter your name")

if st.button("Submit"):
    st.write(f"Hello, {name}!")
import base64, json, os, time, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

APP_ID = os.environ.get("EBAY_APP_ID")
CERT_ID = os.environ.get("EBAY_CERT_ID")
API = "https://api.sandbox.ebay.com" if "-SBX-" in (APP_ID or "") else "https://api.ebay.com"
token = {"value": None, "expires": 0}

SAMPLES = [
    {"title": "Soft knit cardigan", "price": "24.99", "image": "", "rating": 4.8, "date": None},
    {"title": "Large print crossword book", "price": "8.50", "image": "", "rating": 4.8, "date": None},
    {"title": "Bird feeder for window", "price": "17.00", "image": "", "rating": 4.8, "date": None},
    {"title": "Ceramic tea mug set", "price": "21.95", "image": "", "rating": 4.8, "date": None},
]


def get_token():
    if time.time() < token["expires"]:
        return token["value"]
    auth = base64.b64encode(f"{APP_ID}:{CERT_ID}".encode()).decode()
    body = urllib.parse.urlencode({
        "grant_type": "client_credentials",
        "scope": "https://api.ebay.com/oauth/api_scope",
    }).encode()
    req = urllib.request.Request(API + "/identity/v1/oauth2/token", body, {
        "Authorization": "Basic " + auth,
        "Content-Type": "application/x-www-form-urlencoded",
    })
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.load(r)
    token.update(value=data["access_token"],
                 expires=time.time() + data["expires_in"] - 60)
    return token["value"]


def stars(item):
    pct = item.get("seller", {}).get("feedbackPercentage")
    return float(pct) / 20 if pct else None


def arrival(item):
    for option in item.get("shippingOptions", []):
        if option.get("maxEstimatedDeliveryDate"):
            return option["maxEstimatedDeliveryDate"]
    return None


def search(query, zip_code=""):
    if not (APP_ID and CERT_ID):
        return [s for s in SAMPLES if query.lower() in s["title"].lower()] or SAMPLES
    params = urllib.parse.urlencode(
        {"q": query, "limit": 24, "filter": "buyingOptions:{FIXED_PRICE}"})
    req = urllib.request.Request(
        f"{API}/buy/browse/v1/item_summary/search?{params}",
        headers={"Authorization": "Bearer " + get_token(),
                 "X-EBAY-C-MARKETPLACE-ID": "EBAY_US"})
    if len(zip_code) == 5 and zip_code.isdigit():
        req.add_header("X-EBAY-C-ENDUSERCTX",
                       "contextualLocation=" + urllib.parse.quote(f"country=US,zip={zip_code}", safe=""))
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.load(r)
    return [{"title": i["title"],
             "price": i.get("price", {}).get("value", "0"),
             "image": i.get("image", {}).get("imageUrl", ""),
             "rating": stars(i), "date": arrival(i)}
            for i in data.get("itemSummaries", [])]


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Maple Market</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;700&display=swap">
<style>
body{margin:0;font:20px/1.4 Verdana,sans-serif;background:#f3f6f5;color:#14302c}
header{background:#14524a;color:#fff;padding:16px;display:flex;flex-wrap:wrap;gap:12px;align-items:center}
h1{margin:0;font:700 30px Georgia,serif}
form{display:flex;flex:1;min-width:240px}
input{flex:1;min-width:0;font:inherit;padding:12px;border:0;border-radius:8px 0 0 8px}
button{font:inherit;font-weight:700;padding:12px 18px;border:0;border-radius:8px;background:#f2c14e;color:#14302c;cursor:pointer}
form button{border-radius:0 8px 8px 0}
main{padding:16px;display:grid;gap:16px;grid-template-columns:repeat(auto-fill,minmax(230px,1fr))}
article{background:#fff;border-radius:10px;padding:14px;display:flex;flex-direction:column;gap:8px}
article img,.blank{width:100%;height:200px;object-fit:contain;background:#e4ecea}
article p{margin:0}
article button{margin-top:auto}
.stars{color:#a86400}
strong{font-size:26px}
.wide{grid-column:1/-1}
header{background:#121921}
header button,form button{background:none;color:#fff;border-radius:8px;padding:8px 12px;display:flex;align-items:center;gap:6px}
input{border-radius:8px}
h1 img{display:block;height:48px;max-width:200px;object-fit:contain}
dialog{border:0;border-radius:10px;padding:20px;max-width:90vw}
dialog input{border:1px solid #777;width:100%;box-sizing:border-box;margin:10px 0}
.ctl{margin-top:auto}
.ctl>button{width:100%}
.step{display:flex;justify-content:space-between;align-items:center;gap:6px;background:#fff;color:#000;border:2px solid #121921;border-radius:8px}
.step button{background:none;color:#000;margin:0;padding:8px 12px;display:flex}
#side{position:fixed;right:0;top:0;bottom:0;width:240px;box-sizing:border-box;overflow:auto;background:#fff;border-left:2px solid #121921;padding:12px}
#side div.row{border-bottom:1px solid #ccc;padding:10px 0;font-size:16px}
#side img{width:100%;height:90px;object-fit:contain}
body.open{padding-right:240px}
@media(max-width:700px){#side{top:auto;left:0;width:auto;max-height:40vh;border-top:2px solid #121921}body.open{padding:0 0 40vh}}
html{-webkit-text-size-adjust:100%;text-size-adjust:100%;-webkit-font-smoothing:antialiased;-moz-osx-font-smoothing:grayscale;text-rendering:optimizeLegibility}
body,button,input,dialog{font-family:Inter,sans-serif;font-size:13px;line-height:18px;font-weight:400;letter-spacing:0}
h1,h2,.title{font-family:inherit;font-size:16px;line-height:22px;font-weight:400}
input{font-size:16px;line-height:22px}
a{font-size:13px;line-height:18px;font-weight:400}
.stars,.meta{font-size:12px;line-height:16px}
b{font-size:13px;line-height:18px;font-weight:700}
.price{font-size:25px;line-height:30px}
.price .cur{font-size:14px}
.price .dec{font-size:12px}
.price span{vertical-align:top}
#side{text-align:center}
#side>b{display:block}
#side>.price{margin:2px 0 8px}
#side>button{display:block;margin:0 auto 8px;background:#121921;color:#fff}
main.cart{grid-template-columns:minmax(0,1fr) 180px;align-items:start}
.list{display:flex;flex-direction:column;gap:12px}
.list .ctl{margin:0;max-width:240px}
.opts{display:flex;flex-wrap:wrap;gap:14px}
.opts button{background:none;padding:6px 0;color:#0b5cad;text-decoration:underline}
.buy{background:#fff;border-radius:10px;padding:12px;text-align:center}
.buy button{width:100%;padding:8px}
@media(max-width:600px){main.cart{grid-template-columns:minmax(0,1fr) 120px;gap:8px}}
</style></head><body>
<header><h1><img src="logo.png" alt="Maple Market" onerror="this.replaceWith(this.alt)"></h1>
<button id="locBtn"></button>
<form id="f"><input id="q" aria-label="Search the store" placeholder="What are you looking for?"><button>Search</button></form>
<button id="cartBtn" aria-label="Cart"><svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 3h3l3 12h10l3-8H6"/><circle cx="9" cy="20" r="1.5"/><circle cx="17" cy="20" r="1.5"/></svg><span id="n">0</span></button><button id="ordersBtn">My orders</button></header>
<dialog id="d"><form method="dialog"><label for="loc">City or ZIP code for delivery</label><input id="loc"><button style="background:#121921">Save</button></form></dialog>
<main id="m"></main>
<aside id="side" hidden></aside>
<script>
const $ = id => document.getElementById(id);
const load = k => { try { return JSON.parse(localStorage.getItem(k)) || [] } catch { return [] } };
const save = (k, v) => localStorage.setItem(k, JSON.stringify(v));
let cart = load("cart");

function el(tag, text, cls) {
  const e = document.createElement(tag);
  if (text) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}
const key = i => [i.title, i.price, i.image].join("|");
const qty = k => cart.filter(i => key(i) === k).length;
const unique = list => [...new Map(list.map(i => [key(i), i])).values()];
const money = list => "$" + list.reduce((s, i) => s + Number(i.price), 0).toFixed(2);
let inCart = false;
const TRASH = '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7M14 10v7"/></svg>';

function fill(box, item) {
  const n = qty(key(item));
  if (!n) {
    const b = el("button", "Add to cart");
    b.onclick = () => { cart.push(item); update(); };
    return box.replaceChildren(b);
  }
  const row = el("div", "", "step"), less = el("button"), more = el("button", "+");
  less.innerHTML = TRASH;
  less.setAttribute("aria-label", "Remove one");
  more.setAttribute("aria-label", "Add one");
  less.onclick = () => { cart.splice(cart.findIndex(i => key(i) === key(item)), 1); update(); };
  more.onclick = () => { cart.push(item); update(); };
  row.append(less, el("span", n + " in cart"), more);
  box.replaceChildren(row);
}
function control(item) {
  const box = el("div", "", "ctl");
  box.item = item;
  fill(box, item);
  return box;
}
function side() {
  const s = $("side");
  s.hidden = !cart.length || inCart;
  document.body.classList.toggle("open", !s.hidden);
  const rows = unique(cart).map(item => {
    const r = el("div", "", "row");
    if (item.image) { const i = el("img"); i.src = item.image; i.alt = ""; r.append(i); }
    r.append(el("div", item.title, "title"), price(item.price), control(item));
    return r;
  });
  const go = el("button", "Go to cart");
  go.onclick = showCart;
  s.replaceChildren(el("b", "Subtotal"), price(cart.reduce((s, i) => s + Number(i.price), 0)), go, ...rows);
}
function update() {
  count();
  if (inCart) return showCart();
  document.querySelectorAll("main .ctl").forEach(b => fill(b, b.item));
  side();
}
function price(v) {
  const [whole, dec] = Number(v).toFixed(2).split(".");
  const p = el("div", "", "price");
  p.append(el("span", "$", "cur"), el("span", whole), el("span", "." + dec, "dec"));
  return p;
}
function arrives(date) {
  if (!date) return el("p", "Delivery date not listed", "meta");
  const p = el("p", "Estimated delivery ");
  p.append(el("b", new Date(date).toLocaleDateString("en-US", {month: "short", day: "numeric", timeZone: "UTC"})));
  return p;
}
function card(item, shop) {
  const a = el("article");
  if (item.image) { const i = el("img"); i.src = item.image; i.alt = ""; a.append(i); }
  else a.append(el("div", "", "blank"));
  const n = Math.round(item.rating || 0);
  const stars = item.rating ? "\u2605".repeat(n) + "\u2606".repeat(5 - n) + " " + item.rating.toFixed(1) + " seller rating" : "No rating yet";
  a.append(el("p", item.title, "title"), el("p", stars, "stars"), price(item.price), arrives(item.date));
  if (shop) a.append(control(item));
  return a;
}
function count() { $("n").textContent = cart.length; save("cart", cart); }

async function find(q) {
  inCart = false; side(); $("m").className = "";
  $("m").replaceChildren(el("p", "Searching...", "wide"));
  try {
    const r = await fetch("/search?q=" + encodeURIComponent(q) + "&zip=" + encodeURIComponent(getLoc()));
    if (!r.ok) throw 0;
    const items = await r.json();
    $("m").replaceChildren(...items.map(it => card(it, true)));
    side();
    if (!items.length) $("m").append(el("p", "Nothing found. Try another word.", "wide"));
  } catch { $("m").replaceChildren(el("p", "The store could not load. Please try again.", "wide")); }
}
function showCart() {
  inCart = true; side();
  $("m").className = "cart";
  const title = el("h2", "Shopping cart", "wide");
  if (!cart.length) return $("m").replaceChildren(title, el("p", "Your cart is empty.", "wide"));
  const list = el("div", "", "list"), extra = el("div", "", "list");
  list.append(...unique(cart).map(item => {
    const a = card(item, true), opts = el("div", "", "opts");
    const option = (label, action) => { const b = el("button", label); b.onclick = () => action(b); opts.append(b); };
    option("Delete", () => { cart = cart.filter(i => key(i) !== key(item)); update(); });
    option("Compare with similar items", () => compare(item, extra));
    option("Share", b => share(item, b));
    a.append(opts);
    return a;
  }), extra);
  const buy = el("div", "", "buy"), go = el("button", "Place order");
  go.onclick = () => {
    save("orders", [{date: new Date().toLocaleDateString(), items: cart}, ...load("orders")]);
    cart = []; count(); inCart = false; $("m").className = "";
    $("m").replaceChildren(el("p", "Your order is in. Nothing was charged.", "wide"));
  };
  buy.append(el("b", "Subtotal"), price(cart.reduce((s, i) => s + Number(i.price), 0)), go);
  $("m").replaceChildren(title, list, buy);
}
async function share(item, b) {
  const text = item.title + " - $" + Number(item.price).toFixed(2);
  try {
    if (navigator.share) await navigator.share({text});
    else { await navigator.clipboard.writeText(text); b.textContent = "Copied"; }
  } catch (e) { if (e.name !== "AbortError") b.textContent = "Sharing is not available here"; }
}
async function compare(item, box) {
  box.replaceChildren(el("p", "Searching..."));
  try {
    const q = item.title.split(" ").slice(0, 4).join(" ");
    const r = await fetch("/search?q=" + encodeURIComponent(q) + "&zip=" + encodeURIComponent(getLoc()));
    if (!r.ok) throw 0;
    const found = (await r.json()).filter(i => key(i) !== key(item)).slice(0, 3);
    box.replaceChildren(el("h2", found.length ? "Similar items" : "No similar items found"), ...found.map(i => card(i, true)));
  } catch { box.replaceChildren(el("p", "Could not load similar items. Please try again.")); }
}
$("f").onsubmit = e => { e.preventDefault(); find($("q").value.trim() || "gifts"); };
$("cartBtn").onclick = showCart;
$("ordersBtn").onclick = () => {
  inCart = false; side(); $("m").className = "";
  const list = load("orders").flatMap(o => [el("h2", "Ordered " + o.date, "wide"), ...unique(o.items).map(i => { const c = card(i); c.append(el("p", "Quantity " + o.items.filter(x => key(x) === key(i)).length, "meta")); return c; })]);
  $("m").replaceChildren(...(list.length ? list : [el("p", "No orders yet.", "wide")]));
};
const getLoc = () => { try { return localStorage.getItem("loc") || "" } catch { return "" } };
const showLoc = v => $("locBtn").textContent = "\ud83d\udccd Deliver to " + (v || "set location");
showLoc(getLoc());
$("locBtn").onclick = () => $("d").showModal();
$("d").onclose = () => { const v = $("loc").value.trim(); if (!v) return; try { localStorage.setItem("loc", v) } catch {} showLoc(v); };
count(); find("gifts");
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        status, kind, body = 200, "text/html; charset=utf-8", PAGE
        if url.path == "/logo.png":
            logo = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo.png")
            if not os.path.exists(logo):
                return self.send_error(404)
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.end_headers()
            with open(logo, "rb") as f:
                self.wfile.write(f.read())
            return
        if url.path == "/search":
            q = urllib.parse.parse_qs(url.query).get("q", ["gifts"])[0]
            zip_code = urllib.parse.parse_qs(url.query).get("zip", [""])[0]
            kind = "application/json"
            try:
                body = json.dumps(search(q, zip_code))
            except Exception as e:
                print("eBay error:", e)
                status, body = 502, "[]"
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.end_headers()
        self.wfile.write(body.encode())


if __name__ == "__main__":
    print("Open http://localhost:8000" + ("" if APP_ID and CERT_ID else "  (sample items: no eBay keys set)"))
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
