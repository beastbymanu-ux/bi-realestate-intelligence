"""
Real Estate Listing Intelligence Tracker — Showcase Code
Stack: Scrapy + Playwright + SQLAlchemy + APScheduler + Streamlit
Demonstrates: price anomaly detection, listing deduplication, alert engine
"""

import hashlib
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import Optional
import json

# ─────────────────────────────────────────
# 1. DATA MODELS (SQLAlchemy-style schema)
# ─────────────────────────────────────────

@dataclass
class Listing:
    ref: str
    portal: str
    zone: str
    tipologia: str
    m2: int
    habitaciones: int
    precio: int
    url: str
    scraped_at: datetime = field(default_factory=datetime.now)

    @property
    def precio_m2(self) -> int:
        return self.precio // self.m2

    @property
    def dedup_hash(self) -> str:
        """Stable hash for deduplication across scraping runs."""
        key = f"{self.ref}:{self.portal}"
        return hashlib.sha256(key.encode()).hexdigest()[:16]


@dataclass
class PriceEvent:
    listing_ref: str
    portal: str
    precio_anterior: int
    precio_actual: int
    variacion_pct: float
    detected_at: datetime = field(default_factory=datetime.now)

    @property
    def is_significant_drop(self, threshold: float = -5.0) -> bool:
        return self.variacion_pct <= threshold


# ─────────────────────────────────────────
# 2. SCRAPING LAYER (Scrapy + Playwright)
# ─────────────────────────────────────────

class RealEstateSpider:
    """
    Production spider uses Scrapy 2.11 + scrapy-playwright.
    This demo simulates the scraping output.

    Real implementation:
        class IdealistaSpider(scrapy.Spider):
            custom_settings = {
                "PLAYWRIGHT_BROWSER_TYPE": "chromium",
                "PLAYWRIGHT_LAUNCH_OPTIONS": {"headless": True},
                "DOWNLOAD_HANDLERS": {
                    "https": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
                },
                "DOWNLOADER_MIDDLEWARES": {
                    "scrapy.downloadermiddlewares.retry.RetryMiddleware": 90,
                },
                "AUTOTHROTTLE_ENABLED": True,
                "AUTOTHROTTLE_TARGET_CONCURRENCY": 2.0,
            }
    """

    PORTALS = ["Idealista", "Fotocasa", "Habitaclia"]
    ZONES = ["Salamanca", "Chamberí", "Retiro", "Arganzuela", "Carabanchel"]

    def simulate_scrape(self, count: int = 5) -> list[Listing]:
        """Simulate scraping output for demo."""
        import random
        random.seed(42)
        base_prices = {
            "Salamanca": 5800, "Chamberí": 5100, "Retiro": 4900,
            "Arganzuela": 3800, "Carabanchel": 2900
        }
        results = []
        for i in range(count):
            zone = random.choice(self.ZONES)
            m2 = random.randint(60, 200)
            base = base_prices[zone]
            precio = int(base * m2 * random.uniform(0.9, 1.1))
            results.append(Listing(
                ref=f"REF-{2000 + i}",
                portal=random.choice(self.PORTALS),
                zone=zone,
                tipologia=random.choice(["Piso", "Ático", "Dúplex"]),
                m2=m2,
                habitaciones=random.randint(1, 5),
                precio=precio,
                url=f"https://portal.example.com/listing/{2000 + i}"
            ))
        return results


# ─────────────────────────────────────────
# 3. DEDUPLICATION ENGINE (Redis-backed)
# ─────────────────────────────────────────

class ListingDeduplicator:
    """
    Production: uses Redis SETNX with TTL 24h.
    This demo uses an in-memory dict.
    """

    def __init__(self):
        self._seen: dict[str, datetime] = {}

    def is_new(self, listing: Listing) -> bool:
        key = listing.dedup_hash
        if key in self._seen:
            return False
        self._seen[key] = datetime.now()
        return True

    def count_seen(self) -> int:
        return len(self._seen)


# ─────────────────────────────────────────
# 4. PRICE ANOMALY DETECTOR
# ─────────────────────────────────────────

class PriceAnomalyDetector:
    """
    Sliding window algorithm: compares current price vs price T-48h.
    Threshold configurable per portal or zone.
    """

    def __init__(self, threshold_pct: float = -5.0, window_hours: int = 48):
        self.threshold_pct = threshold_pct
        self.window_hours = window_hours
        self._price_cache: dict[str, list[tuple[datetime, int]]] = {}

    def record_price(self, listing: Listing) -> None:
        """Store price snapshot with timestamp."""
        key = f"{listing.ref}:{listing.portal}"
        if key not in self._price_cache:
            self._price_cache[key] = []
        self._price_cache[key].append((listing.scraped_at, listing.precio))

        # Prune entries older than window
        cutoff = datetime.now() - timedelta(hours=self.window_hours)
        self._price_cache[key] = [
            (ts, p) for ts, p in self._price_cache[key] if ts >= cutoff
        ]

    def detect(self, listing: Listing) -> Optional[PriceEvent]:
        """
        Returns a PriceEvent if price dropped more than threshold
        compared to the oldest price within the window.
        """
        key = f"{listing.ref}:{listing.portal}"
        history = self._price_cache.get(key, [])

        if len(history) < 2:
            return None

        oldest_price = history[0][1]
        current_price = listing.precio

        if oldest_price == 0:
            return None

        variacion_pct = ((current_price - oldest_price) / oldest_price) * 100

        if variacion_pct <= self.threshold_pct:
            return PriceEvent(
                listing_ref=listing.ref,
                portal=listing.portal,
                precio_anterior=oldest_price,
                precio_actual=current_price,
                variacion_pct=round(variacion_pct, 2)
            )
        return None


# ─────────────────────────────────────────
# 5. ALERT DISPATCHER (CRM Webhook)
# ─────────────────────────────────────────

class AlertDispatcher:
    """
    Production: sends POST to Witei CRM webhook + SMTP email.
    Demo: prints formatted alert summary.
    """

    def __init__(self, crm_webhook_url: str = "https://crm.witei.com/webhook/..."):
        self.crm_webhook_url = crm_webhook_url
        self._dispatched: list[PriceEvent] = []

    def dispatch(self, event: PriceEvent, listing: Listing) -> None:
        """
        Production implementation:
            payload = {
                "type": "price_alert",
                "ref": event.listing_ref,
                "zone": listing.zone,
                "drop_pct": event.variacion_pct,
                "current_price": event.precio_actual,
                "url": listing.url
            }
            requests.post(self.crm_webhook_url, json=payload, timeout=10)
        """
        self._dispatched.append(event)
        drop_eur = event.precio_anterior - event.precio_actual
        print(f"[ALERT] {event.listing_ref} | {listing.zone} | {listing.portal}")
        print(f"        {event.precio_anterior:,} EUR -> {event.precio_actual:,} EUR")
        print(f"        Bajada: {event.variacion_pct:.1f}% ({drop_eur:,} EUR)")
        print(f"        URL: {listing.url}")
        print()

    def summary(self) -> dict:
        return {
            "total_alerts": len(self._dispatched),
            "avg_drop_pct": sum(e.variacion_pct for e in self._dispatched) / len(self._dispatched) if self._dispatched else 0,
            "total_eur_differential": sum(e.precio_anterior - e.precio_actual for e in self._dispatched)
        }


# ─────────────────────────────────────────
# 6. PIPELINE ORCHESTRATION
# ─────────────────────────────────────────

def run_intelligence_pipeline():
    """
    Full pipeline: scrape -> deduplicate -> detect -> alert.
    In production, triggered by APScheduler every 6h.
    """
    import random
    random.seed(99)

    print("=" * 60)
    print("Real Estate Intelligence Pipeline — Demo Run")
    print("=" * 60)

    spider = RealEstateSpider()
    deduplicator = ListingDeduplicator()
    detector = PriceAnomalyDetector(threshold_pct=-5.0, window_hours=48)
    dispatcher = AlertDispatcher()

    # Simulate previous scraping run (T-48h prices)
    listings_t0 = spider.simulate_scrape(5)
    for listing in listings_t0:
        # Simulate T-48h by backdating
        listing.scraped_at = datetime.now() - timedelta(hours=49)
        deduplicator.is_new(listing)
        detector.record_price(listing)

    print(f"[T-48h] Scraped {len(listings_t0)} listings, cached prices.\n")

    # Current scraping run — some prices have dropped
    listings_now = []
    for l in listings_t0:
        import copy
        current = copy.copy(l)
        current.scraped_at = datetime.now()
        # Simulate price drop for 2 listings
        if l.ref in ["REF-2000", "REF-2002"]:
            current.precio = int(l.precio * 0.92)  # -8% drop
        listings_now.append(current)

    print("[NOW] Processing current scrape run...\n")

    alerts_found = 0
    for listing in listings_now:
        if not deduplicator.is_new(listing):
            # Known listing — update price and check for anomaly
            detector.record_price(listing)
            event = detector.detect(listing)
            if event:
                dispatcher.dispatch(event, listing)
                alerts_found += 1
        else:
            # New listing — just record
            detector.record_price(listing)

    summary = dispatcher.summary()
    print("-" * 60)
    print(f"Pipeline Summary:")
    print(f"  Listings processed : {len(listings_now)}")
    print(f"  Alerts dispatched  : {summary['total_alerts']}")
    print(f"  Avg drop detected  : {summary['avg_drop_pct']:.1f}%")
    print(f"  EUR differential   : {summary['total_eur_differential']:,} EUR")
    print("=" * 60)

    return summary


if __name__ == "__main__":
    result = run_intelligence_pipeline()
