import json
import os
from pathlib import Path
from typing import List, Optional
from fastapi import HTTPException
from pydantic import BaseModel

from shared.service_template import create_app

app = create_app("productcatalogservice")

PRODUCTS_FILE = Path(__file__).parent / "products.json"


class Product(BaseModel):
    id: str
    name: str
    description: str
    picture: str
    price_usd: float
    categories: List[str]


def _load_products() -> List[dict]:
    if not PRODUCTS_FILE.exists():
        return []
    with open(PRODUCTS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


@app.get("/products", response_model=List[Product])
async def list_products(query: Optional[str] = None):
    products = _load_products()
    if query:
        q = query.lower()
        products = [p for p in products if q in p["name"].lower() or q in p["description"].lower()]
    return products


@app.get("/products/{product_id}", response_model=Product)
async def get_product(product_id: str):
    products = _load_products()
    for p in products:
        if p["id"] == product_id:
            return p
    raise HTTPException(status_code=404, detail="Product not found")
