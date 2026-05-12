# AmbitionBox Web Scraper

This is a Python script I built for my data scraping internship assignment. It scrapes company information from AmbitionBox, including names, ratings, reviews, industry, and descriptions.

## What it does
1. Goes to the first 5 pages of the AmbitionBox company listings.
2. Extracts the names and profile URLs of about 50 companies.
3. Visits each company's individual profile page.
4. Grabs all the key data points (like overall rating, salary rating, work-life balance, etc.).
5. Saves everything into an `ambitionbox_companies.csv` file.

## Libraries Used
- `requests` for fetching the HTML pages.
- `BeautifulSoup` (bs4) for parsing the HTML content.
- `fake_useragent` to rotate user agents and avoid getting blocked.
- `re` and `json` (built-in) for extracting data from scripts and text.

## How to run it

1. First, install the required packages:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the scraper script:
   ```bash
   python ambitionbox_scraper.py
   ```

3. Wait a few minutes (I added random delays between requests so we don't spam their servers).
4. Check the generated `ambitionbox_companies.csv` file for the final scraped data.

## Challenges faced & Solutions
- The class names on AmbitionBox change randomly. So instead of using CSS selectors which break easily, I used a mix of `application/ld+json` schema parsing and regular expressions on the raw text. This makes the scraper much more stable!
- To prevent getting blocked or rate-limited, I added a random delay of 1 to 2.5 seconds between each request and rotated the User-Agent headers.

## Notes
- Random delays were added to avoid sending too many requests quickly.
- Some company pages may have missing fields, so "N/A" is used as fallback data.
