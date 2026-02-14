import logging
import time
from urllib.parse import quote_plus

from playwright.sync_api import TimeoutError as PlaywrightTimeout

from src.models import Offer, Product
from src.scrapers.base import BaseScraper
from src.utils.text import has_all_product_terms, has_banned_terms, parse_price

logger = logging.getLogger(__name__)

BUSCAPE_SEARCH_URL = "https://www.buscape.com.br/search?q="


class BuscapeScraper(BaseScraper):
    """Scraper para pesquisa de produtos no Buscapé."""

    @property
    def name(self) -> str:
        return "Buscapé"

    def search(self, product: Product) -> list[Offer]:
        logger.info(f"[{self.name}] Pesquisando: {product.nome}")
        offers: list[Offer] = []
        page = self.new_page()

        try:
            url = BUSCAPE_SEARCH_URL + quote_plus(product.nome)
            page.goto(url)
            page.wait_for_load_state("networkidle")
            time.sleep(3)

            offers = self._extract_offers(page, product)
        except PlaywrightTimeout:
            logger.warning(f"[{self.name}] Timeout ao pesquisar '{product.nome}'")
        except Exception as e:
            logger.error(f"[{self.name}] Erro ao pesquisar '{product.nome}': {e}")
        finally:
            page.close()

        logger.info(f"[{self.name}] {len(offers)} oferta(s) encontrada(s) para '{product.nome}'")
        return offers

    def _extract_offers(self, page, product: Product) -> list[Offer]:
        """Extrai e filtra as ofertas dos resultados do Buscapé."""
        offers: list[Offer] = []
        product_terms = product.nome.lower().split()

        card_selector = "[data-testid='product-card']"

        try:
            page.wait_for_selector(card_selector, timeout=15000)
        except PlaywrightTimeout:
            logger.warning(f"[{self.name}] Nenhum card de produto encontrado")
            return offers

        cards = page.locator(card_selector)
        total = cards.count()
        logger.info(f"[{self.name}] {total} card(s) encontrado(s)")

        for i in range(total):
            try:
                card = cards.nth(i)

                # Nome do produto
                name = self._extract_name(card)
                if not name:
                    logger.debug(f"[{self.name}] Card {i}: DESCARTADO (nome vazio)")
                    continue

                # Preço
                price = self._extract_price(card)
                logger.debug(f"[{self.name}] Card {i}: '{name}' | R${price}")

                if has_banned_terms(product.termos_banidos, name):
                    logger.debug(f"[{self.name}]   -> DESCARTADO (termo banido)")
                    continue
                if not has_all_product_terms(product_terms, name):
                    logger.debug(f"[{self.name}]   -> DESCARTADO (falta termo)")
                    continue

                if price is None:
                    logger.debug(f"[{self.name}]   -> DESCARTADO (preco nao encontrado)")
                    continue
                if not (product.preco_minimo <= price <= product.preco_maximo):
                    logger.debug(f"[{self.name}]   -> DESCARTADO (R${price:.2f} fora de {product.preco_minimo}-{product.preco_maximo})")
                    continue

                # Link
                link_el = card.locator("a[href]")
                link = link_el.first.get_attribute("href") if link_el.count() > 0 else ""
                if link and not link.startswith("http"):
                    link = "https://www.buscape.com.br" + link

                offers.append(Offer(
                    produto=name,
                    preco=price,
                    link=link,
                    fonte=self.name,
                ))
                logger.debug(f"[{self.name}]   -> ACEITO!")
            except Exception as e:
                logger.debug(f"[{self.name}] Card {i}: erro - {e}")
                continue

        return offers

    def _extract_name(self, card) -> str:
        """Extrai o nome do produto de um card do Buscape."""
        # data-testid para titulo
        title = card.locator("[data-testid='product-card__title']")
        if title.count() > 0:
            return title.first.inner_text().strip().lower()

        # Fallback: h2 ou primeiro link com texto longo
        for sel in ["h2", "h3", "a[title]"]:
            el = card.locator(sel)
            if el.count() > 0:
                text = el.first.inner_text().strip()
                if text and len(text) > 5:
                    return text.lower()

        # Ultimo fallback: texto do card excluindo preco
        full_text = card.inner_text()
        lines = [l.strip() for l in full_text.split("\n") if l.strip()]
        for line in lines:
            if len(line) > 10 and "R$" not in line and "Patrocinado" not in line:
                return line.lower()

        return ""

    def _extract_price(self, card) -> float | None:
        """Extrai o preco de um card do Buscape."""
        # data-testid para preco
        price_el = card.locator("[data-testid='product-card__price']")
        if price_el.count() > 0:
            price = parse_price(price_el.first.inner_text())
            if price is not None:
                return price

        # Classe Text_MobileHeadingS (preco principal no Buscape)
        price_el = card.locator("[class*='MobileHeading']")
        if price_el.count() > 0:
            price = parse_price(price_el.first.inner_text())
            if price is not None:
                return price

        # Fallback: procura no texto do card por padrao R$ X.XXX,XX
        full_text = card.inner_text()
        lines = full_text.split("\n")
        for line in lines:
            line = line.strip()
            if line.startswith("R$") and "x" not in line and "mês" not in line:
                price = parse_price(line)
                if price is not None:
                    return price

        return None
