from config import CONFIG

def title_matches(title: str) -> bool:
    t = title.lower()
    # negative filters first
    for neg in CONFIG["negative_title_patterns"]:
        if neg in t:
            return False
    # positive filters
    for pos in CONFIG["positive_title_patterns"]:
        if pos in t:
            return True
    return False

def salary_flag(salary_text: str) -> str:
    """
    Very simple salary parser for v1.
    Returns: "Yes", "No", or "Unknown"
    """
    if not salary_text:
        return "Unknown"

    txt = salary_text.lower()

    # if hourly, daily, etc → treat as below threshold for now
    if any(unit in txt for unit in ["hour", "hr", "day", "week"]):
        return "No"

    # look for something like 70,000 or 80k
    import re
    numbers = re.findall(r"(\d[\d,]{2,})", txt)  # e.g. 70,000
    if not numbers:
        return "Unknown"

    # convert to integers and take max
    cleaned = [int(n.replace(",", "")) for n in numbers]
    max_val = max(cleaned)

    if max_val >= CONFIG["min_salary"]:
        return "Yes"
    else:
        return "No"

