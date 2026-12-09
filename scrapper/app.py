import asyncio
import json
import re
from urllib.parse import quote
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig, CrawlResult
from crawl4ai.extraction_strategy import JsonCssExtractionStrategy

# Formatting SCHEMAs
REMOTEOK_SCHEMA = {
    "baseSelector": "tr.job",
    "fields": [
        {"name": "title", "selector": "h2[itemprop='title']", "type": "text"},
        {"name": "company", "selector": "h3[itemprop='name']", "type": "text"},
        {"name": "location", "selector": ".location", "type": "text"},
        {"name": "salary", "selector": ".salary", "type": "text"},
        {"name": "apply_url", "selector": "a.preventLink", "type": "attribute", "attribute": "href"},
    ],
}
WORKINGNOMAD_SCHEMA = {
    "baseSelector": "div.jobs-list > div:has(h4.ng-binding)",
    "fields": [
        {"name": "title", "selector": "h4.ng-binding", "type": "text"},
        {"name": "company", "selector": "div.company.ng-binding, div.company .ng-binding", "type": "text"},
        {"name": "location", "selector": "span.loc-names.ng-binding, span.loc-names .ng-binding", "type": "text"},
        {"name": "salary", "selector": "div.box:has(i.fa.fa-money) span.ng-binding", "type": "text"},
        {"name": "apply_url", "selector": "a[href*='/jobs/']", "type": "attribute", "attribute": "href"},
    ],
}
WWR_SCHEMA = {
    "baseSelector": "li:has(span.new-listing__header__title__text)",
    "fields": [
        {"name": "title", "selector": "span.new-listing__header__title__text", "type": "text"},
        {"name": "company", "selector": "p.new-listing__company-name", "type": "text"},
        {
            "name": "location",
            "selector": "p.new-listing__categories__category:not(:-soup-contains('$')):not(:-soup-contains('€')):not(:-soup-contains('£')):not(:-soup-contains('USD')):not(:-soup-contains('Full-Time')):not(:-soup-contains('Part-Time')):not(:-soup-contains('Contract')):not(:-soup-contains('Freelance')):not(:-soup-contains('Profit Share')):not(:-soup-contains('Featured')):not(:-soup-contains('Top 100'))",
            "type": "text",
        },
        {
            "name": "salary",
            "selector": "p.new-listing__categories__category:-soup-contains('$'), p.new-listing__categories__category:-soup-contains('€'), p.new-listing__categories__category:-soup-contains('£'), p.new-listing__categories__category:-soup-contains('USD')",
            "type": "text",
        },
        {"name": "apply_url", "selector": "a[href*='/remote-jobs/']", "type": "attribute", "attribute": "href"},
    ],
}


# Formats the raw data into a structured JSON format using the SCHEMA
def formatting(result: CrawlResult, source: str) -> list[dict]:
    if not result.success or not result.extracted_content:
        print(f"No data extracted from {source}.")
        return []

    clean = lambda s: " ".join(re.sub(r"[\U00010000-\U0010ffff\u2600-\u27bf\ufe0f\u200d]", "", str(s or "")).split())
    raw_items = json.loads(result.extracted_content)
    cleaned_jobs = []

    for item in raw_items:
        title = clean(item.get("title"))
        if not title:
            continue
        raw_url = str(item.get("apply_url") or "").strip()
        apply_url = raw_url if raw_url.startswith("http") else f"{source}{raw_url}"

        cleaned_jobs.append({
            "title": title,
            "company": clean(item.get("company")) or "N/A",
            "location": clean(item.get("location")) or "N/A",
            "salary": clean(item.get("salary")) or "N/A",
            "apply_url": apply_url,
        })

    print(f"\n{'Title':<35} | {'Company':<20} | {'Location':<18} | {'Salary':<16} | {'Apply URL'}")
    print("-" * 115)
    for job in cleaned_jobs:
        print(
            f"{job['title'][:35]:<35} | "
            f"{job['company'][:20]:<20} | "
            f"{job['location'][:18]:<18} | "
            f"{job['salary'][:16]:<16} | "
            f"{job['apply_url']}"
        )

    return cleaned_jobs


def save_to_json(jobs: list[dict], filename: str = "jobs.json") -> None:
    if not jobs:
        return
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(jobs, f, ensure_ascii=False, indent=2)
    print(f"\nSaved {len(jobs)} jobs to {filename}")


# Crawls job platforms and retrieves raw data
async def basic_crawl():
    job = input("Enter Job title: ").strip().lower()
    if job:
        remoteok_url = f"https://remoteok.com/?search={quote(job)}"
        workingnomad_url = f"https://www.workingnomads.com/jobs?tag={quote(job)}"
        wwr_url = f"https://weworkremotely.com/remote-jobs/search?term={quote(job)}"
    else:
        remoteok_url = "https://remoteok.com"
        workingnomad_url = "https://www.workingnomads.com/jobs"
        wwr_url = "https://weworkremotely.com/remote-jobs"

    remoteok_config = CrawlerRunConfig(
        extraction_strategy=JsonCssExtractionStrategy(REMOTEOK_SCHEMA),
        delay_before_return_html=2.0,
        js_code="window.scrollTo(0, document.body.scrollHeight);",
    )
    workingnomad_config = CrawlerRunConfig(
        extraction_strategy=JsonCssExtractionStrategy(WORKINGNOMAD_SCHEMA),
        delay_before_return_html=2.0,
        js_code="window.scrollTo(0, document.body.scrollHeight);",
    )
    WWR_config = CrawlerRunConfig(
        extraction_strategy=JsonCssExtractionStrategy(WWR_SCHEMA),
        delay_before_return_html=2.0,
        js_code="window.scrollTo(0, document.body.scrollHeight);",
    )

    cleaned_jobs = []

    async with AsyncWebCrawler() as crawler:
        remoteok_result, workingnomad_result, wwr_result = await asyncio.gather(
            crawler.arun(url=remoteok_url, config=remoteok_config),
            crawler.arun(url=workingnomad_url, config=workingnomad_config),
            crawler.arun(url=wwr_url, config=WWR_config),
        )

    sources = [
        (remoteok_result, "https://remoteok.com"),
        (workingnomad_result, "https://www.workingnomads.com"),
        (wwr_result, "https://weworkremotely.com"),
    ]
    for res, base_url in sources:
        if res.success:
            cleaned_jobs.extend(formatting(res, base_url))
        else:
            print(f"Failed to crawl {base_url}")

    save_to_json(cleaned_jobs)


if __name__ == "__main__":
    asyncio.run(basic_crawl())