import os
import uuid
from pathlib import Path
from typing import Optional
import httpx
from fastapi import Form, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from shared.service_template import create_app

app = create_app("frontend")

BASE_DIR = Path(__file__).parent
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")

# Microservice Upstream/Downstream endpoints
PRODUCT_SERVICE_URL = os.getenv("PRODUCT_CATALOG_SERVICE_URL", "http://productcatalogservice:8082")
CURRENCY_SERVICE_URL = os.getenv("CURRENCY_SERVICE_URL", "http://currencyservice:8083")
CART_SERVICE_URL = os.getenv("CART_SERVICE_URL", "http://cartservice:8081")
RECOMMENDATION_SERVICE_URL = os.getenv("RECOMMENDATION_SERVICE_URL", "http://recommendationservice:8085")
SHIPPING_SERVICE_URL = os.getenv("SHIPPING_SERVICE_URL", "http://shippingservice:8087")
CHECKOUT_SERVICE_URL = os.getenv("CHECKOUT_SERVICE_URL", "http://checkoutservice:8084")
AD_SERVICE_URL = os.getenv("AD_SERVICE_URL", "http://adservice:8089")

def _get_user_id(request: Request) -> tuple[str, bool]:
    uid = request.cookies.get("user_id")
    if uid:
        return uid, False
    return uuid.uuid4().hex, True


def _attach_user_cookie(response, user_id: str, is_new: bool):
    if is_new:
        response.set_cookie(key="user_id", value=user_id, max_age=86400 * 30)
    return response


async def get_currency_rate(client: httpx.AsyncClient, target_currency: str) -> float:
    if target_currency.upper() == "USD":
        return 1.0
    try:
        resp = await client.post(
            f"{CURRENCY_SERVICE_URL}/convert",
            json={"from_currency": "USD", "to_currency": target_currency, "amount": 1.0},
        )
        if resp.status_code == 200:
            return resp.json().get("rate", 1.0)
    except Exception:
        pass
    return 1.0


async def get_banner_ad(client: httpx.AsyncClient) -> Optional[dict]:
    try:
        resp = await client.get(f"{AD_SERVICE_URL}/ads")
        if resp.status_code == 200:
            ads = resp.json()
            if ads:
                return ads[0]
    except Exception:
        pass
    return None


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    curr = request.cookies.get("user_currency", "USD")
    user_id, is_new_user = _get_user_id(request)
    async with httpx.AsyncClient(timeout=4.0) as client:
        rate = await get_currency_rate(client, curr)
        banner = await get_banner_ad(client)

        # 1. Fetch Products
        products = []
        try:
            resp = await client.get(f"{PRODUCT_SERVICE_URL}/products")
            if resp.status_code == 200:
                products = resp.json()
                for p in products:
                    p["display_price"] = f"{p['price_usd'] * rate:.2f}"
        except Exception:
            pass

        # 2. Recommendations
        recommendations = []
        try:
            rec_resp = await client.get(f"{RECOMMENDATION_SERVICE_URL}/recommendations/{user_id}")
            if rec_resp.status_code == 200:
                rec_ids = rec_resp.json().get("product_ids", [])
                recommendations = [p for p in products if p["id"] in rec_ids][:3]
        except Exception:
            pass

    response = templates.TemplateResponse(
        request=request,
        name="home.html",
        context={
            "products": products,
            "recommendations": recommendations,
            "current_currency": curr,
            "banner_ad": banner,
        },
    )
    return _attach_user_cookie(response, user_id, is_new_user)


@app.get("/product/{product_id}", response_class=HTMLResponse)
async def product_detail(request: Request, product_id: str):
    curr = request.cookies.get("user_currency", "USD")
    async with httpx.AsyncClient(timeout=4.0) as client:
        rate = await get_currency_rate(client, curr)
        banner = await get_banner_ad(client)

        resp = await client.get(f"{PRODUCT_SERVICE_URL}/products/{product_id}")
        if resp.status_code != 200:
            raise HTTPException(status_code=404, detail="Product not found")
        product = resp.json()
        display_price = f"{product['price_usd'] * rate:.2f}"

    return templates.TemplateResponse(
        request=request,
        name="product.html",
        context={
            "product": product,
            "display_price": display_price,
            "current_currency": curr,
            "banner_ad": banner,
        },
    )


@app.post("/cart")
async def add_to_cart(request: Request, product_id: str = Form(...), quantity: int = Form(1)):
    user_id, is_new_user = _get_user_id(request)
    async with httpx.AsyncClient(timeout=4.0) as client:
        await client.post(
            f"{CART_SERVICE_URL}/cart/items",
            json={"user_id": user_id, "item": {"product_id": product_id, "quantity": quantity}},
        )
    response = RedirectResponse(url="/cart", status_code=status.HTTP_303_SEE_OTHER)
    return _attach_user_cookie(response, user_id, is_new_user)


@app.get("/cart", response_class=HTMLResponse)
async def view_cart(request: Request):
    curr = request.cookies.get("user_currency", "USD")
    user_id, is_new_user = _get_user_id(request)
    items = []
    total_usd = 0.0

    async with httpx.AsyncClient(timeout=4.0) as client:
        rate = await get_currency_rate(client, curr)
        banner = await get_banner_ad(client)

        try:
            c_resp = await client.get(f"{CART_SERVICE_URL}/cart/{user_id}")
            if c_resp.status_code == 200:
                cart_items = c_resp.json().get("items", [])
                for it in cart_items:
                    p_resp = await client.get(f"{PRODUCT_SERVICE_URL}/products/{it['product_id']}")
                    if p_resp.status_code == 200:
                        p_data = p_resp.json()
                        unit_p = p_data.get("price_usd", 10.0)
                        subtotal = unit_p * it["quantity"]
                        total_usd += subtotal
                        items.append(
                            {
                                "id": it["product_id"],
                                "name": p_data.get("name", it["product_id"]),
                                "quantity": it["quantity"],
                                "display_unit_price": f"{unit_p * rate:.2f}",
                                "display_total_price": f"{subtotal * rate:.2f}",
                            }
                        )
        except Exception:
            pass

    response = templates.TemplateResponse(
        request=request,
        name="cart.html",
        context={
            "items": items,
            "total_display": f"{total_usd * rate:.2f}",
            "current_currency": curr,
            "banner_ad": banner,
        },
    )
    return _attach_user_cookie(response, user_id, is_new_user)


@app.post("/cart/empty")
async def empty_cart(request: Request):
    user_id, is_new_user = _get_user_id(request)
    async with httpx.AsyncClient(timeout=4.0) as client:
        await client.delete(f"{CART_SERVICE_URL}/cart/{user_id}")
    response = RedirectResponse(url="/cart", status_code=status.HTTP_303_SEE_OTHER)
    return _attach_user_cookie(response, user_id, is_new_user)


@app.get("/checkout", response_class=HTMLResponse)
async def checkout_page(request: Request):
    curr = request.cookies.get("user_currency", "USD")
    async with httpx.AsyncClient(timeout=4.0) as client:
        banner = await get_banner_ad(client)
    return templates.TemplateResponse(
        request=request,
        name="checkout.html",
        context={"current_currency": curr, "banner_ad": banner},
    )


@app.post("/checkout", response_class=HTMLResponse)
async def process_checkout(
    request: Request,
    email: str = Form(...),
    street_address: str = Form(...),
    city: str = Form(...),
    state: str = Form(...),
    zip_code: str = Form(...),
    country: str = Form(...),
    card_number: str = Form(...),
    expiration_month: int = Form(...),
    expiration_year: int = Form(...),
    cvv: str = Form(...),
):
    curr = request.cookies.get("user_currency", "USD")
    user_id, is_new_user = _get_user_id(request)
    payload = {
        "user_id": user_id,
        "user_currency": curr,
        "email": email,
        "address": {
            "street_address": street_address,
            "city": city,
            "state": state,
            "zip_code": zip_code,
            "country": country,
        },
        "credit_card": {
            "card_number": card_number,
            "cvv": cvv,
            "expiration_month": expiration_month,
            "expiration_year": expiration_year,
        },
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        banner = await get_banner_ad(client)
        resp = await client.post(f"{CHECKOUT_SERVICE_URL}/checkout", json=payload)
        if resp.status_code != 200:
            detail = "Checkout processing failed"
            try:
                detail = resp.json().get("detail", detail)
            except Exception:
                pass
            raise HTTPException(
                status_code=resp.status_code if 400 <= resp.status_code < 500 else 500,
                detail=detail,
            )
        order_data = resp.json()

    response = templates.TemplateResponse(
        request=request,
        name="confirmation.html",
        context={"order": order_data, "current_currency": curr, "banner_ad": banner},
    )
    return _attach_user_cookie(response, user_id, is_new_user)


@app.post("/set_currency")
async def set_currency(currency: str = Form(...)):
    response = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(key="user_currency", value=currency.upper(), max_age=86400 * 30)
    return response
