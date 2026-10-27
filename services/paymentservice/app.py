import random
import uuid
from pydantic import BaseModel
from shared.service_template import create_app

app = create_app("paymentservice")


class CreditCardInfo(BaseModel):
    card_number: str
    cvv: str
    expiration_month: int
    expiration_year: int


class ChargeRequest(BaseModel):
    amount: float
    currency: str = "USD"
    credit_card: CreditCardInfo


class ChargeResponse(BaseModel):
    transaction_id: str
    status: str
    amount: float
    currency: str


@app.post("/charge", response_model=ChargeResponse)
async def charge(req: ChargeRequest):
    # Simulated payment gateway
    tx_id = f"tx_{uuid.uuid4().hex[:12]}"
    return ChargeResponse(
        transaction_id=tx_id,
        status="SUCCESS",
        amount=req.amount,
        currency=req.currency,
    )
