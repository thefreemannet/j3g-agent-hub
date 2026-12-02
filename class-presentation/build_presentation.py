"""Class deck for the J3G Agent Hub. Widescreen slides, real code, every agent."""

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

W, H = 13.333, 7.5
BG = RGBColor(0x0B, 0x12, 0x20)
PANEL = RGBColor(0x15, 0x22, 0x38)
PANEL_2 = RGBColor(0x1B, 0x2C, 0x46)
CYAN = RGBColor(0x3E, 0xE0, 0xD2)
WHITE = RGBColor(0xF4, 0xF7, 0xFB)
MUTED = RGBColor(0xA9, 0xB8, 0xCC)
GOLD = RGBColor(0xE8, 0xC1, 0x6A)
LINE = RGBColor(0x2A, 0x40, 0x60)
CODE_BG = RGBColor(0x0A, 0x16, 0x28)

OUT = r"Z:\MultiAiAgents\class-presentation\J3G_Agent_Hub_Class.pptx"


def _run(paragraph, text, size, color, bold=False, font="Calibri", align=None):
    paragraph.alignment = align or paragraph.alignment
    run = paragraph.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = font
    return run


def add_text(slide, text, left, top, width, height, size=18, color=WHITE, bold=False, font="Calibri", align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = box.text_frame
    frame.word_wrap = True
    frame.auto_size = None
    frame.margin_left = Emu(0)
    frame.margin_right = Emu(0)
    frame.margin_top = Emu(0)
    frame.margin_bottom = Emu(0)
    try:
        frame._txBody.bodyPr.set("anchor", {MSO_ANCHOR.TOP: "t", MSO_ANCHOR.MIDDLE: "ctr", MSO_ANCHOR.BOTTOM: "b"}[anchor])
    except Exception:
        pass
    paragraph = frame.paragraphs[0]
    paragraph.alignment = align
    paragraph.space_before = Pt(0)
    paragraph.space_after = Pt(0)
    _run(paragraph, text, size, color, bold, font, align)
    return box


def add_lines(slide, lines, left, top, width, height, size=15, color=WHITE, font="Calibri", bold=False, spacing=6):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = Emu(0)
    frame.margin_right = Emu(0)
    frame.margin_top = Emu(0)
    frame.margin_bottom = Emu(0)
    for index, line in enumerate(lines):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = PP_ALIGN.LEFT
        paragraph.space_before = Pt(0)
        paragraph.space_after = Pt(spacing)
        _run(paragraph, line, size, color, bold, font)
    return box


def rect(slide, left, top, width, height, fill, line=None, radius=0.08):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(1.25)
    try:
        shape.adjustments[0] = radius
    except Exception:
        pass
    shape.shadow.inherit = False
    return shape


def bar(slide, left, top, width, height, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def paint(slide):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = BG
    bar(slide, 0, 0, W, 0.06, CYAN)


def note(slide, text):
    slide.notes_slide.notes_text_frame.text = text


class Deck:
    def __init__(self):
        self.prs = Presentation()
        self.prs.slide_width = Inches(W)
        self.prs.slide_height = Inches(H)
        self.prs.core_properties.title = "J3G Agent Hub — Class presentation"
        self.prs.core_properties.subject = "Agents"
        self.numbers = []
        self.count = 0

    def blank(self):
        self.count += 1
        slide = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        paint(slide)
        return slide

    def footer(self, slide, section):
        add_text(slide, section, 0.55, 7.12, 8.5, 0.28, 12, MUTED)
        box = add_text(slide, str(self.count), 11.4, 7.12, 1.4, 0.28, 12, MUTED, align=PP_ALIGN.RIGHT)
        self.numbers.append(box)

    def finish(self):
        total = self.count
        for box in self.numbers:
            run = box.text_frame.paragraphs[0].runs[0]
            current = run.text
            run.text = f"{current}  /  {total}"
        self.prs.save(OUT)
        return OUT


CATEGORIES = [
    (
        "Jobs & Careers",
        "Open roles, pay, and certifications. The agent does not apply or contact an employer.",
        [
            ("Job Hunter", "HVAC technician in Miami under 80000", "Job listing pages for that title, city, and pay.", "Does not apply or message the employer."),
            ("Salary Tracker", "HVAC technician salary in Miami", "Published pay ranges and salary guides.", "Does not apply for a job."),
            ("Remote Jobs", "Remote accountant", "Work-from-home listings for that title.", "Does not contact employers."),
            ("Certifications & Career", "EPA 608 certification", "Exam, course, and certification pages.", "Does not enroll you."),
        ],
    ),
    (
        "Real Estate",
        "Homes, apartments, price cuts, and neighborhoods. The agent does not contact a landlord or reserve a home.",
        [
            ("Home Buyer", "2 bed house under 400000 in Tampa", "Homes for sale that match the city, beds, and budget.", "Does not inquire or reserve a home."),
            ("Apartment Finder", "2 bed 2 bath apartment in Tampa", "Apartment and condo listing pages.", "Does not schedule a tour or contact a landlord."),
            ("Price Reduction", "Price cuts on houses under 400000 in Tampa", "Listings whose asking price was cut.", "Does not contact the seller."),
            ("Neighborhood Research", "Seminole Heights in Tampa", "Schools, transit, and recent sales pages.", "Does not contact an agent."),
        ],
    ),
    (
        "Shopping & Deals",
        "Price, stock, coupons, and comparisons. The agent does not purchase.",
        [
            ("Product Price Tracker", "Air purifier under 120", "Product pages at or under that price.", "Does not purchase."),
            ("Product Availability", "Nintendo Switch in stock", "Pages that say the product is in stock.", "Does not place a hold."),
            ("Discounts & Coupons", "Home Depot coupon", "Sale pages and published promo codes.", "Does not redeem a code or buy."),
            ("Product Comparison", "Compare Dyson V15 and Shark", "Review and specification pages for both products.", "Does not purchase."),
        ],
    ),
    (
        "Business & Sales",
        "Public companies, competitors, bids, and suppliers. The agent does not message anyone or place an order.",
        [
            ("Lead Generation", "Property managers in Miami", "Public company pages for that kind of customer.", "Does not email or call them."),
            ("Competitor Monitoring", "Carrier pricing and news", "That company's pricing, product, and news pages.", "Does not contact the company."),
            ("Government Contracts", "HVAC maintenance contracts in Florida", "Public bid and award notices.", "Does not submit a bid."),
            ("Supplier Research", "Commercial HVAC filter suppliers", "Vendor pages for that part or service.", "Does not place an order."),
        ],
    ),
    (
        "Finance & Investments",
        "Public news, rates, reports, and filings. The agent does not trade or move money.",
        [
            ("Market News", "Mortgage rate news", "Recent articles on that market or ticker.", "Does not trade."),
            ("Interest Rate Monitoring", "30 year mortgage rates", "Rate tables and rate announcements.", "Does not apply for a loan."),
            ("Economic Reports", "Latest CPI report", "The public report page.", "Does not give investment advice."),
            ("Company Filings", "Apple earnings filings", "Filing and investor pages for that company.", "Does not trade."),
        ],
    ),
    (
        "Technology & IT",
        "Advisories, release notes, hardware news, and documentation. The agent does not change a computer.",
        [
            ("Cybersecurity Alerts", "Fortinet security advisories", "Public vulnerability and advisory pages.", "Does not change your systems."),
            ("Software Updates", "Windows 11 release notes", "The vendor's version and update pages.", "Does not install software."),
            ("Hardware Releases", "New NAS announcements", "Announcement and specification pages.", "Does not purchase."),
            ("Technology Research", "BACnet building controls", "Explainers and documentation for that topic.", "Does not change your systems."),
        ],
    ),
    (
        "Education & Research",
        "Scholarships, courses, papers, and any subject that has no better template.",
        [
            ("Scholarship Finder", "Engineering scholarships in Florida", "Scholarship pages for that field or school.", "Does not submit an application."),
            ("Online Courses", "Python for beginners", "Course pages for that subject.", "Does not enroll you."),
            ("Scientific Papers", "Heat pump efficiency papers", "Paper and abstract pages.", "Does not submit a manuscript."),
            ("Academic Research", "How heat pumps perform in humid climates", "Papers, explainers, and source pages.", "Does not write the paper."),
            ("Research Monitor", "Florida building energy code updates", "Pages about that subject each time search runs.", "Does not submit a form."),
            ("Custom Research", "Grants for small HVAC companies in Florida", "Pages for a sentence no other agent fits.", "Does not book, buy, or contact anyone."),
        ],
    ),
    (
        "Travel & Tourism",
        "Origin, destination, and dates are fields. The sentence adds a price or the kind of check. Nothing is booked.",
        [
            ("Flight Deals", "Flights under 300", "Google Flights, Kayak, and Expedia for that route and those dates.", "Does not book the ticket."),
            ("Hotel Finder", "Hotel under 180 a night", "A hotel search for that destination and those dates.", "Does not reserve a room."),
            ("Travel Requirements", "Visa and entry rules for this trip", "Entry, visa, and flight pages for that destination.", "Does not file a visa application."),
            ("Vacation Package", "Flight and hotel package under 900", "Package pages for that origin, destination, and dates.", "Does not book the trip."),
        ],
    ),
    (
        "Marketing & Content",
        "Public trends and topics to cover. The agent does not post or change a website.",
        [
            ("YouTube Trends", "Heat pump installation videos", "Video and trend pages for that topic.", "Does not post or comment."),
            ("SEO Research", "HVAC repair near me", "Pages that rank for the phrase a person would search.", "Does not change your site."),
            ("Social Media Trends", "Heat pump posts this month", "Public posts and trend pages.", "Does not message anyone."),
            ("Content Ideas", "Questions about home air quality", "Articles and questions people already publish.", "Does not publish a post."),
        ],
    ),
    (
        "Health & Wellness",
        "Public medical pages, news, and recalls. These are sources, not a diagnosis or medical advice.",
        [
            ("Medical Research", "Type 2 diabetes treatment guidelines", "Public pages about that condition or treatment.", "Does not book care or diagnose."),
            ("Health News", "Flu season news in Florida", "Recent public health news.", "Does not give medical advice."),
            ("Product Recall", "Infant formula recalls", "Recall notices for that product or brand.", "Does not file a claim."),
            ("Wellness Research", "Sleep habits for shift workers", "Public explainers on that wellness topic.", "Does not give medical advice."),
        ],
    ),
    (
        "Government & Legal",
        "Official notices, records, visas, and programs. The agent does not file a form.",
        [
            ("Regulation Changes", "Florida building code changes", "Official pages for new or updated rules.", "Does not file a form."),
            ("Public Records", "Miami-Dade property records", "Record indexes and document pages.", "Does not request a record for you."),
            ("Immigration Updates", "US tourist visa rules", "Official visa and policy pages.", "Does not file an application."),
            ("Government Programs", "Small business grants in Florida", "Program pages that match the description.", "Does not apply."),
        ],
    ),
    (
        "Engineering & HVAC",
        "Controls, equipment manuals, energy codes, and trade news. The agent does not configure equipment.",
        [
            ("Building Automation", "BACnet thermostat", "Product and manual pages for that system.", "Does not configure equipment."),
            ("HVAC Documentation", "Carrier 24ACC6 manual", "Manuals, submittals, and spec sheets.", "Does not contact the manufacturer."),
            ("Energy Regulations", "Florida commercial energy code", "Energy code and efficiency notices.", "Does not file a permit."),
            ("HVAC Industry News", "Commercial heat pump news", "Trade news and association pages.", "Does not contact vendors."),
        ],
    ),
]


def title_slide(deck):
    slide = deck.blank()
    add_text(slide, "CLASS TOPIC  ·  AGENTS", 0.7, 1.55, 10, 0.35, 16, CYAN, True)
    add_text(slide, "J3G Agent Hub", 0.7, 2.05, 12, 0.9, 60, WHITE, True)
    add_text(slide, "A multi-agent search desk.", 0.7, 3.05, 11, 0.55, 28, WHITE)
    add_text(
        slide,
        "Forty-eight specialists. One search program.\nEach agent reads a request, looks on the public web, and saves the links.",
        0.7,
        3.85,
        9.5,
        1.1,
        20,
        MUTED,
    )
    bar(slide, 0.7, 5.2, 2.2, 0.06, CYAN)
    add_text(slide, "It does not book, buy, apply, or contact anyone.", 0.7, 5.45, 10, 0.4, 18, GOLD)
    note(slide, "Open on the title. Say this is the Agents assignment: many specialists, one shared runner, links only.")


def agenda_slide(deck):
    slide = deck.blank()
    add_text(slide, "TODAY", 0.55, 0.28, 4, 0.28, 13, CYAN, True)
    add_text(slide, "Five parts.", 0.55, 0.58, 10, 0.6, 36, WHITE, True)
    items = [
        ("01", "The product", "What a person does, from the marketplace to a saved link."),
        ("02", "The program", "The request check, the search sentence, the web call, and the travel links."),
        ("03", "Each agent", "All 12 groups: what you type, what comes back, what it will not do."),
        ("04", "The boundary", "The same rules on every agent."),
        ("05", "The demo", "Create one agent in class and open a result."),
    ]
    for index, (num, title, body) in enumerate(items):
        top = 1.5 + index * 1.05
        rect(slide, 0.55, top, 12.2, 0.92, PANEL)
        add_text(slide, num, 0.8, top + 0.22, 0.8, 0.45, 22, CYAN, True)
        add_text(slide, title, 1.8, top + 0.12, 4.2, 0.38, 20, WHITE, True)
        add_text(slide, body, 1.8, top + 0.48, 10.4, 0.34, 15, MUTED)
    deck.footer(slide, "Overview")


def product_slide(deck):
    slide = deck.blank()
    add_text(slide, "THE PRODUCT", 0.55, 0.28, 6, 0.28, 13, CYAN, True)
    add_text(slide, "One place to keep a search running.", 0.55, 0.58, 12, 0.55, 32, WHITE, True)
    cards = [
        ("1", "Pick an agent", "Marketplace shows 48 templates in 12 groups. A click opens what that agent does and the form to create it."),
        ("2", "Write the request", "One example sentence, plus words to require or skip. Travel agents also take origin, destination, and dates."),
        ("3", "Run search", "The hub looks up that request on the public web and saves up to eight links. A schedule can repeat the search."),
    ]
    for index, (num, title, body) in enumerate(cards):
        left = 0.55 + index * 4.2
        rect(slide, left, 1.7, 3.95, 3.55, PANEL)
        add_text(slide, num, left + 0.28, 1.95, 1.2, 0.6, 28, CYAN, True)
        add_text(slide, title, left + 0.28, 2.7, 3.4, 0.7, 24, WHITE, True)
        add_text(slide, body, left + 0.28, 3.5, 3.4, 1.45, 16, MUTED)
    add_text(slide, "A result is a page to open. The hub does not sign in, book, or buy on that page.", 0.55, 5.55, 12, 0.45, 16, GOLD)
    deck.footer(slide, "Product")
    note(slide, "Click through the live marketplace if the projector has the site. Otherwise stay on the slides and demo at the end.")


def categories_slide(deck):
    slide = deck.blank()
    add_text(slide, "THE CATALOG", 0.55, 0.28, 6, 0.28, 13, CYAN, True)
    add_text(slide, "Twelve groups. The same runner.", 0.55, 0.58, 12, 0.5, 32, WHITE, True)
    names = [
        ("Jobs & Careers", "4"),
        ("Real Estate", "4"),
        ("Shopping & Deals", "4"),
        ("Business & Sales", "4"),
        ("Finance", "4"),
        ("Technology & IT", "4"),
        ("Education & Research", "6"),
        ("Travel & Tourism", "4"),
        ("Marketing & Content", "4"),
        ("Health & Wellness", "4"),
        ("Government & Legal", "4"),
        ("Engineering & HVAC", "4"),
    ]
    for index, (name, count) in enumerate(names):
        col = index % 4
        row = index // 4
        left = 0.55 + col * 3.15
        top = 1.55 + row * 1.55
        rect(slide, left, top, 3.0, 1.35, PANEL)
        add_text(slide, count, left + 0.22, top + 0.18, 2.5, 0.45, 26, CYAN, True)
        add_text(slide, name, left + 0.22, top + 0.7, 2.55, 0.45, 16, WHITE, True)
    deck.footer(slide, "Catalog")
    note(slide, "48 templates. Education has six because Research Monitor and Custom Research live there. Every card calls the same search code.")


def steps_slide(deck):
    slide = deck.blank()
    add_text(slide, "ONE RUN", 0.55, 0.28, 6, 0.28, 13, CYAN, True)
    add_text(slide, "Every agent takes the same five steps.", 0.55, 0.58, 12, 0.5, 32, WHITE, True)
    steps = [
        ("1", "Choose", "The template sets the name and the explanation. It does not set a different program."),
        ("2", "Check", "The sentence is refused if it asks the agent to buy, apply, or touch the system."),
        ("3", "Rewrite", "A short sentence is searched as written. A long brief becomes the subject, such as apartments. A trip becomes origin, destination, and dates."),
        ("4", "Search", "The server asks a public search page and keeps the useful links. Travel agents also get a direct route link."),
        ("5", "Save", "Title, snippet, and URL are stored on that agent. The next run hides a duplicate URL."),
    ]
    for index, (num, title, body) in enumerate(steps):
        top = 1.4 + index * 1.05
        rect(slide, 0.55, top, 12.2, 0.95, PANEL)
        add_text(slide, num, 0.78, top + 0.22, 0.6, 0.5, 24, CYAN, True)
        add_text(slide, title, 1.6, top + 0.12, 2.3, 0.68, 20, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, body, 4.0, top + 0.14, 8.4, 0.7, 15, MUTED)
    deck.footer(slide, "How a run works")


def architecture_slide(deck):
    slide = deck.blank()
    add_text(slide, "THE PROGRAM", 0.55, 0.28, 6, 0.28, 13, CYAN, True)
    add_text(slide, "Four pieces, one request.", 0.55, 0.58, 12, 0.5, 32, WHITE, True)
    boxes = [
        ("Web", "Next.js pages", "Marketplace, create form, agent page, results."),
        ("API", "FastAPI", "Save the agent, check the sentence, run the search."),
        ("Data", "PostgreSQL", "Templates, agents, runs, and saved links. One user cannot read another user's agents."),
        ("Work", "Redis and Celery", "Hourly, daily, and weekly runs while the page is closed."),
    ]
    for index, (kicker, title, body) in enumerate(boxes):
        left = 0.55 + index * 3.15
        rect(slide, left, 1.55, 3.0, 2.7, PANEL)
        add_text(slide, kicker, left + 0.22, 1.75, 2.5, 0.3, 13, CYAN, True)
        add_text(slide, title, left + 0.22, 2.15, 2.55, 0.7, 22, WHITE, True)
        add_text(slide, body, left + 0.22, 2.95, 2.55, 1.05, 14, MUTED)
    rect(slide, 0.55, 4.55, 12.2, 2.15, PANEL)
    add_text(slide, "Where the agent behavior lives", 0.8, 4.75, 8, 0.35, 16, CYAN, True)
    add_lines(
        slide,
        [
            "apps/api/app/services/agents.py          save the agent and refuse a forbidden request",
            "apps/api/app/services/request_text.py    turn the sentence into the search words",
            "apps/api/app/services/runs.py            run the search and store the links",
            "apps/api/app/providers/web_search.py     call the public search page and build trip links",
            "apps/web/app/marketplace/page.js         open the explanation and the create form",
        ],
        0.8,
        5.2,
        11.6,
        1.35,
        15,
        WHITE,
        "Consolas",
        spacing=2,
    )
    deck.footer(slide, "Program")


def code_slide(deck, kicker, title, meaning, path, code, spoken):
    slide = deck.blank()
    add_text(slide, kicker, 0.55, 0.24, 8, 0.26, 13, CYAN, True)
    add_text(slide, title, 0.55, 0.5, 12.2, 0.48, 28, WHITE, True)
    add_text(slide, meaning, 0.55, 1.05, 12.2, 0.55, 16, MUTED)
    rect(slide, 0.55, 1.7, 12.2, 4.55, CODE_BG, LINE, 0.04)
    add_text(slide, path, 0.8, 1.88, 11.7, 0.3, 13, CYAN, font="Consolas")
    add_lines(slide, code, 0.8, 2.25, 11.7, 3.8, 14, WHITE, "Consolas", spacing=0)
    deck.footer(slide, "Code")
    note(slide, spoken)


def code_slides(deck):
    code_slide(
        deck,
        "CODE  ·  THE CHECK",
        "A request can describe a price. It cannot ask for a purchase.",
        "“Purchase price” is allowed. “Purchase this” is refused before the agent is saved.",
        "apps/api/app/services/agents.py",
        [
            'BANNED_TASK = (',
            '    "purchase this", "purchase it", "purchase for me",',
            '    "buy this", "buy it", "buy now", "buy for me",',
            '    "apply for me", "sudo ", "subprocess",',
            ")",
            "",
            "def clean_task(task: str) -> str:",
            "    text_value = (task or \"\").strip()",
            "    lowered = text_value.lower()",
            "    if any(item in lowered for item in BANNED_TASK):",
            "        raise AppError(",
            "            \"validation_error\",",
            "            \"Instructions cannot request purchases, applications, or system access.\",",
            "            422,",
            "        )",
            "    return text_value[:4000]",
        ],
        "Point at purchase this versus purchase price. The home brief says purchase price and is allowed. Apply for me is refused.",
    )
    code_slide(
        deck,
        "CODE  ·  THE QUERY",
        "The sentence becomes the words that are looked up.",
        "A trip uses the fields. A long home brief uses apartments and bedrooms, not the template title.",
        "apps/api/app/services/request_text.py",
        [
            "if origin and destination:",
            "    text = f\"flights from {origin} to {destination}\"",
            "    if depart and back:",
            "        text += f\" on {depart} through {back}\"",
            "    return text[:400]",
            "",
            "if \"apartment\" in lowered:",
            "    dwellings.append(\"apartments\")",
            "if \"house\" in lowered or re.search(r\"\\bhomes?\\b\", lowered):",
            "    dwellings.append(\"homes\")",
            "if dwellings:",
            "    parts.append(\" \".join(dwellings) + \" for sale\")",
        ],
        "Two shapes of the same function. Travel fields win. A long real-estate brief is rewritten so the search is apartments, not the product name.",
    )
    code_slide(
        deck,
        "CODE  ·  THE SEARCH",
        "Hotel agents ask for hotels. Every other agent uses the rewritten sentence.",
        "On the live database the search is the public web. Sample fixtures stay in the automated tests.",
        "apps/api/app/services/runs.py",
        [
            "if agent.agent_type == \"hotel-finder\" and filters.get(\"destination\"):",
            "    lookup = f\"hotels in {filters['destination']}\"",
            "else:",
            "    lookup = search_query(agent.task or agent.name, filters)",
            "",
            "finder = WebSearchSource() if live else MockSearchSource()",
            "hits = finder.search(agent.agent_type, lookup)",
            "hits = _with_trip_links(agent, hits)",
        ],
        "This is the split between agents. The type changes the sentence. Then one search function runs for all of them.",
    )
    code_slide(
        deck,
        "CODE  ·  THE PAGE",
        "The hub reads a public search page and drops login pages.",
        "A home search keeps a result only when the title or snippet is a listing.",
        "apps/api/app/providers/web_search.py",
        [
            '_SEARCH = "https://lite.duckduckgo.com/lite/"',
            "",
            "url = _SEARCH + \"?\" + urlencode({\"q\": text[:400]})",
            "response = client.get(url)",
            "hits = [",
            "    hit for hit in parse_duckduckgo_lite(response.text)",
            "    if keep_result(hit.title, hit.summary, hit.url, text)",
            "][:8]",
            "",
            "if \"agent hub\" in title.lower() and not listing:",
            "    return False",
        ],
        "Say we do not scrape a listing site behind a login. We read the search page, unwrap the result URL, and throw away CRM and sign-in pages.",
    )
    code_slide(
        deck,
        "CODE  ·  A TRIP",
        "Flight results open that route and those dates.",
        "The link is built from origin, destination, depart, and return. The agent still does not book.",
        "apps/api/app/providers/web_search.py",
        [
            "question = (",
            "    f\"Flights from {origin} to {destination}\"",
            "    f\" on {depart} through {return_on}\"",
            ")",
            "google = \"https://www.google.com/travel/flights?q=\" + quote(question)",
            "kayak = (",
            "    \"https://www.kayak.com/flights/\"",
            "    f\"{origin}-{destination}/{depart}/{return_on}\"",
            ")",
        ],
        "Open one of these links in the demo. The dates in the URL are the dates typed on the form.",
    )


def category_slide(deck, title, summary, agents):
    slide = deck.blank()
    add_text(slide, "EACH AGENT", 0.5, 0.2, 4, 0.24, 12, CYAN, True)
    add_text(slide, title, 0.5, 0.44, 9.5, 0.42, 28, WHITE, True)
    add_text(slide, summary, 0.5, 0.92, 12.3, 0.38, 14, MUTED)
    rows = len(agents)
    top0 = 1.42
    usable = 5.5
    gap = 0.08
    height = (usable - gap * (rows - 1)) / rows
    for index, (name, example, returns, limit) in enumerate(agents):
        top = top0 + index * (height + gap)
        rect(slide, 0.5, top, 12.3, height, PANEL, radius=0.12)
        name_size = 16 if rows <= 4 else 14
        body_size = 13 if rows <= 4 else 12
        pad = 0.1 if rows > 4 else 0.14
        add_text(slide, name, 0.7, top + pad, 3.3, height - 0.16, name_size, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, example, 4.05, top + pad, 4.15, height - 0.16, body_size, CYAN, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, returns + "  " + limit, 8.25, top + pad, 4.3, height - 0.16, body_size, MUTED, anchor=MSO_ANCHOR.MIDDLE)
    deck.footer(slide, title)
    spoken = title + ". " + " ".join(f"{name}: type {example}. {returns} {limit}" for name, example, returns, limit in agents)
    note(slide, spoken)


def boundary_slide(deck):
    slide = deck.blank()
    add_text(slide, "THE BOUNDARY", 0.55, 0.28, 6, 0.28, 13, CYAN, True)
    add_text(slide, "Same limit on every agent.", 0.55, 0.58, 12, 0.5, 32, WHITE, True)
    left = [
        ("Will do", CYAN, [
            "Read a sentence and structured fields.",
            "Look the subject up on the public web.",
            "Save the title, the snippet, and the URL.",
            "Open a flight or hotel link for the dates you typed.",
            "Repeat the search on a schedule.",
        ]),
    ]
    right = [
        ("Will not do", GOLD, [
            "Book a flight, a hotel, or a package.",
            "Buy a product or redeem a coupon.",
            "Apply for a job, a scholarship, or a program.",
            "Email, call, or message a person or a company.",
            "Run a shell command or read the server files.",
        ]),
    ]
    for index, (title, color, lines) in enumerate(left + right):
        x = 0.55 + index * 6.4
        rect(slide, x, 1.5, 6.1, 5.15, PANEL)
        add_text(slide, title, x + 0.35, 1.75, 5.4, 0.45, 24, color, True)
        add_lines(slide, lines, x + 0.35, 2.45, 5.4, 3.8, 18, WHITE, spacing=10)
    deck.footer(slide, "Boundary")


def demo_slide(deck):
    slide = deck.blank()
    add_text(slide, "IN CLASS", 0.55, 0.28, 6, 0.28, 13, CYAN, True)
    add_text(slide, "Show one flight agent and one home agent.", 0.55, 0.58, 12, 0.5, 30, WHITE, True)
    steps = [
        ("1", "Marketplace", "Click Flight Deals. Read the explanation in the panel. It is not the same text as Public Records."),
        ("2", "Create", "Origin Miami, destination Phoenix, a depart date, and “Flights under 300”. Create this agent."),
        ("3", "Run search", "Open a result. The Google Flights, Kayak, or Expedia link includes that route and those dates."),
        ("4", "Second agent", "Click Apartment Finder. The example is “2 bed 2 bath apartment in Tampa”. Results are listing pages."),
    ]
    for index, (num, title, body) in enumerate(steps):
        col = index % 2
        row = index // 2
        left = 0.55 + col * 6.4
        top = 1.5 + row * 2.45
        rect(slide, left, top, 6.1, 2.25, PANEL)
        add_text(slide, num, left + 0.3, top + 0.25, 0.7, 0.45, 24, CYAN, True)
        add_text(slide, title, left + 1.1, top + 0.28, 4.6, 0.4, 22, WHITE, True)
        add_text(slide, body, left + 0.3, top + 0.95, 5.5, 1.05, 16, MUTED)
    deck.footer(slide, "Demo")
    note(slide, "If the network is slow, the code slides already show the URL that would open. Do not book anything from the result page.")


def scope_slide(deck):
    slide = deck.blank()
    add_text(slide, "WHAT THIS BUILD DOES", 0.55, 0.28, 8, 0.28, 13, CYAN, True)
    add_text(slide, "Say this if someone asks what the model is.", 0.55, 0.58, 12, 0.5, 30, WHITE, True)
    rows = [
        ("Live", "The search is a real public web search. Trip links are real route URLs."),
        ("Shared", "All 48 agents are configurations of that one runner. The template changes the sentence, not a second codebase."),
        ("Checked", "Price, route, required words, and excluded words decide which rows stay."),
        ("Model", "A review note can be attached by a fixture model. This build does not fine-tune a model and does not call a live language model."),
    ]
    for index, (label, body) in enumerate(rows):
        top = 1.45 + index * 1.25
        rect(slide, 0.55, top, 12.2, 1.1, PANEL)
        add_text(slide, label, 0.8, top + 0.3, 1.8, 0.5, 20, CYAN, True)
        add_text(slide, body, 2.8, top + 0.22, 9.6, 0.7, 18, WHITE, anchor=MSO_ANCHOR.MIDDLE)
    deck.footer(slide, "Scope")
    note(slide, "Be direct. The agent behavior in this project is search, filter, and schedule. Fine-tuning, voice, image, and the campus query manager are different assignments.")


def build():
    deck = Deck()
    title_slide(deck)
    agenda_slide(deck)
    product_slide(deck)
    categories_slide(deck)
    steps_slide(deck)
    architecture_slide(deck)
    code_slides(deck)
    for title, summary, agents in CATEGORIES:
        category_slide(deck, title, summary, agents)
    boundary_slide(deck)
    demo_slide(deck)
    scope_slide(deck)
    path = deck.finish()
    print(f"{deck.count} slides")
    print(path)


if __name__ == "__main__":
    build()
