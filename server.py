import asyncio
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from analyze import fetch_prices, analyze_fetch_output, clean_price

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ProductInput(BaseModel):
    title: str
    price: str
    url: str
    site: str = "unknown"
    searchQuery: str = ""


@app.post("/analyze")
async def analyze_product(input_data: ProductInput):
    try:
        query = input_data.searchQuery or input_data.title
        fetched = await fetch_prices(input_data.url, query)

        # Inject current page price directly for the current site
        current_site = input_data.site.lower()
        user_price = clean_price(input_data.price)
        if current_site in fetched["sites"] and user_price:
            fetched["sites"][current_site]["price"] = user_price
            fetched["sites"][current_site]["url"]   = input_data.url

        result = analyze_fetch_output(fetched, user_price_raw=input_data.price)
        return result
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)
