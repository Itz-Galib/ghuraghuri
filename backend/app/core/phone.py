import re


def normalize_phone_bd(phone: str | None) -> str | None:
    if not phone:
        return None

    # Remove all non-digit characters except leading plus
    cleaned = re.sub(r"[^\d+]", "", phone.strip())

    if cleaned.startswith("+880"):
        digits = cleaned[4:]
        if len(digits) == 10 and digits.startswith("1"):
            return f"+880{digits}"
    elif cleaned.startswith("880"):
        digits = cleaned[3:]
        if len(digits) == 10 and digits.startswith("1"):
            return f"+880{digits}"
    elif cleaned.startswith("01"):
        digits = cleaned[1:]
        if len(digits) == 10:
            return f"+880{digits}"
    elif cleaned.startswith("1") and len(cleaned) == 10:
        return f"+880{cleaned}"

    # If it's another international number with + prefix
    if cleaned.startswith("+") and len(cleaned) >= 8:
        return cleaned

    # Fallback to cleaned original digits with + if standard BD
    if len(cleaned) == 11 and cleaned.startswith("01"):
        return f"+88{cleaned}"

    return cleaned or None
