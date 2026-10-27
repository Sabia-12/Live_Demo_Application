import os
import random
from typing import List
import httpx
from pydantic import BaseModel
from shared.service_template import create_app

app = create_app("recommendationservice")

PRODUCT_SERVICE_URL = os.getenv("PRODUCT_CATALOG_SERVICE_URL", "http://productcatalogservice:8082")


class RecommendationResponse(BaseModel):
    user_id: str
    product_ids: List[str]


@app.get("/recommendations/{user_id}", response_model=RecommendationResponse)
async def get_recommendations(user_id: str):
    product_ids = []
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{PRODUCT_SERVICE_URL}/products")
            if resp.status_code == 200:
                products = resp.json()
                all_ids = [p["id"] for p in products]
                # Pick up to 4 recommendations randomly
                sample_size = min(4, len(all_ids))
                product_ids = random.sample(all_ids, sample_size)
    except Exception:
        # Fallback hardcoded IDs
        product_ids = ["NM001", "NM003", "NM005"]

    return RecommendationResponse(user_id=user_id, product_ids=product_ids)
