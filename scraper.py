"""
Cinafilm Static HTML Scraper — Spider-Man (2002) Critic & User Reviews
=====================================================================
Scrapes ONLY Spider-Man (2002) Critic reviews (/critic-reviews/) and User
reviews (/user-reviews/) from Cinafilm using `requests` and `BeautifulSoup`.
"""

from __future__ import annotations

import os
import random
import re
import time
from typing import Dict, List, Optional, Set
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.cinafilm.com"
MOVIE_URL = "https://www.cinafilm.com/movies/spider-man-2002/reviews/"
CRITIC_START_URL = "https://www.cinafilm.com/movies/spider-man-2002/critic-reviews/"
USER_START_URL = "https://www.cinafilm.com/movies/spider-man-2002/user-reviews/"
OUTPUT_FILE = "cinafilm_spiderman_2002_reviews.csv"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def fetch_html(session: requests.Session, url: str, retries: int = 4) -> Optional[str]:
    """Fetch a static HTML page with polite exponential backoff on transient errors."""
    for attempt in range(retries):
        try:
            resp = session.get(url, timeout=20)
            if resp.status_code == 200:
                return resp.text
            if resp.status_code in (429, 500, 502, 503, 504):
                wait = 2.0 * (2 ** attempt) + random.uniform(0.3, 0.9)
                print(f"HTTP {resp.status_code} on {url}; sleeping {wait:.1f}s...")
                time.sleep(wait)
            else:
                print(f"Unexpected HTTP {resp.status_code} on {url}")
                return None
        except requests.RequestException as exc:
            wait = 2.0 * (2 ** attempt)
            print(f"Request error on {url} ({exc}); retrying in {wait:.1f}s...")
            time.sleep(wait)
    return None


def clean_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def fetch_full_review(session: requests.Session, detail_url: str) -> Optional[str]:
    """Extract untruncated [itemprop='reviewBody'] from an individual review page."""
    html = fetch_html(session, detail_url)
    if not html:
        return None
    soup = BeautifulSoup(html, "html.parser")
    body = soup.select_one('[itemprop="reviewBody"]')
    if body:
        return clean_ws(body.get_text(" ", strip=True))
    return None


def scrape_page(
    session: requests.Session,
    page_url: str,
    reviewer_type: str,
    seen_ids: Set[str],
    fetch_details: bool = True,
) -> tuple[List[Dict[str, object]], Optional[str]]:
    """Parse one Cinafilm listing page and return extracted review dicts + next page URL."""
    html = fetch_html(session, page_url)
    if not html:
        return [], None

    soup = BeautifulSoup(html, "html.parser")
    rows: List[Dict[str, object]] = []

    for box in soup.select("div.review-box"):
        link_el = box.select_one("h3 a")
        if not link_el or not link_el.get("href"):
            continue

        href = link_el["href"].strip()
        slug = href.rstrip("/").split("/")[-1]
        m_id = re.match(r"^(\d+)", slug)
        review_id = m_id.group(1) if m_id else slug
        if review_id in seen_ids:
            continue

        author_el = box.select_one('span[itemprop="author"] span[itemprop="name"]')
        reviewer_name = clean_ws(author_el.get_text(strip=True)) if author_el else "Anonymous"

        if reviewer_type == "Critic":
            pub_el = box.select_one('span[itemprop="publisher"] span[itemprop="name"]')
            review_source = clean_ws(pub_el.get_text(strip=True)) if pub_el else "Critic Publication"
        else:
            review_source = "Audience"

        rating_meta = box.select_one('meta[itemprop="ratingValue"]')
        star_rating: Optional[float] = None
        if rating_meta and rating_meta.get("content"):
            try:
                star_rating = float(rating_meta["content"])
            except ValueError:
                star_rating = None
        if star_rating is None:
            bar = box.select_one("span.rating > span[style]")
            if bar:
                m_pct = re.search(r"width:\s*(\d+(?:\.\d+)?)%", bar.get("style", ""))
                if m_pct:
                    star_rating = round(float(m_pct.group(1)) / 10.0, 1)

        date_meta = box.select_one('meta[itemprop="datePublished"]')
        review_date = date_meta["content"].strip() if date_meta and date_meta.get("content") else ""

        snippet = clean_ws(link_el.get_text(" ", strip=True))
        if fetch_details and snippet.endswith(("…", "...")):
            full_text = fetch_full_review(session, urljoin(BASE_URL, href))
            text = full_text if full_text else snippet.rstrip("….")
        else:
            text = snippet

        if not text:
            continue

        seen_ids.add(review_id)
        rows.append(
            {
                "review_id": review_id,
                "reviewer_type": reviewer_type,
                "reviewer_name": reviewer_name,
                "review_source": review_source,
                "star_rating": star_rating,
                "review_date": review_date,
                "text": text,
            }
        )

    next_el = None
    for a in soup.select('a[href*="page="]'):
        if a.get_text(strip=True).lower() == "next":
            next_el = a
            break
    next_url = urljoin(BASE_URL, next_el["href"]) if next_el and next_el.get("href") else None
    return rows, next_url


def scrape_all_spiderman_2002(output_file: str = OUTPUT_FILE) -> pd.DataFrame:
    """Scrape all Critic and User review pages for Spider-Man (2002) only."""
    session = requests.Session()
    session.headers.update(HEADERS)

    all_reviews: List[Dict[str, object]] = []
    seen_ids: Set[str] = set()

    for reviewer_type, start_url in [
        ("Critic", CRITIC_START_URL),
        ("User", USER_START_URL),
    ]:
        print(f"\n=== Scraping {reviewer_type} reviews: {start_url} ===")
        current_url: Optional[str] = start_url
        pages_done = 0

        while current_url:
            page_rows, next_url = scrape_page(session, current_url, reviewer_type, seen_ids)
            all_reviews.extend(page_rows)
            pages_done += 1
            print(f"{reviewer_type} | pages done: {pages_done} | reviews so far: {len(all_reviews)}")
            current_url = next_url
            if current_url:
                time.sleep(random.uniform(1.0, 2.0))

    df = pd.DataFrame(all_reviews)
    df.to_csv(output_file, index=False, encoding="utf-8")
    print(f"\nSaved {len(df)} reviews to {output_file}")
    print(df["reviewer_type"].value_counts())
    return df


if __name__ == "__main__":
    if os.path.exists(OUTPUT_FILE):
        df_existing = pd.read_csv(OUTPUT_FILE)
        print(f"Loaded existing {OUTPUT_FILE}: {df_existing.shape}")
    else:
        scrape_all_spiderman_2002(OUTPUT_FILE)
