import logging
import time
from urllib.parse import quote_plus

from playwright.sync_api import TimeoutError as PlaywrightTimeout

from src.models import Offer, Product
from src.scrapers.base import BaseScraper
from src.utils.text import has_all_product_terms, has_banned_terms, parse_price

logger = logging.getLogger(__name__)

GOOGLE_SHOPPING_URL = "https://www.google.com/search?udm=28&q="

# JavaScript que extrai produtos individuais da pagina do Google Shopping
EXTRACT_PRODUCTS_JS = """() => {
    const products = [];
    // Encontra todos os spans de preco (lmQWe) e navega ate o card pai
    document.querySelectorAll('span.lmQWe').forEach(priceEl => {
        const priceText = priceEl.textContent.trim();
        // Ignora precos de parcelas
        if (priceText.includes('mês') || priceText.includes('/')) return;

        // Navega ate o link pai mais proximo que contenha o produto
        let parent = priceEl.parentElement;
        let link = '';
        let name = '';

        // Sobe ate 8 niveis para encontrar o container do produto individual
        for (let i = 0; i < 8; i++) {
            if (!parent) break;

            // Procura um link neste nivel
            if (!link && parent.tagName === 'A' && parent.href) {
                link = parent.href;
            }

            // Procura links filhos (prioriza links de produto/redirecionamento)
            if (!link) {
                // Primeiro tenta links especificos de produto
                const specificLink = parent.querySelector(
                    'a[href*="/shopping/product/"], a[href*="/url?"], a[href*="merchant"], a[href*="aclk"]'
                );
                if (specificLink) {
                    link = specificLink.href;
                } else {
                    // Fallback: qualquer link que nao seja navegacao interna do Google
                    const allLinks = parent.querySelectorAll('a[href]');
                    for (const a of allLinks) {
                        const h = a.href;
                        if (h && !h.includes('/search?')
                            && !h.includes('accounts.google')
                            && !h.includes('support.google')
                            && !h.includes('#')
                            && h.startsWith('http')) {
                            link = h;
                            break;
                        }
                    }
                }
            }

            // Procura nome do produto (geralmente em elementos com role="text" ou texto longo sem R$)
            if (!name) {
                const textEls = parent.querySelectorAll('span, div, a');
                for (const el of textEls) {
                    const t = el.textContent.trim();
                    if (t.length > 10 && t.length < 200
                        && !t.includes('R$') && !t.includes('mês')
                        && !t.includes('About') && !t.includes('Report')
                        && !t.includes('Devolução') && !t.includes('frete')
                        && el.children.length === 0) {
                        name = t;
                        break;
                    }
                }
            }

            if (name && link) break;
            parent = parent.parentElement;
        }

        if (name && priceText) {
            products.push({ name, price: priceText, link: link || '' });
        }
    });

    // Remove duplicatas pelo nome
    const seen = new Set();
    return products.filter(p => {
        const key = p.name.toLowerCase();
        if (seen.has(key)) return false;
        seen.add(key);
        return true;
    });
}"""


class GoogleShoppingScraper(BaseScraper):
    """Scraper para pesquisa de produtos no Google Shopping."""

    @property
    def name(self) -> str:
        return "Google Shopping"

    def search(self, product: Product) -> list[Offer]:
        logger.info(f"[{self.name}] Pesquisando: {product.nome}")
        offers: list[Offer] = []
        page = self.new_page()

        try:
            url = GOOGLE_SHOPPING_URL + quote_plus(product.nome)
            page.goto(url)
            time.sleep(3)

            if self._is_blocked(page):
                logger.warning(
                    f"[{self.name}] Bloqueio detectado (CAPTCHA/sorry). "
                    "Resolva manualmente no navegador..."
                )
                page.wait_for_url("**/search?**", timeout=120000)
                time.sleep(3)
                logger.info(f"[{self.name}] Bloqueio resolvido, continuando...")

            offers = self._extract_offers(page, product)
        except PlaywrightTimeout:
            logger.warning(f"[{self.name}] Timeout ao pesquisar '{product.nome}'")
        except Exception as e:
            logger.error(f"[{self.name}] Erro ao pesquisar '{product.nome}': {e}")
        finally:
            page.close()

        logger.info(f"[{self.name}] {len(offers)} oferta(s) encontrada(s) para '{product.nome}'")
        return offers

    def _is_blocked(self, page) -> bool:
        """Verifica se o Google bloqueou com CAPTCHA ou pagina /sorry/."""
        return (
            "/sorry/" in page.url
            or page.locator("#captcha-form").count() > 0
            or page.locator("iframe[src*='recaptcha']").count() > 0
        )

    def _extract_offers(self, page, product: Product) -> list[Offer]:
        """Extrai produtos via JavaScript para lidar com a estrutura agrupada."""
        offers: list[Offer] = []
        product_terms = product.nome.lower().split()

        try:
            page.wait_for_selector("span.lmQWe", timeout=10000)
        except PlaywrightTimeout:
            logger.warning(f"[{self.name}] Nenhum preco encontrado na pagina")
            return offers

        raw_products = page.evaluate(EXTRACT_PRODUCTS_JS)
        logger.info(f"[{self.name}] {len(raw_products)} produto(s) extraido(s) da pagina")

        for item in raw_products:
            name = item["name"].lower().strip()
            logger.debug(f"[{self.name}] Produto: '{name}' | Preco: '{item['price']}'")

            if has_banned_terms(product.termos_banidos, name):
                logger.debug(f"[{self.name}]   -> DESCARTADO (termo banido)")
                continue
            if not has_all_product_terms(product_terms, name):
                logger.debug(f"[{self.name}]   -> DESCARTADO (falta termo)")
                continue

            price_text = item["price"].replace("agora", "").strip()
            price = parse_price(price_text)
            if price is None:
                logger.debug(f"[{self.name}]   -> DESCARTADO (preco invalido)")
                continue

            if not (product.preco_minimo <= price <= product.preco_maximo):
                logger.debug(f"[{self.name}]   -> DESCARTADO (R${price:.2f} fora de {product.preco_minimo}-{product.preco_maximo})")
                continue

            offers.append(Offer(
                produto=name,
                preco=price,
                link=item.get("link", ""),
                fonte=self.name,
            ))
            logger.debug(f"[{self.name}]   -> ACEITO! Link: {item.get('link', '')[:80]}")

        return offers
