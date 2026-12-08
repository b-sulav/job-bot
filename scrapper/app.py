import asyncio
import csv
import json
from urllib.parse import quote
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig, CrawlResult
from crawl4ai.extraction_strategy import JsonCssExtractionStrategy

# FIELDS = ["source", "title", "company", "location", "salary", "apply_url"]
# def normalizing(source: str, title: str, company: str, location: str, salary: str, apply_ur: str) -> dict:
#     return{
#         "source":source,
#         "title":title.strip(),
#         "company": company.strip() or "N/A",
#         "location": location.strip() or "N/A",
#         "salary": salary.strip() or "N/A",
#         "apply_url": apply_url.strip(),
#     }

# def formatting(jobs: list[dict]) -> list[dict]:
#     print(f"{'Source':<10} | {'Title':<30} | {'Company':<18} | {'Apply URL'}")
#     print("-" * 95)
#     for j in jobs:
#         print(f"{j['source']:<10} | {j['title'][:30]:<30} | {j['company'][:18]:<18} | {j['apply_url']}")
#     return jobs

# def save_to_csv(jobs: list[dict], filename: str = "jobs.csv") -> None:
#     if not jobs:
#         print("\nNo jobs to save.")
#         return
#     with open(filename, "w", newline="", encoding="utf-8") as f:
#         writer = csv.DictWriter(f, fieldnames=FIELDS)
#         writer.writeheader()
#         writer.writerows(jobs)
#     print(f"\nSaved {len(jobs)} jobs to {filename}")

REMOTEOK_SCHEMA = {
    "source":"Remoteok",
    "baseSelector":"tr.job",
    "fields": [
        {"name": "title", "selector": "h2[itemprop='title']", "type": "text"},
        {"name": "company", "selector": "h3[itemprop='name']", "type": "text"},
        {"name": "location", "selector": ".location", "type": "text"},
        {"name": "salary", "selector":".salary", "type": "text"},
        {"name": "apply_url", "selector": "a.preventLink", "type": "attribute", "attribute": "href"},
    ],
}

def remoteok_formatting(result: CrawlResult) -> list[dict]:
    if not result.success or not result.extracted_content:
        print("No data extracted.")
        return[]

    raw_items = json.loads(result.extracted_content)
    cleaned_jobs = []

    for item in raw_items:
        title = str(item.get("title") or "").strip()
        if not title:
            continue 
        cleaned_jobs.append({
            "title": title,
            "company": str(item.get("company") or "N/A").strip(),
            "location": str(item.get("location") or "N/A").strip(),
            "salary": str(item.get("salary") or "").strip() or "N/A",
            "apply_url": "remoteok.com" + str(item.get("apply_url") or "").strip(),
        })    

    print(f"{'Title':<35} | {'Company':<20} | {'Location':<18} | {'Apply URL'}")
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
    
def save_to_csv(jobs: list[dict], filename: str = "jobs.csv") -> None:
    if not jobs:
        print("\nNo jobs to save.")
        return

    with open(filename, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=["title", "company", "location", "salary", "apply_url"])
        writer.writeheader()
        writer.writerows(jobs)

    print(f"\nSaved {len(jobs)} jobs to {filename}")

async def basic_crawl():
    job = input("Enter Job title (default: python): ").strip().lower() or "python"
    url = f"https://remoteok.com/?search={quote(job)}"

    config = CrawlerRunConfig(
        extraction_strategy=JsonCssExtractionStrategy(REMOTEOK_SCHEMA),
        delay_before_return_html=2.0,
        js_code="window.scrollTo(0, document.body.scrollHeight);",
    )

    async with AsyncWebCrawler() as crawler:
        result: CrawlResult = await crawler.arun(url=url, config=config)

    if result.success:
        cleaned_jobs = remoteok_formatting(result)
        save_to_csv(cleaned_jobs)
    else:
        print("Failed to crawl")


if __name__ == "__main__":
    asyncio.run(basic_crawl())