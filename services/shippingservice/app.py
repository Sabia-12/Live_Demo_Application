import random
from typing import List
from pydantic import BaseModel
from shared.service_template import create_app

app = create_app("shippingservice")


class Address(BaseModel):
    street_address: str
    city: str
    state: str
    country: str
    zip_code: str


class ShippingQuoteRequest(BaseModel):
    address: Address
    items_count: int


class ShippingQuoteResponse(BaseModel):
    cost_usd: float
    carrier: str
    estimated_days: int


class ShipOrderRequest(BaseModel):
    address: Address
    items_count: int


class ShipOrderResponse(BaseModel):
    tracking_id: str
    carrier: str
    status: str


@app.post("/quote", response_model=ShippingQuoteResponse)
async def get_quote(req: ShippingQuoteRequest):
    # Base fee + per-item charge
    cost = round(5.00 + (req.items_count * 1.50), 2)
    return ShippingQuoteResponse(
        cost_usd=cost,
        carrier="NovaExpress",
        estimated_days=3,
    )


@app.post("/ship", response_model=ShipOrderResponse)
async def ship_order(req: ShipOrderRequest):
    tracking_num = f"NVX{random.randint(10000000, 99999999)}"
    return ShipOrderResponse(
        tracking_id=tracking_num,
        carrier="NovaExpress",
        status="DISPATCHED",
    )
