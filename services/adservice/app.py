import random
from typing import List, Optional
from pydantic import BaseModel
from shared.service_template import create_app

app = create_app("adservice")

ADS = [
    {
        "redirect_url": "/product/NM001",
        "text": "🎧 Experience crystal clear beats with Quantum Wireless Earbuds! 15% off today.",
    },
    {
        "redirect_url": "/product/NM002",
        "text": "☀️ Never run out of power outdoors! Check out the Solar Portable Charger.",
    },
    {
        "redirect_url": "/product/NM005",
        "text": "⌨️ Upgrade your workspace with the Mechanical Keyboard Pro.",
    },
    {
        "redirect_url": "/product/NM009",
        "text": "🏡 Protect what matters most with the NovaMart Smart Doorbell Cam.",
    },
]


class Ad(BaseModel):
    redirect_url: str
    text: str


@app.get("/ads", response_model=List[Ad])
async def get_ads(context_keys: Optional[str] = None):
    # Return 2 contextual / random ads
    selected = random.sample(ADS, min(2, len(ADS)))
    return [Ad(**ad) for ad in selected]
