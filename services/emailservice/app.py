import logging
from typing import List
from pydantic import BaseModel
from shared.service_template import create_app

logger = logging.getLogger("emailservice")
app = create_app("emailservice")


class OrderItem(BaseModel):
    product_id: str
    quantity: int
    price_usd: float


class OrderConfirmationEmailRequest(BaseModel):
    email: str
    order_id: str
    total_amount: float
    currency: str
    items: List[OrderItem]


@app.post("/send_order_confirmation")
async def send_order_confirmation(req: OrderConfirmationEmailRequest):
    logger.info(
        f"[MOCK EMAIL DISPATCH] Sent to {req.email} for order {req.order_id} "
        f"Total: {req.total_amount} {req.currency} with {len(req.items)} items."
    )
    return {"status": "sent", "email": req.email, "order_id": req.order_id}
