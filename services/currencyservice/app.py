from typing import Dict
from fastapi import HTTPException
from pydantic import BaseModel

from shared.service_template import create_app

app = create_app("currencyservice")

# Base currency is USD
CONVERSION_RATES: Dict[str, float] = {
    "USD": 1.0,
    "EUR": 0.92,
    "GBP": 0.79,
    "JPY": 154.5,
    "INR": 83.3,
    "CAD": 1.36,
    "AUD": 1.52,
}


class ConvertRequest(BaseModel):
    from_currency: str = "USD"
    to_currency: str = "USD"
    amount: float


class ConvertResponse(BaseModel):
    from_currency: str
    to_currency: str
    original_amount: float
    converted_amount: float
    rate: float


@app.get("/currencies")
async def list_currencies():
    return list(CONVERSION_RATES.keys())


@app.post("/convert", response_model=ConvertResponse)
async def convert_currency(req: ConvertRequest):
    src = req.from_currency.upper()
    dst = req.to_currency.upper()

    if src not in CONVERSION_RATES or dst not in CONVERSION_RATES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported currency conversion from '{src}' to '{dst}'",
        )

    # Convert through USD as pivot
    amount_in_usd = req.amount / CONVERSION_RATES[src]
    converted = amount_in_usd * CONVERSION_RATES[dst]
    effective_rate = CONVERSION_RATES[dst] / CONVERSION_RATES[src]

    return ConvertResponse(
        from_currency=src,
        to_currency=dst,
        original_amount=req.amount,
        converted_amount=round(converted, 2),
        rate=round(effective_rate, 4),
    )
