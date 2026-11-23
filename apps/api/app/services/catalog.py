from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AgentTemplate, Category

_FORBIDDEN = ["apply", "purchase", "book", "contact", "shell", "filesystem"]
_OUTPUT = "Title, summary, source URL, retrieval time, matched criteria, missed criteria, and freshness."


def _planned(slug: str, name: str, category: str) -> dict:
    return _demo(
        slug,
        name,
        category,
        f"{name} returns labeled demo fixtures for this topic. It does not take an action on your behalf.",
        ["keywords", "exclude"],
    )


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
        "Watch job listings against title, pay, location, and exclusion terms. Demo fixtures only. It does not apply or contact employers.",
        ["keywords", "min_annual", "employment_type", "arrangement", "location", "exclude"],
    ),
    _planned("salary-tracker", "Salary Tracker Agent", "jobs"),
    _planned("remote-jobs", "Remote Jobs Agent", "jobs"),
    _planned("career-development", "Certifications & Career Development Agent", "jobs"),
    _demo(
        "real-estate",
        "Home Buyer Agent",
        "real-estate",
        "Watch listings against budget, region, and property filters. Demo fixtures only. It does not inquire or reserve a property.",
        ["keywords", "max_price", "bedrooms", "region", "exclude"],
    ),
    _planned("apartment-finder", "Apartment Finder Agent", "real-estate"),
    _planned("price-reduction", "Property Price Reduction Agent", "real-estate"),
    _planned("neighborhood-research", "Neighborhood Research Agent", "real-estate"),
    _demo(
        "shopping",
        "Product Price Tracker Agent",
        "shopping",
        "Watch a named product against a maximum price. Demo fixtures only. It does not purchase.",
        ["product", "keywords", "max_price", "exclude"],
    ),
    _planned("product-availability", "Product Availability Agent", "shopping"),
    _planned("discounts", "Discounts & Coupons Agent", "shopping"),
    _planned("product-comparison", "Product Comparison Agent", "shopping"),
    _planned("lead-generation", "Lead Generation Agent", "business"),
    _planned("competitor-monitoring", "Competitor Monitoring Agent", "business"),
    _planned("government-contracts", "Government Contracts Agent", "business"),
    _planned("supplier-research", "Supplier Research Agent", "business"),
    _planned("market-news", "Market News Agent", "finance"),
    _planned("interest-rates", "Interest Rate Monitoring Agent", "finance"),
    _planned("economic-reports", "Economic Reports Agent", "finance"),
    _planned("company-filings", "Company Filings Agent", "finance"),
    _planned("cybersecurity-alerts", "Cybersecurity Alerts Agent", "technology"),
    _planned("software-updates", "Software Updates Agent", "technology"),
    _planned("hardware-releases", "Hardware Releases Agent", "technology"),
    _planned("technology-research", "Technology Research Agent", "technology"),
    _planned("scholarship-finder", "Scholarship Finder Agent", "education"),
    _planned("online-courses", "Online Courses Agent", "education"),
    _planned("scientific-papers", "Scientific Papers Agent", "education"),
    _planned("academic-research", "Academic Research Assistant Agent", "education"),
    _demo(
        "research-monitor",
        "Research Monitor",
        "education",
        "Watch topics and sources, then summarize with citations. Demo fixtures only. It does not submit forms.",
        ["keywords", "exclude"],
    ),
    _demo(
        "custom-research",
        "Custom Research Agent",
        "education",
        "A constrained research goal with the mock source and a schedule. Demo fixtures only. No shell, filesystem, or open network access.",
        ["keywords", "exclude"],
    ),
    _demo(
        "travel-watch",
        "Flight Deals Agent",
        "travel",
        "Report fares and routes with source and time. Demo fixtures only. It does not book.",
        ["origin", "destination", "keywords", "max_price", "exclude"],
    ),
    _planned("hotel-finder", "Hotel Finder Agent", "travel"),
    _planned("travel-requirements", "Travel Requirements Agent", "travel"),
    _planned("vacation-packages", "Vacation Package Agent", "travel"),
    _planned("youtube-trends", "YouTube Trends Agent", "marketing"),
    _planned("seo-research", "SEO Research Agent", "marketing"),
    _planned("social-trends", "Social Media Trends Agent", "marketing"),
    _planned("content-ideas", "Content Ideas Agent", "marketing"),
    _planned("medical-research", "Medical Research Agent", "health"),
    _planned("health-news", "Health News Agent", "health"),
    _planned("product-recall", "Product Recall Agent", "health"),
    _planned("wellness-research", "Wellness Research Agent", "health"),
    _planned("regulation-changes", "Regulation Changes Agent", "government"),
    _planned("public-records", "Public Records Research Agent", "government"),
    _planned("immigration-updates", "Immigration Updates Agent", "government"),
    _planned("government-programs", "Government Programs Agent", "government"),
    _planned("building-automation", "Building Automation Technology Agent", "engineering"),
    _planned("hvac-documentation", "HVAC Equipment Documentation Agent", "engineering"),
    _planned("energy-regulations", "Energy Regulations Agent", "engineering"),
    _planned("hvac-news", "HVAC Industry News Agent", "engineering"),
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
