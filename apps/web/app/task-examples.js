const TASK_EXAMPLES = {
  "job-hunter": {
    placeholder: "HVAC technician in Miami under 80000",
    help: "Job title, city, and a pay limit if you have one.",
  },
  "salary-tracker": {
    placeholder: "HVAC technician salary in Miami",
    help: "Role and city. Results are pay guides.",
  },
  "remote-jobs": {
    placeholder: "Remote accountant",
    help: "The job title. Results are remote listings.",
  },
  "career-development": {
    placeholder: "EPA 608 certification",
    help: "The certification or skill. Results are exam and course pages.",
  },
  "real-estate": {
    placeholder: "2 bed house under 400000 in Tampa",
    help: "City, bedrooms, and budget. Results are homes for sale.",
  },
  "apartment-finder": {
    placeholder: "2 bed 2 bath apartment in Tampa",
    help: "City, beds, and baths. Results are apartment listings.",
  },
  "price-reduction": {
    placeholder: "Price cuts on houses under 400000 in Tampa",
    help: "City and budget. Results are listings whose price dropped.",
  },
  "neighborhood-research": {
    placeholder: "Seminole Heights in Tampa",
    help: "Neighborhood and city. Results cover schools, transit, and recent sales.",
  },
  "shopping": {
    placeholder: "Air purifier under 120",
    help: "Product and a top price. Results are product pages.",
  },
  "product-availability": {
    placeholder: "Nintendo Switch in stock",
    help: "The exact product. Results are pages that say it is in stock.",
  },
  "discounts": {
    placeholder: "Home Depot coupon",
    help: "Store or product. Results are sale and coupon pages.",
  },
  "product-comparison": {
    placeholder: "Compare Dyson V15 and Shark",
    help: "Name both products. Results are review and spec pages.",
  },
  "lead-generation": {
    placeholder: "Property managers in Miami",
    help: "The kind of company and the city. Results are company sites.",
  },
  "competitor-monitoring": {
    placeholder: "Carrier pricing and news",
    help: "The company name. Results are their product and news pages.",
  },
  "government-contracts": {
    placeholder: "HVAC maintenance contracts in Florida",
    help: "The work you can do. Results are bid and award pages.",
  },
  "supplier-research": {
    placeholder: "Commercial HVAC filter suppliers",
    help: "The part or service. Results are vendor pages.",
  },
  "market-news": {
    placeholder: "Mortgage rate news",
    help: "A market, sector, or ticker. Results are news articles.",
  },
  "interest-rates": {
    placeholder: "30 year mortgage rates",
    help: "The rate you care about. Results are rate tables.",
  },
  "economic-reports": {
    placeholder: "Latest CPI report",
    help: "The report name. Results are the official pages.",
  },
  "company-filings": {
    placeholder: "Apple earnings filings",
    help: "The company name. Results are filing and investor pages.",
  },
  "cybersecurity-alerts": {
    placeholder: "Fortinet security advisories",
    help: "The product name. Results are advisory pages.",
  },
  "software-updates": {
    placeholder: "Windows 11 release notes",
    help: "The software name. Results are the vendor’s update pages.",
  },
  "hardware-releases": {
    placeholder: "Synology NAS release",
    help: "The device. Results are product and news pages.",
  },
  "technology-research": {
    placeholder: "BACnet building controls",
    help: "The topic in one sentence. Results are explainers and documentation.",
  },
  "scholarship-finder": {
    placeholder: "Engineering scholarships in Florida",
    help: "Field, school, or deadline. Results are scholarship pages.",
  },
  "online-courses": {
    placeholder: "Python for beginners",
    help: "The subject. Results are course pages.",
  },
  "scientific-papers": {
    placeholder: "Heat pump efficiency papers",
    help: "The research topic. Results are paper pages.",
  },
  "academic-research": {
    placeholder: "How heat pumps perform in humid climates",
    help: "The question in one sentence. Results are papers and source pages.",
  },
  "research-monitor": {
    placeholder: "Florida building energy code updates",
    help: "The subject. Each search saves pages about it.",
  },
  "custom-research": {
    placeholder: "Public grants for small HVAC companies in Florida",
    help: "Use this when no other agent fits. One sentence.",
  },
  "travel-watch": {
    placeholder: "Flights under 300",
    help: "Add a price or extra detail. Origin, destination, and dates are filled with an example you can change.",
    origin: "Miami",
    destination: "Phoenix",
    depart: "2026-12-15",
    back: "2026-12-22",
  },
  "hotel-finder": {
    placeholder: "Hotel under 180 a night",
    help: "Add a price or the kind of stay. Destination and dates are filled with an example you can change.",
    destination: "Phoenix",
    depart: "2026-12-15",
    back: "2026-12-22",
  },
  "travel-requirements": {
    placeholder: "Visa and entry rules for this trip",
    help: "Say what to check, such as a visa or an entry notice. The route is an example you can change.",
    origin: "Miami",
    destination: "Phoenix",
    depart: "2026-12-15",
    back: "2026-12-22",
  },
  "vacation-packages": {
    placeholder: "Flight and hotel package under 900",
    help: "Add a budget or the kind of trip. Origin, destination, and dates are an example you can change.",
    origin: "Miami",
    destination: "Phoenix",
    depart: "2026-12-15",
    back: "2026-12-22",
  },
  "youtube-trends": {
    placeholder: "Heat pump installation videos",
    help: "The topic. Results are video and trend pages.",
  },
  "seo-research": {
    placeholder: "HVAC repair near me",
    help: "The phrase a person would search. Results are pages that rank for it.",
  },
  "social-trends": {
    placeholder: "Heat pump posts this month",
    help: "The topic. Results are public posts and trend pages.",
  },
  "content-ideas": {
    placeholder: "Questions people ask about home air quality",
    help: "The topic you might write about. Results are articles and questions.",
  },
  "medical-research": {
    placeholder: "Type 2 diabetes treatment guidelines",
    help: "Condition or treatment. These are source links, not a diagnosis.",
  },
  "health-news": {
    placeholder: "Flu season news in Florida",
    help: "The health topic. Results are news pages.",
  },
  "product-recall": {
    placeholder: "Infant formula recalls",
    help: "Product or brand. Results are recall notices.",
  },
  "wellness-research": {
    placeholder: "Sleep habits for shift workers",
    help: "The wellness topic. Results are public explainers.",
  },
  "regulation-changes": {
    placeholder: "Florida building code changes",
    help: "The rule or place. Results are official notices.",
  },
  "public-records": {
    placeholder: "Miami-Dade property records",
    help: "The office or topic. Results are record indexes and document pages.",
  },
  "immigration-updates": {
    placeholder: "US tourist visa rules",
    help: "Country and visa type. Results are official pages.",
  },
  "government-programs": {
    placeholder: "Small business grants in Florida",
    help: "The program you want. Results are program pages.",
  },
  "building-automation": {
    placeholder: "BACnet thermostat",
    help: "The system or product. Results are manuals and product pages.",
  },
  "hvac-documentation": {
    placeholder: "Carrier 24ACC6 manual",
    help: "Brand and model. Results are manuals and spec sheets.",
  },
  "energy-regulations": {
    placeholder: "Florida commercial energy code",
    help: "The place and the code. Results are code and notice pages.",
  },
  "hvac-news": {
    placeholder: "Commercial heat pump news",
    help: "The HVAC topic. Results are news and association pages.",
  },
};

export function taskExample(slug) {
  return TASK_EXAMPLES[slug] || {
    placeholder: "The subject to look up, in one sentence",
    help: "Write what this agent should look for.",
  };
}
