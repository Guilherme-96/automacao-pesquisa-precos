import logging
from pathlib import Path

import pandas as pd

from src.models import Offer, Product

logger = logging.getLogger(__name__)


def load_products(filepath: Path) -> list[Product]:
    """Carrega a lista de produtos a pesquisar a partir de um arquivo Excel."""
    df = pd.read_excel(filepath)
    products: list[Product] = []

    for _, row in df.iterrows():
        banned_raw = str(row.get("Termos banidos", "")).lower()
        banned_terms = [t.strip() for t in banned_raw.split() if t.strip()]

        products.append(Product(
            nome=str(row["Nome"]).strip(),
            termos_banidos=banned_terms,
            preco_minimo=float(row["Preço mínimo"]),
            preco_maximo=float(row["Preço máximo"]),
        ))

    logger.info(f"{len(products)} produto(s) carregado(s) de '{filepath.name}'")
    return products


def save_offers(offers: list[Offer], filepath: Path) -> None:
    """Salva as ofertas encontradas em um arquivo Excel."""
    if not offers:
        logger.info("Nenhuma oferta para salvar")
        return

    data = [
        {
            "Produto": o.produto,
            "Preço": o.preco,
            "Link": o.link,
            "Fonte": o.fonte,
        }
        for o in offers
    ]
    df = pd.DataFrame(data)
    df.to_excel(filepath, index=False)
    logger.info(f"{len(offers)} oferta(s) salva(s) em '{filepath.name}'")
