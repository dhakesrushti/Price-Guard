// content.js — Extracts product data from multiple e-commerce sites

function detectSite() {
  const host = window.location.hostname;
  if (host.includes("amazon"))   return "amazon";
  if (host.includes("flipkart")) return "flipkart";
  if (host.includes("meesho"))   return "meesho";
  if (host.includes("myntra"))   return "myntra";
  if (host.includes("snapdeal")) return "snapdeal";
  return "unknown";
}

function extractTitle() {
  const site = detectSite();
  const selectors = {
    amazon:   ["#productTitle", "h1.a-size-large"],
    flipkart: [".B_NuCI", "h1.yhB1nd", "span.B_NuCI"],
    meesho:   ["h1", ".product-title"],
    myntra:   ["h1.pdp-title", ".pdp-name"],
    snapdeal: ["h1.pdp-e-i-head", "h1"],
  };
  const list = selectors[site] || ["h1"];
  for (const sel of list) {
    const el = document.querySelector(sel);
    if (el && el.innerText.trim()) return el.innerText.trim();
  }
  return document.querySelector("h1")?.innerText.trim() || "";
}

function extractPrice() {
  const site = detectSite();
  const priceRegex = /₹\s?[\d,]+(\.\d{1,2})?/;
  const selectors = {
    amazon:   [".a-price-whole", "#priceblock_ourprice", "#priceblock_dealprice", ".a-price .a-offscreen"],
    flipkart: ["._30jeq3._16Jk6d", "._30jeq3", ".CEmiEU"],
    meesho:   ["h4", ".product-price", "[class*='price']"],
    myntra:   [".pdp-price strong", ".pdp-mrp", "[class*='price']"],
    snapdeal: [".payBlkBig", ".product-price", "[class*='price']"],
  };
  const list = selectors[site] || ["[class*='price']"];
  for (const sel of list) {
    const el = document.querySelector(sel);
    if (el) {
      const text = el.innerText || el.textContent || "";
      const match = text.match(priceRegex);
      if (match) return match[0].replace(/\s/, "");
    }
  }
  const meta = document.querySelector('meta[property="product:price:amount"], meta[itemprop="price"]');
  if (meta) {
    const val = meta.getAttribute("content");
    if (val) return `₹${parseFloat(val).toLocaleString("en-IN")}`;
  }
  const match = (document.body.innerText || "").match(priceRegex);
  return match ? match[0].replace(/\s/, "") : "";
}

function getProductData() {
  const title = extractTitle();
  return {
    title,
    price:       extractPrice(),
    url:         window.location.href,
    site:        detectSite(),
    searchQuery: title.slice(0, 60).trim(),
  };
}

chrome.runtime.onMessage.addListener((request, _sender, sendResponse) => {
  if (request.action === "getProductData") {
    sendResponse({ success: true, data: getProductData() });
  }
  return true;
});
