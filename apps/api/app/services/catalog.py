from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AgentTemplate, Category

_FORBIDDEN = ["apply", "purchase", "book", "contact", "shell", "filesystem"]
_OUTPUT = "Title, summary, source URL, retrieval time, matched criteria, missed criteria, and freshness."


def _planned(slug: str, name: str, category: str, description: str) -> dict:
    return _demo(slug, name, category, description, ["keywords", "exclude"])


def _demo(slug: str, name: str, category: str, description: str, inputs: list[str]) -> dict:
    return {
        "slug": slug,
        "name": name,
        "agent_type": slug,
        "category_slug": category,
        "description": description,
        "availability": "demo",
        "inputs": inputs,
        "tools": ["mock"],
        "output_format": _OUTPUT,
        "capability_policy": {"forbidden": list(_FORBIDDEN), "sources": ["mock"]},
    }


CATEGORIES = [
    ("jobs", "Jobs & Careers", "Watch roles, pay, and career steps. Agents do not apply or contact employers.", "jobs", 10),
    ("real-estate", "Real Estate", "Watch homes and neighborhoods. Agents do not inquire or reserve a property.", "home", 20),
    ("shopping", "Shopping & Deals", "Watch price and availability. Agents do not purchase.", "cart", 30),
    ("business", "Business & Sales", "Watch public leads, competitors, and suppliers. Agents do not message prospects.", "work", 40),
    ("finance", "Finance & Investments", "Watch public market and filing news. Agents do not trade or move money.", "bank", 50),
    ("technology", "Technology & IT", "Watch public technology notices and releases.", "tech", 60),
    ("education", "Education & Research", "Watch courses, papers, and research topics. Agents do not submit forms.", "book", 70),
    ("travel", "Travel & Tourism", "Report fares and trips with a source and time. Agents do not book.", "trip", 80),
    ("marketing", "Marketing & Content", "Watch public trends and content topics. Agents do not post.", "news", 90),
    ("health", "Health & Wellness", "Watch public health notices. Agents do not give medical advice or book care.", "care", 100),
    ("government", "Government & Legal", "Watch public regulations and programs. Agents do not file forms.", "gov", 110),
    ("engineering", "Engineering & HVAC", "Watch public building, energy, and HVAC documents.", "gear", 120),
]


TEMPLATES = [
    _demo(
        "job-hunter",
        "Job Hunter Agent",
        "jobs",
        "Looks for open roles that match the job title, city, and pay in your request, such as “HVAC technician Miami under 80000”. Each result is a listing page. It does not apply or message the employer.",
        ["keywords", "min_annual", "employment_type", "arrangement", "location", "exclude"],
    ),
    _planned(
        "salary-tracker",
        "Salary Tracker Agent",
        "jobs",
        "Looks up published pay ranges for the role and city you write, such as “HVAC technician Miami”. Results are salary guides and pay reports. It does not apply for a job.",
    ),
    _planned(
        "remote-jobs",
        "Remote Jobs Agent",
        "jobs",
        "Looks for remote and work-from-home listings for the role you name. Put the job title in the request. Results are listing pages. It does not apply or contact employers.",
    ),
    _planned(
        "career-development",
        "Certifications & Career Development Agent",
        "jobs",
        "Looks for certifications, exams, and courses for the skill you name, such as “EPA 608”. Results are program and exam pages. It does not enroll you.",
    ),
    _demo(
        "real-estate",
        "Home Buyer Agent",
        "real-estate",
        "Looks for homes for sale that match the city, bedrooms, and budget in your request, such as “2 bed house under 400000 in Tampa”. Results are listing pages. It does not inquire or reserve a home.",
        ["keywords", "max_price", "bedrooms", "region", "exclude"],
    ),
    _planned(
        "apartment-finder",
        "Apartment Finder Agent",
        "real-estate",
        "Looks for apartments and condos that match the city, beds, and baths you write. Results are listing pages. It does not apply, schedule a tour, or contact a landlord.",
    ),
    _planned(
        "price-reduction",
        "Property Price Reduction Agent",
        "real-estate",
        "Looks for homes whose asking price was cut, in the city and price range you write. Results are listing pages that mention a reduction. It does not contact the seller.",
    ),
    _planned(
        "neighborhood-research",
        "Neighborhood Research Agent",
        "real-estate",
        "Looks up the neighborhood you name: schools, transit, safety notes, and recent sales. Put the neighborhood and city in the request. It does not contact an agent.",
    ),
    _demo(
        "shopping",
        "Product Price Tracker Agent",
        "shopping",
        "Looks for the product you name and keeps pages at or under the price you set, such as “air purifier under 120”. Results are product pages. It does not purchase.",
        ["product", "keywords", "max_price", "exclude"],
    ),
    _planned(
        "product-availability",
        "Product Availability Agent",
        "shopping",
        "Looks for the product you name and keeps pages that say it is in stock. Put the exact product in the request. It does not purchase or place a hold.",
    ),
    _planned(
        "discounts",
        "Discounts & Coupons Agent",
        "shopping",
        "Looks for coupons, promo codes, and sale pages for the store or product you name. Results are deal pages. It does not redeem a code or buy.",
    ),
    _planned(
        "product-comparison",
        "Product Comparison Agent",
        "shopping",
        "Looks up the products you name and saves review and spec pages, such as “compare Dyson V15 and Shark”. Write both products in the request. It does not purchase.",
    ),
    _planned(
        "lead-generation",
        "Lead Generation Agent",
        "business",
        "Looks for public company pages that match the customer you describe, such as “property managers in Miami”. Results are company sites. It does not email or call them.",
    ),
    _planned(
        "competitor-monitoring",
        "Competitor Monitoring Agent",
        "business",
        "Looks up the competitor you name and saves their pricing, product, and news pages. Write the company name in the request. It does not contact that company.",
    ),
    _planned(
        "government-contracts",
        "Government Contracts Agent",
        "business",
        "Looks for public contract notices and solicitations that match the work you describe. Results are bid and award pages. It does not submit a bid.",
    ),
    _planned(
        "supplier-research",
        "Supplier Research Agent",
        "business",
        "Looks for suppliers of the part or service you name, such as “commercial HVAC filters”. Results are vendor pages. It does not place an order.",
    ),
    _planned(
        "market-news",
        "Market News Agent",
        "finance",
        "Looks for recent news on the market, sector, or ticker you name. Results are news articles. It does not trade or move money.",
    ),
    _planned(
        "interest-rates",
        "Interest Rate Monitoring Agent",
        "finance",
        "Looks up mortgage, savings, and federal rate pages for the rate you name. Results are rate tables and announcements. It does not apply for a loan.",
    ),
    _planned(
        "economic-reports",
        "Economic Reports Agent",
        "finance",
        "Looks for the public report you name, such as “CPI” or “jobs report”. Results are the report pages. It does not give investment advice.",
    ),
    _planned(
        "company-filings",
        "Company Filings Agent",
        "finance",
        "Looks for filings and earnings pages for the company you name. Results are filing and investor pages. It does not trade.",
    ),
    _planned(
        "cybersecurity-alerts",
        "Cybersecurity Alerts Agent",
        "technology",
        "Looks for public vulnerability and security notices for the product you name, such as “Fortinet” or “Windows”. Results are advisory pages. It does not change your systems.",
    ),
    _planned(
        "software-updates",
        "Software Updates Agent",
        "technology",
        "Looks for release notes and version pages for the software you name. Results are the vendor’s update pages. It does not install anything.",
    ),
    _planned(
        "hardware-releases",
        "Hardware Releases Agent",
        "technology",
        "Looks for announcements and spec pages for the device you name. Results are product and news pages. It does not purchase.",
    ),
    _planned(
        "technology-research",
        "Technology Research Agent",
        "technology",
        "Looks up the technology topic you write and saves explainers and documentation. Put the topic in one sentence. It does not change your systems.",
    ),
    _planned(
        "scholarship-finder",
        "Scholarship Finder Agent",
        "education",
        "Looks for scholarships that match the field, school, or deadline you write. Results are scholarship pages. It does not submit an application.",
    ),
    _planned(
        "online-courses",
        "Online Courses Agent",
        "education",
        "Looks for courses on the subject you name, such as “Python for beginners”. Results are course pages. It does not enroll you.",
    ),
    _planned(
        "scientific-papers",
        "Scientific Papers Agent",
        "education",
        "Looks for papers on the topic you write. Results are paper and abstract pages. It does not submit a manuscript.",
    ),
    _planned(
        "academic-research",
        "Academic Research Assistant Agent",
        "education",
        "Looks up the research question you write and saves papers, explainers, and source pages. Put the question in one sentence. It does not write or submit the paper for you.",
    ),
    _demo(
        "research-monitor",
        "Research Monitor",
        "education",
        "Looks up the subject you write and saves pages about it each time you run search. Put the subject in one sentence. It does not submit forms.",
        ["keywords", "exclude"],
    ),
    _demo(
        "custom-research",
        "Custom Research Agent",
        "education",
        "Looks up whatever you describe in one sentence and saves the pages that match. Use this when none of the other agents fit. It does not book, buy, or contact anyone.",
        ["keywords", "exclude"],
    ),
    _demo(
        "travel-watch",
        "Flight Deals Agent",
        "travel",
        "Looks for flights from the origin to the destination on the dates you pick, under the price in your request. Results open that route on Google Flights, Kayak, and Expedia. It does not book the ticket.",
        ["origin", "destination", "keywords", "max_price", "exclude"],
    ),
    _planned(
        "hotel-finder",
        "Hotel Finder Agent",
        "travel",
        "Looks for hotels in the destination you enter, for the dates you pick. Results open that stay on hotel search pages. It does not reserve a room.",
    ),
    _planned(
        "travel-requirements",
        "Travel Requirements Agent",
        "travel",
        "Looks up entry rules, visas, and travel notices for the destination, plus flight pages for that origin, destination, and those dates. It does not book a ticket or file a visa application.",
    ),
    _planned(
        "vacation-packages",
        "Vacation Package Agent",
        "travel",
        "Looks for flight-and-stay packages from the origin to the destination on the dates you pick. Results are package pages for that trip. It does not book the trip.",
    ),
    _planned(
        "youtube-trends",
        "YouTube Trends Agent",
        "marketing",
        "Looks for videos and trend pages about the topic you write. Results are video and trend pages. It does not post or comment.",
    ),
    _planned(
        "seo-research",
        "SEO Research Agent",
        "marketing",
        "Looks up the phrase you write and saves pages that rank for it. Put the words a person would search. It does not change your site.",
    ),
    _planned(
        "social-trends",
        "Social Media Trends Agent",
        "marketing",
        "Looks for public posts and trend pages about the topic you write. Results are those public pages. It does not post or message anyone.",
    ),
    _planned(
        "content-ideas",
        "Content Ideas Agent",
        "marketing",
        "Looks for questions and articles people publish about the topic you write, so you can see what to cover. Results are those pages. It does not publish a post.",
    ),
    _planned(
        "medical-research",
        "Medical Research Agent",
        "health",
        "Looks up the condition or treatment you name and saves public medical pages. These are source links, not a diagnosis. It does not book care.",
    ),
    _planned(
        "health-news",
        "Health News Agent",
        "health",
        "Looks for recent public health news on the topic you write. Results are news pages. It does not give medical advice.",
    ),
    _planned(
        "product-recall",
        "Product Recall Agent",
        "health",
        "Looks for recall notices for the product or brand you name. Results are recall pages. It does not file a claim.",
    ),
    _planned(
        "wellness-research",
        "Wellness Research Agent",
        "health",
        "Looks up the wellness topic you write, such as sleep or nutrition, and saves public explainers. It does not give medical advice.",
    ),
    _planned(
        "regulation-changes",
        "Regulation Changes Agent",
        "government",
        "Looks for new or updated rules on the subject you write, such as “Florida building code”. Results are official notice pages. It does not file a form.",
    ),
    _planned(
        "public-records",
        "Public Records Research Agent",
        "government",
        "Looks for public record indexes and document pages for the office or topic you name. Results are those pages. It does not request a record for you.",
    ),
    _planned(
        "immigration-updates",
        "Immigration Updates Agent",
        "government",
        "Looks for visa, status, and policy pages for the country and visa type you write. Results are official pages. It does not file an application.",
    ),
    _planned(
        "government-programs",
        "Government Programs Agent",
        "government",
        "Looks for public programs and benefits that match what you describe, such as “small business grants Florida”. Results are program pages. It does not apply.",
    ),
    _planned(
        "building-automation",
        "Building Automation Technology Agent",
        "engineering",
        "Looks for building-controls products and guides that match the system you name, such as “BACnet thermostat”. Results are product and manual pages. It does not configure equipment.",
    ),
    _planned(
        "hvac-documentation",
        "HVAC Equipment Documentation Agent",
        "engineering",
        "Looks for manuals, submittals, and spec sheets for the equipment you write. Put the brand and model in the request. It does not contact the manufacturer.",
    ),
    _planned(
        "energy-regulations",
        "Energy Regulations Agent",
        "engineering",
        "Looks for energy codes and efficiency rules for the place you name, such as “Florida energy code commercial”. Results are code and notice pages. It does not file a permit.",
    ),
    _planned(
        "hvac-news",
        "HVAC Industry News Agent",
        "engineering",
        "Looks for industry news on the HVAC topic you write. Results are news and association pages. It does not contact vendors.",
    ),
]

EXTRAS = {"research-monitor", "custom-research"}


def ensure_catalog(session: Session) -> None:
    for slug, name, description, icon, sort_order in CATEGORIES:
        row = session.scalar(select(Category).where(Category.slug == slug))
        if row is None:
            session.add(
                Category(slug=slug, name=name, description=description, icon=icon, sort_order=sort_order)
            )
        else:
            row.name = name
            row.description = description
            row.icon = icon
            row.sort_order = sort_order
    session.flush()
    for item in TEMPLATES:
        row = session.scalar(select(AgentTemplate).where(AgentTemplate.slug == item["slug"]))
        if row is None:
            session.add(AgentTemplate(**item))
            continue
        for key, value in item.items():
            setattr(row, key, value)


def catalog_counts() -> dict:
    requested = [item for item in TEMPLATES if item["slug"] not in EXTRAS]
    return {
        "categories": len(CATEGORIES),
        "templates": len(TEMPLATES),
        "requested": len(requested),
        "demo": len([item for item in TEMPLATES if item["availability"] == "demo"]),
        "planned": len([item for item in TEMPLATES if item["availability"] == "planned"]),
    }


if catalog_counts()["categories"] != 12 or catalog_counts()["requested"] != 48:
    raise RuntimeError("The agent catalog must contain 12 categories and 48 templates.")
