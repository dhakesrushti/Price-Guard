import asyncio
import re
import time
from playwright.async_api import async_playwright, Page, Browser

# ---------------- CONFIG ----------------
LOCATIONS = {
    "delhi":     "110001",
    "mumbai":    "400001",
    "bangalore": "560001",
}

SITES = {
    "amazon":   "https://www.amazon.in/s?k=",
    "flipkart": "https://www.flipkart.com/search?q=",
    "meesho":   "https://www.meesho.com/search?q=",
}

# ---------------- HELPERS ----------------
def clean_price(text):
    if not text:
        return None
    # Remove currency symbol and commas, then parse
    text = str(text).replace("₹", "").replace(",", "").strip()
    nums = re.findall(r"\d+", text)
    if not nums:
        return None
    # Take only the first number found (avoid joining multiple numbers)
    return int(nums[0])


async def block_resources(route):
    if route.request.resource_type in ["image", "media", "font", "stylesheet"]:
        await route.abort()
    else:
        await route.continue_()


async def fast_goto(page: Page, url: str):
    await page.route("**/*", block_resources)
    await page.goto(url, wait_until="domcontentloaded", timeout=30000)


async def extract_price(page: Page):
    selectors = [
        ".a-price-whole", "#priceblock_ourprice", "#priceblock_dealprice",
        ".a-price .a-offscreen", "span[class*='price']",
    ]
    for sel in selectors:
        try:
            text = await page.locator(sel).first.text_content(timeout=2000)
            price = clean_price(text)
            if price and price > 0:
                return price
        except:
            continue
    return None


# ---------------- INSIGHT FETCHERS ----------------
async def fetch_incognito(browser: Browser, url: str):
    context = await browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
        locale="en-IN", viewport={"width": 1280, "height": 800},
    )
    page = await context.new_page()
    try:
        await fast_goto(page, url)
        await page.wait_for_timeout(1500)
        return await extract_price(page)
    except:
        return None
    finally:
        await context.close()


async def fetch_mobile(browser: Browser, url: str):
    context = await browser.new_context(
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1",
        viewport={"width": 375, "height": 812},
        is_mobile=True, locale="en-IN",
    )
    page = await context.new_page()
    try:
        await fast_goto(page, url)
        await page.wait_for_timeout(1500)
        return await extract_price(page)
    except:
        return None
    finally:
        await context.close()


async def fetch_location(browser: Browser, url: str, pincode: str):
    context = await browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
        locale="en-IN", viewport={"width": 1280, "height": 800},
    )
    page = await context.new_page()
    try:
        await fast_goto(page, url)
        await page.wait_for_timeout(1500)
        return await extract_price(page)
    except:
        return None
    finally:
        await context.close()


# ---------------- SITE FETCHERS ----------------
async def get_amazon_price(browser: Browser, query: str):
    context = await browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
        locale="en-IN", viewport={"width": 1280, "height": 800},
    )
    page = await context.new_page()
    try:
        await fast_goto(page, SITES["amazon"] + query.replace(" ", "+"))
        await page.wait_for_timeout(2000)
        for sel in [".a-price-whole", ".a-price .a-offscreen"]:
            try:
                text = await page.locator(sel).first.text_content(timeout=2000)
                price = clean_price(text)
                if price and price > 0:
                    href  = await page.locator("h2.a-size-mini a").first.get_attribute("href", timeout=2000)
                    title = await page.locator("h2.a-size-mini span").first.text_content(timeout=2000)
                    full_url = f"https://www.amazon.in{href}" if href and href.startswith("/") else href or ""
                    return {"price": price, "url": full_url, "title": (title or "").strip()}
            except:
                continue
    except Exception as e:
        print(f"Amazon error: {e}")
    finally:
        await context.close()
    return {"price": None, "url": SITES["amazon"] + query, "title": ""}


async def get_flipkart_price(browser: Browser, query: str):
    context = await browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
        locale="en-IN", viewport={"width": 1280, "height": 800},
    )
    page = await context.new_page()
    try:
        await fast_goto(page, SITES["flipkart"] + query.replace(" ", "+"))
        await page.wait_for_timeout(2000)
        for sel in ["._30jeq3", "._30jeq3._16Jk6d"]:
            try:
                text = await page.locator(sel).first.text_content(timeout=2000)
                price = clean_price(text)
                if price and price > 0:
                    href  = await page.locator("a._1fQZEK, a.s1Q9rs, a._2rpwqI").first.get_attribute("href", timeout=2000)
                    title = await page.locator("._4rR01T, .s1Q9rs").first.text_content(timeout=2000)
                    full_url = f"https://www.flipkart.com{href}" if href and href.startswith("/") else href or ""
                    return {"price": price, "url": full_url, "title": (title or "").strip()}
            except:
                continue
    except Exception as e:
        print(f"Flipkart error: {e}")
    finally:
        await context.close()
    return {"price": None, "url": SITES["flipkart"] + query, "title": ""}


async def get_meesho_price(browser: Browser, query: str):
    context = await browser.new_context(
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1",
        viewport={"width": 375, "height": 812}, is_mobile=True, locale="en-IN",
    )
    page = await context.new_page()
    try:
        await fast_goto(page, SITES["meesho"] + query.replace(" ", "+"))
        await page.wait_for_timeout(2000)
        for sel in ["h5", "[class*='price']"]:
            try:
                text = await page.locator(sel).first.text_content(timeout=2000)
                price = clean_price(text)
                if price and price > 0:
                    return {"price": price, "url": SITES["meesho"] + query, "title": ""}
            except:
                continue
    except Exception as e:
        print(f"Meesho error: {e}")
    finally:
        await context.close()
    return {"price": None, "url": SITES["meesho"] + query, "title": ""}


# ---------------- MAIN FETCH ----------------
async def fetch_prices(url: str, search_query: str = ""):
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )

        results = await asyncio.gather(
            fetch_incognito(browser, url),
            fetch_mobile(browser, url),
            fetch_location(browser, url, LOCATIONS["delhi"]),
            fetch_location(browser, url, LOCATIONS["mumbai"]),
            fetch_location(browser, url, LOCATIONS["bangalore"]),
            get_amazon_price(browser, search_query),
            get_flipkart_price(browser, search_query),
            get_meesho_price(browser, search_query),
            return_exceptions=True,
        )

        await browser.close()

    def sp(r): return r if isinstance(r, (int, float)) else None
    def ss(r): return r if isinstance(r, dict) else {"price": None, "url": "", "title": ""}

    return {
        "insights": {
            "incognito": sp(results[0]),
            "mobile":    sp(results[1]),
            "delhi":     sp(results[2]),
            "mumbai":    sp(results[3]),
            "bangalore": sp(results[4]),
        },
        "sites": {
            "amazon":   ss(results[5]),
            "flipkart": ss(results[6]),
            "meesho":   ss(results[7]),
        },
    }


# ---------------- ANALYSIS ----------------
def analyze_fetch_output(fetch_result, user_price_raw=None):
    insights = fetch_result.get("insights", {})
    sites    = fetch_result.get("sites", {})

    user_price = clean_price(str(user_price_raw)) if user_price_raw else None
    base_price = user_price or insights.get("incognito")

    # ── Cross-site comparison ──
    valid_sites = {k: v["price"] for k, v in sites.items() if v.get("price")}
    best_site   = min(valid_sites, key=valid_sites.get) if valid_sites else None
    best_site_price = valid_sites[best_site] if best_site else None

    comparison = []
    for site, data in sites.items():
        comparison.append({
            "site":  site.capitalize(),
            "price": data["price"],
            "url":   data["url"],
            "title": data.get("title", ""),
        })
    comparison.sort(key=lambda x: x["price"] if x["price"] else float("inf"))

    # ── Device insights ──
    device_insights = []
    incognito_price = insights.get("incognito")
    mobile_price    = insights.get("mobile")

    if base_price and incognito_price:
        diff = base_price - incognito_price
        device_insights.append({
            "label": "Desktop (incognito)",
            "icon":  "🖥️",
            "price": incognito_price,
            "diff":  diff,
            "saves": diff > 10,
            "tip":   "Open in incognito to save." if diff > 10 else "No difference in incognito.",
        })

    if base_price and mobile_price:
        diff = base_price - mobile_price
        device_insights.append({
            "label": "Mobile browser",
            "icon":  "📱",
            "price": mobile_price,
            "diff":  diff,
            "saves": diff > 10,
            "tip":   "Switch to mobile to save." if diff > 10 else "No mobile discount.",
        })

    # ── Location insights ──
    location_insights = []
    for city in ["delhi", "mumbai", "bangalore"]:
        city_price = insights.get(city)
        if city_price and base_price:
            diff = base_price - city_price
            location_insights.append({
                "label": city.capitalize(),
                "icon":  "📍",
                "price": city_price,
                "diff":  diff,
                "saves": diff > 10,
                "tip":   f"Cheaper for {city.capitalize()} users." if diff > 10 else f"Same price in {city.capitalize()}.",
            })

    # ── Overall verdict ──
    all_prices = list(valid_sites.values())
    all_insight_prices = [i["price"] for i in device_insights + location_insights if i["price"]]
    all_prices += all_insight_prices
    best_overall = min(all_prices) if all_prices else None

    deviation = None
    if user_price and best_overall and best_overall > 0:
        deviation = round(((user_price - best_overall) / best_overall) * 100, 2)

    if deviation is None:   label = "Unavailable"
    elif deviation < 5:     label = "Fair"
    elif deviation <= 15:   label = "Slightly Inflated"
    else:                   label = "Highly Inflated"

    max_saving = (user_price - best_overall) if user_price and best_overall and user_price > best_overall else 0

    suggestion = "You're getting a fair price."
    if best_site and user_price and best_site_price and user_price > best_site_price:
        suggestion = f"Buy on {best_site.capitalize()} to save ₹{user_price - best_site_price:,}."
    elif device_insights:
        best_dev = min(device_insights, key=lambda x: x["price"])
        if base_price and best_dev["price"] < base_price:
            suggestion = best_dev["tip"]

    return {
        "user_price":        user_price,
        "best_price":        best_overall,
        "best_site":         best_site.capitalize() if best_site else "NA",
        "best_site_price":   best_site_price,
        "deviation":         deviation,
        "label":             label,
        "max_saving":        max_saving,
        "comparison":        comparison,
        "device_insights":   device_insights,
        "location_insights": location_insights,
        "reason":            f"Lowest price found on {best_site.capitalize()}." if best_site else "Could not fetch cross-site prices.",
        "suggestion":        suggestion,
    }


# ---------------- MAIN ----------------
if __name__ == "__main__":
    import sys
    url   = sys.argv[1] if len(sys.argv) > 1 else "https://www.amazon.in/dp/B0BPCR7K7F"
    query = sys.argv[2] if len(sys.argv) > 2 else "MuscleBlaze Whey Protein"
    start = time.time()
    fetched  = asyncio.run(fetch_prices(url, query))
    analysis = analyze_fetch_output(fetched, user_price_raw="3199")
    print("\n--- INSIGHTS ---"); print(fetched["insights"])
    print("\n--- SITES ---")
    for s, d in fetched["sites"].items(): print(f"  {s}: ₹{d['price']}")
    print("\n--- ANALYSIS ---"); print(analysis)
    print(f"\n⏱ Time: {round(time.time() - start, 2)}s")
