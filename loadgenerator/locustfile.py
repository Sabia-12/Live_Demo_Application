import random
from locust import HttpUser, task, between

PRODUCTS = [
    "NM001", "NM002", "NM003", "NM004", "NM005",
    "NM006", "NM007", "NM008", "NM009"
]

CURRENCIES = ["USD", "EUR", "GBP", "JPY", "INR"]


class NovaMartShopper(HttpUser):
    # Think time between requests (1 to 3 seconds for continuous realistic load)
    wait_time = between(1.0, 3.0)

    @task(10)
    def index(self):
        """Browse storefront homepage."""
        self.client.get("/")

    @task(6)
    def view_product(self):
        """Browse a random product detail page."""
        pid = random.choice(PRODUCTS)
        self.client.get(f"/product/{pid}")

    @task(4)
    def add_to_cart(self):
        """Add product to shopping cart."""
        pid = random.choice(PRODUCTS)
        self.client.post("/cart", data={"product_id": pid, "quantity": random.randint(1, 3)})

    @task(3)
    def view_cart(self):
        """View items in cart."""
        self.client.get("/cart")

    @task(2)
    def change_currency(self):
        """Switch currency view."""
        curr = random.choice(CURRENCIES)
        self.client.post("/set_currency", data={"currency": curr})

    @task(2)
    def checkout_flow(self):
        """Complete an order checkout."""
        # 1. Ensure current user's cart has at least one item
        pid = random.choice(PRODUCTS)
        self.client.post("/cart", data={"product_id": pid, "quantity": 1})

        # 2. View checkout page
        self.client.get("/checkout")

        # 3. Complete order submission
        self.client.post(
            "/checkout",
            data={
                "email": f"locust_user_{random.randint(100, 999)}@novamart.io",
                "street_address": "100 Infinite Loop",
                "city": "Cupertino",
                "state": "CA",
                "zip_code": "95014",
                "country": "USA",
                "card_number": "4111-2222-3333-4444",
                "expiration_month": 10,
                "expiration_year": 2028,
                "cvv": "999",
            },
        )
