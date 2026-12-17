import math
import re

FX_RATE = 2800  # 1 USD ≈ 2800 CDF (valeur indicative, à ajuster)


def haversine_km(lat1, lon1, lat2, lon2):
    """Distance en km entre deux points GPS (formule de Haversine)."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def normalize_phone(phone: str) -> str:
    """Ramène tous les formats au format international +243XXXXXXXXX.

    0812345678, 081 234 5678, 243812345678, +243 81 234 5678 et 00243812345678
    donnent tous +243812345678 : un même numéro = un seul compte.
    """
    raw = phone.strip()
    digits = re.sub(r"\D", "", raw)
    if raw.startswith("+"):
        return "+" + digits
    if digits.startswith("00"):
        return "+" + digits[2:]
    if digits.startswith("243"):
        return "+" + digits
    if digits.startswith("0"):
        return "+243" + digits[1:]
    return "+243" + digits


def is_valid_phone(normalized: str) -> bool:
    """Numéro congolais : +243 suivi de 9 chiffres. Autre pays : + puis 10 à 15 chiffres."""
    if normalized.startswith("+243"):
        return re.fullmatch(r"\+243\d{9}", normalized) is not None
    return re.fullmatch(r"\+\d{10,15}", normalized) is not None


def price_usd(price: float, currency: str) -> float:
    return price / FX_RATE if currency == "CDF" else price
