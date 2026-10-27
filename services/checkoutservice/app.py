import logging
import os
import uuid
from typing import List, Optional
import httpx
from fastapi import HTTPException
from pydantic import BaseModel

from shared.service_template import create_app

logger = logging.getLogger("checkoutservice")
app = create_app("checkoutservice")

CART_SERVICE_URL = os.getenv("CART_SERVICE_URL", "http://cartservice:8081")
CATALOG_SERVICE_URL = os.getenv("PRODUCT_CATALOG_SERVICE_URL", "http://productcatalogservice:8082")
CURRENCY_SERVICE_URL = os.getenv("CURRENCY_SERVICE_URL", "http://currencyservice:8083")
SHIPPING_SERVICE_URL = os.getenv("SHIPPING_SERVICE_URL", "http://shippingservice:8087")
PAYMENT_SERVICE_URL = os.getenv("PAYMENT_SERVICE_URL", "http://paymentservice:8086")
EMAIL_SERVICE_URL = os.getenv("EMAIL_SERVICE_URL", "http://emailservice:8088")


class Address(BaseModel):
    street_address: str
    city: str
    state: str
    country: str
    zip_code: str


class CreditCardInfo(BaseModel):
    card_number: str
    cvv: str
    expiration_month: int
    expiration_year: int


class CheckoutRequest(BaseModel):
    user_id: str
    user_currency: str = "USD"
    address: Address
    email: str
    credit_card: CreditCardInfo


class OrderItem(BaseModel):
    product_id: str
    name: str
    quantity: int
    unit_price_usd: float
    total_price_usd: float


class OrderResult(BaseModel):
    order_id: str
    shipping_tracking_id: str
    shipping_cost: float
    total_cost: float
    currency: str
    items: List[OrderItem]


@app.post("/checkout", response_model=OrderResult)
async def checkout(req: CheckoutRequest):
    order_id = str(uuid.uuid4())
    async with httpx.AsyncClient(timeout=8.0) as client:
        # 1. Fetch Cart Items
        cart_resp = await client.get(f"{CART_SERVICE_URL}/cart/{req.user_id}")
        if cart_resp.status_code != 200:
            raise HTTPException(status_code=500, detail="Failed to fetch cart")
        cart_data = cart_resp.json()
        cart_items = cart_data.get("items", [])

        if not cart_items:
            raise HTTPException(status_code=400, detail="Cart is empty")

        # 2. Fetch Product Details & Compute Subtotal
        total_items_count = 0
        subtotal_usd = 0.0
        order_items: List[OrderItem] = []

        for item in cart_items:
            pid = item["product_id"]
            qty = item["quantity"]
            total_items_count += qty

            p_resp = await client.get(f"{CATALOG_SERVICE_URL}/products/{pid}")
            if p_resp.status_code == 200:
                p_data = p_resp.json()
                price = float(p_data.get("price_usd", 10.0))
                name = p_data.get("name", pid)
            else:
                price = 10.0
                name = pid

            item_total = round(price * qty, 2)
            subtotal_usd += item_total
            order_items.append(
                OrderItem(
                    product_id=pid,
                    name=name,
                    quantity=qty,
                    unit_price_usd=price,
                    total_price_usd=item_total,
                )
            )

        # 3. Get Shipping Quote & Ship
        ship_quote_resp = await client.post(
            f"{SHIPPING_SERVICE_URL}/quote",
            json={"address": req.address.model_dump(), "items_count": total_items_count},
        )
        shipping_cost_usd = 5.0
        if ship_quote_resp.status_code == 200:
            shipping_cost_usd = ship_quote_resp.json().get("cost_usd", 5.0)

        ship_resp = await client.post(
            f"{SHIPPING_SERVICE_URL}/ship",
            json={"address": req.address.model_dump(), "items_count": total_items_count},
        )
        tracking_id = "NVX10000000"
        if ship_resp.status_code == 200:
            tracking_id = ship_resp.json().get("tracking_id", tracking_id)

        # 4. Total in USD
        total_usd = round(subtotal_usd + shipping_cost_usd, 2)

        # 5. Currency Conversion (if not USD)
        charge_amount = total_usd
        if req.user_currency.upper() != "USD":
            curr_resp = await client.post(
                f"{CURRENCY_SERVICE_URL}/convert",
                json={
                    "from_currency": "USD",
                    "to_currency": req.user_currency,
                    "amount": total_usd,
                },
            )
            if curr_resp.status_code == 200:
                charge_amount = curr_resp.json().get("converted_amount", total_usd)

        # 6. Payment Processing
        payment_resp = await client.post(
            f"{PAYMENT_SERVICE_URL}/charge",
            json={
                "amount": charge_amount,
                "currency": req.user_currency,
                "credit_card": req.credit_card.model_dump(),
            },
        )
        if payment_resp.status_code != 200:
            raise HTTPException(status_code=500, detail="Payment authorization failed")

        # 7. Empty Cart
        await client.delete(f"{CART_SERVICE_URL}/cart/{req.user_id}")

        # 8. Send Order Confirmation Email
        try:
            await client.post(
                f"{EMAIL_SERVICE_URL}/send_order_confirmation",
                json={
                    "email": req.email,
                    "order_id": order_id,
                    "total_amount": charge_amount,
                    "currency": req.user_currency,
                    "items": [
                        {
                            "product_id": it.product_id,
                            "quantity": it.quantity,
                            "price_usd": it.unit_price_usd,
                        }
                        for it in order_items
                    ],
                },
            )
        except Exception as e:
            logger.warning(f"Could not send email confirmation: {e}")

        return OrderResult(
            order_id=order_id,
            shipping_tracking_id=tracking_id,
            shipping_cost=shipping_cost_usd,
            total_cost=charge_amount,
            currency=req.user_currency,
            items=order_items,
        )
