def parse_price(text: str) -> float | None:
    """Converte texto de preço brasileiro (ex: 'R$ 1.234,56') para float."""
    try:
        cleaned = (
            text.replace("R$", "")
            .replace(" ", "")
            .replace(".", "")
            .replace(",", ".")
        )
        return float(cleaned)
    except (ValueError, AttributeError):
        return None


def has_banned_terms(banned_terms: list[str], name: str) -> bool:
    """Verifica se o nome contém algum dos termos banidos."""
    name_lower = name.lower()
    return any(term in name_lower for term in banned_terms)


def has_all_product_terms(product_terms: list[str], name: str) -> bool:
    """Verifica se o nome contém todos os termos do produto."""
    name_lower = name.lower()
    return all(term in name_lower for term in product_terms)
