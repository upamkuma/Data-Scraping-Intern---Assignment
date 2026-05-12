import csv
import time
import random
import requests
import re
import json
from bs4 import BeautifulSoup
from fake_useragent import UserAgent

# helper function to find specific ratings like salary, culture etc in the text
def find_rating_in_text(raw_text, category_name):
    # just look for the number right before the category name
    pattern = r'([\d.]+)\s*\|\s*' + re.escape(category_name)
    match = re.search(pattern, raw_text, re.IGNORECASE)
    if match:
        return match.group(1)
    return "N/A"

def get_company_links(session, num_pages=5):
    # this will store a list of tuples: (company_name, profile_link)
    company_list = []
    
    for p in range(1, num_pages + 1):
        print(f"Scraping list page {p}...")
        page_url = f"https://www.ambitionbox.com/list-of-companies?page={p}"
        
        try:
            res = session.get(page_url, timeout=10)
            soup = BeautifulSoup(res.text, 'html.parser')
            
            # find all company blocks
            cards = soup.find_all('div', class_='companyCardWrapper')
            for c in cards:
                # get the company name from the listing
                n_tag = c.find(class_='companyCardWrapper__companyName')
                c_name = n_tag.text.strip() if n_tag else "N/A"
                
                # get the link (it usually points to reviews, so we fix it to overview)
                a_tag = c.find('a', href=lambda x: x and '/reviews/' in x)
                if a_tag:
                    link = a_tag['href']
                    fixed_link = link.replace('/reviews/', '/overview/').replace('-reviews', '-overview')
                    
                    if not fixed_link.startswith('http'):
                        fixed_link = "https://www.ambitionbox.com" + fixed_link
                        
                    # prevent duplicates just in case
                    if fixed_link not in [url for _, url in company_list]:
                        company_list.append((c_name, fixed_link))
                        
        except Exception as e:
            print("Error fetching page", p, "->", e)
            
        # small delay so we don't get blocked
        time.sleep(random.uniform(1.0, 2.5))
        
    return company_list[:50] # assignment requires 50 companies

def scrape_profile_data(session, comp_name, profile_url):
    # default empty data
    data_dict = {
        "company_name": comp_name,
        "profile_url": profile_url,
        "overall_rating": "N/A",
        "total_reviews": "N/A",
        "industry": "N/A",
        "description": "N/A",
        "salary_rating": "N/A",
        "job_security_rating": "N/A",
        "work_life_balance_rating": "N/A",
        "skill_development_rating": "N/A",
        "company_culture_rating": "N/A",
        "promotions_rating": "N/A"
    }
    
    try:
        res = session.get(profile_url, timeout=10)
        soup = BeautifulSoup(res.text, 'html.parser')
        
        # grabbing the main stats from the JSON-LD script tag (more reliable than classes)
        for s in soup.find_all('script', type='application/ld+json'):
            try:
                ld_data = json.loads(s.string)
                if type(ld_data) == dict and ld_data.get('@type') == 'EmployerAggregateRating':
                    
                    parsed_name = ld_data.get('itemReviewed', {}).get('name')
                    if parsed_name:
                        data_dict['company_name'] = parsed_name
                        
                    data_dict['overall_rating'] = str(ld_data.get('ratingValue', 'N/A'))
                    data_dict['total_reviews'] = str(ld_data.get('ratingCount', 'N/A'))
            except:
                pass
                
        # if name is somehow still missing, try looking for the h1 tag
        if data_dict['company_name'] == "N/A":
            h1_tag = soup.find('h1')
            if h1_tag:
                data_dict['company_name'] = h1_tag.text.replace("Working at ", "").strip()

        # flatten the entire page text so we can use regex to find the sub-ratings
        all_text = soup.get_text(separator=' | ', strip=True)

        data_dict["salary_rating"] = find_rating_in_text(all_text, "Salary")
        data_dict["job_security_rating"] = find_rating_in_text(all_text, "Job security")
        data_dict["work_life_balance_rating"] = find_rating_in_text(all_text, "Work-life balance")
        data_dict["skill_development_rating"] = find_rating_in_text(all_text, "Skill development")
        data_dict["company_culture_rating"] = find_rating_in_text(all_text, "Company culture")
        data_dict["promotions_rating"] = find_rating_in_text(all_text, "Promotions")

        # extract description and industry
        summary_search = re.search(r'Company Summary\s*\|\s*(.*?)\s*\|', all_text)
        if summary_search:
            data_dict["description"] = summary_search.group(1)
            
            # industry is usually the item right after the summary
            ind_search = re.search(r'Company Summary\s*\|\s*.*?\s*\|\s*([^|]+(?:\|\s*[^|]+){0,2})', all_text)
            if ind_search:
                industry = ind_search.group(1).replace(" | ", ", ")
                data_dict["industry"] = industry.replace("Read more, ", "").strip()
        else:
            # fallback for description
            meta = soup.find('meta', attrs={'name': 'description'})
            if meta:
                data_dict["description"] = meta.get('content', "N/A")
                
    except Exception as e:
        print("Failed to scrape profile:", profile_url, "->", e)
        
    return data_dict

def main():
    print("Starting AmbitionBox scraping script...")
    
    # setup a session with a fake user agent
    req_session = requests.Session()
    ua = UserAgent()
    req_session.headers.update({
        "User-Agent": ua.random,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Referer": "https://google.com",
    })
    
    # get the basic links from the first 5 pages
    companies_to_scrape = get_company_links(req_session, num_pages=5)
    print(f"Found {len(companies_to_scrape)} companies. Starting profile scraping...")
    
    all_scraped_data = []
    
    # visit each company profile
    count = 1
    for name, link in companies_to_scrape:
        print(f"[{count}/{len(companies_to_scrape)}] Processing {name}...")
        
        # update user agent randomly to look more human
        req_session.headers.update({"User-Agent": ua.random})
        
        comp_info = scrape_profile_data(req_session, name, link)
        all_scraped_data.append(comp_info)
        
        # random delay to avoid rate limit bans
        time.sleep(random.uniform(1.2, 2.3))
        count += 1
        
    # save everything to the CSV
    csv_filename = "ambitionbox_companies.csv"
    if len(all_scraped_data) > 0:
        fields = [
            "company_name", "profile_url", "overall_rating", "total_reviews", 
            "industry", "description", "salary_rating", "job_security_rating", 
            "work_life_balance_rating", "skill_development_rating", 
            "company_culture_rating", "promotions_rating"
        ]
        
        print("Exporting data to CSV...")
        with open(csv_filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(all_scraped_data)
            
        print("Scraping finished! Saved in", csv_filename)
    else:
        print("No data found to save.")

if __name__ == '__main__':
    main()
