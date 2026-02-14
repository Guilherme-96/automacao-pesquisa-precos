from dataclasses import dataclass


@dataclass
class Product:
    """Produto a ser pesquisado nos e-commerces."""

    nome: str
    termos_banidos: list[str]
    preco_minimo: float
    preco_maximo: float


@dataclass
class Offer:
    """Oferta encontrada em um e-commerce."""

    produto: str
    preco: float
    link: str
    fonte: str
