import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
import re

# =========================================================
# CONFIG
# =========================================================

BASE_URL = "https://www.ambitionbox.com"

LISTING_URL = (
    "https://www.ambitionbox.com/list-of-companies?page={}"
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9"
}

session = requests.Session()
session.headers.update(HEADERS)

all_companies = []

# =========================================================
# HELPER FUNCTIONS
# =========================================================

def safe_text(element):

    if element:
        return element.get_text(" ", strip=True)

    return "N/A"


def clean_text(text):

    if not text:
        return "N/A"

    text = re.sub(r"\s+", " ", text)

    return text.strip()


def convert_to_overview_url(url):

    if "/reviews/" in url:

        url = url.replace(
            "/reviews/",
            "/overview/"
        )

        url = url.replace(
            "-reviews",
            "-overview"
        )

    elif "/salaries/" in url:

        url = url.replace(
            "/salaries/",
            "/overview/"
        )

        url = url.replace(
            "-salaries",
            "-overview"
        )

    return url


# =========================================================
# INDUSTRY EXTRACTION
# =========================================================

def extract_industries(soup):

    page_text = clean_text(
        soup.get_text(" ", strip=True)
    )

    known_industries = [

        "IT Services & Consulting",
        "Financial Services",
        "Internet",
        "Education & Training",
        "BPO",
        "Analytics & KPO",
        "Software Product",
        "Banking",
        "Telecom",
        "Healthcare / Pharma",
        "Recruitment",
        "Manufacturing",
        "Emerging Technologies",
        "Engineering & Construction",
        "Oil & Gas",
        "Petrochemicals",
        "Management Consulting",
        "Insurance",
        "Consulting",
        "Advertising / PR / Events",
        "NBFC",
        "Retail",
        "EdTech"
    ]

    industries = []

    for industry in known_industries:

        if industry.lower() in page_text.lower():

            industries.append(industry)

    industries = list(dict.fromkeys(industries))

    if industries:
        return ", ".join(industries[:6])

    return "N/A"


# =========================================================
# COMPANY DESCRIPTION EXTRACTION
# =========================================================

def extract_company_description(soup):

    page_text = clean_text(
        soup.get_text(" ", strip=True)
    )

    # -----------------------------------------------------
    # BEST → Company Summary Section
    # -----------------------------------------------------

    summary_patterns = [

        r'Company Summary\s*(.*?)\s*Overall Rating',

        r'Company Summary\s*(.*?)\s*Key Factors to Consider',

        r'Company Summary\s*(.*?)\s*Work Policy',

        r'Company Summary\s*(.*?)\s*Top Employees Benefits',

        r'Company Summary\s*(.*?)\s*AMBITIONBOX COMMUNITIES',

        r'About .*?\s*(.*?)\s*Report error'
    ]

    bad_words = [

        "write a review",
        "follow",
        "compare",
        "salary",
        "reviews",
        "benefits",
        "photos",
        "posts",
        "ambitionbox",
        "view all",
        "read more",
        "work policy",
        "gender based ratings",
        "communities",
        "highly rated",
        "critically rated",
        "ratings work",
        "star",
        "employees reported"
    ]

    for pattern in summary_patterns:

        match = re.search(
            pattern,
            page_text,
            re.IGNORECASE
        )

        if match:

            text = clean_text(
                match.group(1)
            )

            lower = text.lower()

            if any(
                x in lower
                for x in bad_words
            ):
                continue

            # remove repeated junk
            text = re.sub(
                r'Founded in.*',
                '',
                text,
                flags=re.IGNORECASE
            )

            text = re.sub(
                r'India Employee Count.*',
                '',
                text,
                flags=re.IGNORECASE
            )

            text = re.sub(
                r'Global Employee Count.*',
                '',
                text,
                flags=re.IGNORECASE
            )

            text = re.sub(
                r'Office Locations.*',
                '',
                text,
                flags=re.IGNORECASE
            )

            text = clean_text(text)

            if len(text) > 50:
                return text[:1000]

    # -----------------------------------------------------
    # FALLBACK → LONG PARAGRAPHS
    # -----------------------------------------------------

    paragraphs = soup.find_all("p")

    for p in paragraphs:

        text = clean_text(
            p.get_text(" ", strip=True)
        )

        if len(text) < 80:
            continue

        lower = text.lower()

        if any(
            x in lower
            for x in bad_words
        ):
            continue

        return text[:1000]

    return "N/A"


# =========================================================
# RATING EXTRACTION
# =========================================================

def extract_rating(text, keyword):

    patterns = [

        rf'{keyword}\s*([1-5]\.\d)',

        rf'([1-5]\.\d)\s*{keyword}',

        rf'{keyword}.*?([1-5]\.\d)'
    ]

    for pattern in patterns:

        matches = re.findall(
            pattern,
            text,
            re.IGNORECASE
        )

        valid = []

        for m in matches:

            m = str(m).strip()

            if re.match(r'^[1-5]\.\d$', m):
                valid.append(m)

        if valid:
            return valid[-1]

    return "N/A"


# =========================================================
# OVERALL RATING EXTRACTION
# =========================================================
# =========================================================
# OVERALL RATING EXTRACTION (FIXED)
# =========================================================

def extract_overall_rating(page_text):

    # -----------------------------------------------------
    # BEST PATTERN
    # Example:
    # "Overall Rating 3.7 /5"
    # -----------------------------------------------------

    patterns = [

        r'Overall Rating\s*([1-5]\.\d)',

        r'([1-5]\.\d)\s*/5',

        r'based on\s+[\d\.A-Za-z]+\s+reviews.*?([1-5]\.\d)\s*/5'
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            page_text,
            re.IGNORECASE
        )

        if match:

            rating = match.group(1).strip()

            # VALIDATE
            if re.match(r'^[1-5]\.\d$', rating):

                return rating

    return "N/A"


# =========================================================
# TOTAL REVIEWS EXTRACTION
# =========================================================

def extract_total_reviews(page_text):

    patterns = [

        r'based on\s*([\d\.A-Za-z]+)\s*reviews',

        r'([\d\.A-Za-z]+)\s*Reviews'
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            page_text,
            re.IGNORECASE
        )

        if match:

            reviews = clean_text(
                match.group(1)
            )

            return reviews + " Reviews"

    return "N/A"


# =========================================================
# LISTING PAGE SCRAPER
# =========================================================

def get_listing_data(page_no):

    url = LISTING_URL.format(page_no)

    try:

        response = session.get(
            url,
            timeout=20
        )

        response.raise_for_status()

    except requests.RequestException as e:

        print(f"Error fetching page {page_no}: {e}")

        return []

    soup = BeautifulSoup(
        response.text,
        "html.parser"
    )

    cards = soup.select(
        "div.companyCardWrapper"
    )

    companies = []

    for card in cards:

        # -------------------------------------------------
        # COMPANY NAME
        # -------------------------------------------------

        name_tag = card.select_one("h2")

        company_name = clean_text(
            safe_text(name_tag)
        )

        company_name = company_name.replace(
            "Working at",
            ""
        )

        company_name = company_name.replace(
            "Reviews",
            ""
        )

        company_name = clean_text(
            company_name
        )

        # -------------------------------------------------
        # PROFILE URL
        # -------------------------------------------------

        profile_url = "N/A"

        link_tag = card.select_one("a[href]")

        if link_tag:

            href = link_tag.get(
                "href",
                ""
            )

            if href.startswith("http"):
                profile_url = href

            else:
                profile_url = BASE_URL + href

        profile_url = convert_to_overview_url(
            profile_url
        )

        companies.append({

            "company_name": company_name,
            "profile_url": profile_url
        })

    return companies


# =========================================================
# COMPANY DETAILS SCRAPER
# =========================================================

def get_company_details(company):

    url = convert_to_overview_url(
        company["profile_url"]
    )

    try:

        response = session.get(
            url,
            timeout=20
        )

        response.raise_for_status()

    except requests.RequestException as e:

        print(f"Error fetching {url}")
        print(e)

        return None

    soup = BeautifulSoup(
        response.text,
        "html.parser"
    )

    page_text = clean_text(
        soup.get_text(" ", strip=True)
    )

    # -----------------------------------------------------
    # DEFAULT DATA
    # -----------------------------------------------------

    data = {

        "company_name":
            company["company_name"],

        "profile_url":
            url,

        "overall_rating":
            "N/A",

        "total_reviews":
            "N/A",

        "industry":
            "N/A",

        "company_description":
            "N/A",

        "salary_rating":
            "N/A",

        "job_security_rating":
            "N/A",

        "work_life_balance_rating":
            "N/A",

        "company_culture_rating":
            "N/A"
    }

    # -----------------------------------------------------
    # COMPANY NAME
    # -----------------------------------------------------

    try:

        h1 = soup.select_one("h1")

        if h1:

            name = clean_text(
                h1.get_text()
            )

            name = name.replace(
                "Working at",
                ""
            )

            name = name.replace(
                "Reviews",
                ""
            )

            name = name.replace(
                "Overview",
                ""
            )

            name = clean_text(name)

            if len(name) > 1:

                data["company_name"] = name

    except:
        pass

    # -----------------------------------------------------
    # OVERALL RATING
    # -----------------------------------------------------

    data["overall_rating"] = (
        extract_overall_rating(
            page_text
        )
    )

    # -----------------------------------------------------
    # TOTAL REVIEWS
    # -----------------------------------------------------

    data["total_reviews"] = (
        extract_total_reviews(
            page_text
        )
    )

    # -----------------------------------------------------
    # INDUSTRIES
    # -----------------------------------------------------

    data["industry"] = extract_industries(
        soup
    )

    # -----------------------------------------------------
    # COMPANY DESCRIPTION
    # -----------------------------------------------------

    data["company_description"] = (
        extract_company_description(
            soup
        )
    )

    # -----------------------------------------------------
    # CATEGORY RATINGS
    # -----------------------------------------------------

    data["salary_rating"] = extract_rating(
        page_text,
        "Salary"
    )

    data["job_security_rating"] = extract_rating(
        page_text,
        "Job security"
    )

    data["work_life_balance_rating"] = extract_rating(
        page_text,
        "Work-life balance"
    )

    data["company_culture_rating"] = extract_rating(
        page_text,
        "Company culture"
    )

    return data


# =========================================================
# MAIN SCRAPING FLOW
# =========================================================

print("\nCollecting company links...\n")

for page in range(1, 6):

    print(f"Scraping listing page {page}...")

    companies = get_listing_data(page)

    all_companies.extend(companies)

    time.sleep(
        random.uniform(1, 2)
    )

# =========================================================
# REMOVE DUPLICATES
# =========================================================

unique_companies = []

seen = set()

for company in all_companies:

    if company["profile_url"] not in seen:

        unique_companies.append(company)

        seen.add(
            company["profile_url"]
        )

all_companies = unique_companies[:50]

print(
    f"\nCollected "
    f"{len(all_companies)} companies\n"
)

# =========================================================
# SCRAPE COMPANY DETAILS
# =========================================================

final_data = []

for idx, company in enumerate(
    all_companies,
    start=1
):

    print(
        f"[{idx}/{len(all_companies)}] "
        f"Scraping: {company['company_name']}"
    )

    details = get_company_details(
        company
    )

    if details:
        final_data.append(details)

    time.sleep(
        random.uniform(1, 2)
    )

# =========================================================
# CREATE DATAFRAME
# =========================================================

df = pd.DataFrame(final_data)

df.drop_duplicates(inplace=True)

df.fillna("N/A", inplace=True)

# =========================================================
# SAVE CSV
# =========================================================

output_file = "ambitionbox_companies.csv"

df.to_csv(
    output_file,
    index=False,
    encoding="utf-8-sig"
)

# =========================================================
# DONE
# =========================================================

print("\nScraping completed successfully!")

print(f"\nCSV saved as: {output_file}")

print("\nDataset Shape:")
print(df.shape)

print("\nPreview:\n")

print(df.head())