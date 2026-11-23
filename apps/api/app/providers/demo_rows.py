"""Labeled demo findings for templates that do not have a hand-written catalog.

These are sample rows on example.com. They are not live listings.
"""

DEMO_ROWS: dict[str, list[tuple[str, str]]] = {
    "salary-tracker": [
        ("Platform engineer pay range", "Published range 140000 to 180000 for a senior platform role."),
        ("Support specialist pay range", "Published range 52000 to 68000 for a support specialist."),
    ],
    "remote-jobs": [
        ("Remote backend role", "Full-time remote backend role. No office requirement."),
        ("Hybrid analyst role", "Analyst role that requires three office days."),
    ],
    "career-development": [
        ("Cloud practitioner certificate", "An entry certificate for cloud operations, open for enrollment."),
        ("Project management course", "A short course on project planning. Demo listing only."),
    ],
    "apartment-finder": [
        ("2 bedroom apartment", "Apartment listing at 1800 a month near downtown."),
        ("Studio apartment", "Studio listing at 1100 a month."),
    ],
    "price-reduction": [
        ("House price reduced", "A listed house dropped from 420000 to 399000."),
        ("Condo price unchanged", "A condo remains listed at 275000."),
    ],
    "neighborhood-research": [
        ("Downtown services note", "A public note about a new transit stop downtown."),
        ("Park renovation note", "A public note about a neighborhood park renovation."),
    ],
    "product-availability": [
        ("Wireless headset in stock", "The sample headset shows as available."),
        ("Wireless headset delayed", "The same headset shows a later ship date."),
    ],
    "discounts": [
        ("Headset coupon", "A sample coupon takes 20 off the headset."),
        ("Expired coupon", "A sample coupon dated last year."),
    ],
    "product-comparison": [
        ("Headset model A", "Model A is listed at 129."),
        ("Headset model B", "Model B is listed at 149 with a longer warranty."),
    ],
    "lead-generation": [
        ("Public facilities office", "A public office posted a request for building maintenance."),
        ("School district notice", "A school district posted a request for equipment service."),
    ],
    "competitor-monitoring": [
        ("Competitor product page", "A sample company published a new product page."),
        ("Competitor price page", "A sample company left last month's price page unchanged."),
    ],
    "government-contracts": [
        ("Maintenance contract notice", "A public notice invites bids for building maintenance."),
        ("Closed contract notice", "A public notice for a contract that already closed."),
    ],
    "supplier-research": [
        ("HVAC parts supplier", "A sample supplier lists filters and motors."),
        ("Electrical parts supplier", "A sample supplier lists panels and breakers."),
    ],
    "market-news": [
        ("Markets close higher", "A sample market brief says indexes closed higher."),
        ("Markets close lower", "A sample market brief says indexes closed lower."),
    ],
    "interest-rates": [
        ("Policy rate unchanged", "A sample central-bank note leaves the policy rate unchanged."),
        ("Mortgage rate quote", "A sample lender quote shows a 30-year rate."),
    ],
    "economic-reports": [
        ("Jobs report", "A sample monthly jobs report was published."),
        ("Inflation report", "A sample inflation report was published."),
    ],
    "company-filings": [
        ("Annual report filed", "A sample company filed an annual report."),
        ("Quarterly report filed", "A sample company filed a quarterly report."),
    ],
    "cybersecurity-alerts": [
        ("Critical patch notice", "A sample vendor published a critical patch notice."),
        ("Informational notice", "A sample vendor published a low-severity notice."),
    ],
    "software-updates": [
        ("Version 2.4 released", "A sample application published version 2.4."),
        ("Version 2.3 remains current", "A sample application has no newer release."),
    ],
    "hardware-releases": [
        ("Laptop model announced", "A sample vendor announced a new laptop model."),
        ("Server model announced", "A sample vendor announced a new server model."),
    ],
    "technology-research": [
        ("Edge computing note", "A sample research note on edge computing."),
        ("Storage systems note", "A sample research note on storage systems."),
    ],
    "scholarship-finder": [
        ("STEM scholarship", "A sample scholarship for a technical degree."),
        ("Community scholarship", "A sample local scholarship with a spring deadline."),
    ],
    "online-courses": [
        ("Python course", "A sample beginner Python course."),
        ("HVAC fundamentals course", "A sample course on HVAC fundamentals."),
    ],
    "scientific-papers": [
        ("Indoor air paper", "A sample paper about indoor air quality."),
        ("Energy model paper", "A sample paper about building energy models."),
    ],
    "academic-research": [
        ("Literature summary", "A sample summary of three public papers."),
        ("Open question note", "A sample note listing an unanswered research question."),
    ],
    "hotel-finder": [
        ("Downtown hotel", "A sample hotel at 140 a night."),
        ("Airport hotel", "A sample hotel at 110 a night."),
    ],
    "travel-requirements": [
        ("Entry document note", "A sample note about a passport validity rule."),
        ("Health document note", "A sample note about a travel health form."),
    ],
    "vacation-packages": [
        ("City weekend package", "A sample package with a flight and two hotel nights."),
        ("Beach week package", "A sample package with a flight and seven hotel nights."),
    ],
    "youtube-trends": [
        ("How-to video topic", "A sample topic that is drawing views this week."),
        ("News recap topic", "A sample recap topic with fewer views."),
    ],
    "seo-research": [
        ("Query: agent software", "A sample search query with moderate interest."),
        ("Query: home maintenance", "A sample search query with rising interest."),
    ],
    "social-trends": [
        ("Maintenance tips post", "A sample public post about seasonal maintenance."),
        ("Product question post", "A sample public post asking about a product."),
    ],
    "content-ideas": [
        ("Checklist idea", "A sample idea for a seasonal maintenance checklist."),
        ("Explainer idea", "A sample idea for a short explainer."),
    ],
    "medical-research": [
        ("Public health study", "A sample study summary. This is not medical advice."),
        ("Clinic trial notice", "A sample notice of a completed trial. This is not medical advice."),
    ],
    "health-news": [
        ("Clinic hours notice", "A sample notice of weekend clinic hours."),
        ("Wellness campaign notice", "A sample notice of a public wellness campaign."),
    ],
    "product-recall": [
        ("Heater recall", "A sample recall for a heater model."),
        ("Cleared product notice", "A sample notice that a product is not recalled."),
    ],
    "wellness-research": [
        ("Sleep habit note", "A sample public note about sleep habits."),
        ("Walking program note", "A sample public note about a walking program."),
    ],
    "regulation-changes": [
        ("Energy code update", "A sample notice of an energy-code update."),
        ("Filing deadline notice", "A sample notice of a filing deadline."),
    ],
    "public-records": [
        ("Permit record", "A sample public permit record."),
        ("Meeting minutes", "A sample set of public meeting minutes."),
    ],
    "immigration-updates": [
        ("Form update", "A sample notice that a public form was revised."),
        ("Fee schedule note", "A sample note about a published fee schedule."),
    ],
    "government-programs": [
        ("Training grant", "A sample public training grant."),
        ("Weatherization program", "A sample public weatherization program."),
    ],
    "building-automation": [
        ("Controller release note", "A sample note about a building controller release."),
        ("Protocol guide", "A sample guide to a building automation protocol."),
    ],
    "hvac-documentation": [
        ("Rooftop unit manual", "A sample manual for a rooftop unit."),
        ("Filter specification", "A sample specification for a filter size."),
    ],
    "energy-regulations": [
        ("Efficiency standard", "A sample efficiency standard for commercial equipment."),
        ("Reporting rule", "A sample rule for energy reporting."),
    ],
    "hvac-news": [
        ("Trade show note", "A sample note from an HVAC trade show."),
        ("Refrigerant notice", "A sample notice about a refrigerant change."),
    ],
}
