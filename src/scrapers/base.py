import logging
from abc import ABC, abstractmethod

from playwright.sync_api import BrowserContext, Playwright, sync_playwright
from playwright_stealth import Stealth

from src.models import Offer, Product

logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    """Classe abstrata base para scrapers de e-commerce."""

    def __init__(self, headless: bool = False) -> None:
        self._headless = headless
        self._playwright: Playwright | None = None
        self._context: BrowserContext | None = None

    @property
    @abstractmethod
    def name(self) -> str:
        """Nome do scraper para identificação nos logs."""

    def start(self) -> None:
        """Inicia o Playwright e abre o navegador com stealth."""
        self._playwright = sync_playwright().start()
        browser = self._playwright.chromium.launch(
            headless=self._headless,
            args=[
                "--disable-blink-features=AutomationControlled",
            ],
        )
        self._context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1366, "height": 768},
            locale="pt-BR",
        )
        logger.info(f"[{self.name}] Navegador iniciado (headless={self._headless})")

    def new_page(self):
        """Cria nova página com stealth aplicado."""
        stealth = Stealth()
        page = self._context.new_page()
        stealth.apply_stealth_sync(page)
        return page

    def stop(self) -> None:
        """Fecha o navegador e encerra o Playwright."""
        if self._context:
            self._context.browser.close()
        if self._playwright:
            self._playwright.stop()
        logger.info(f"[{self.name}] Navegador encerrado")

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()
        return False

    @abstractmethod
    def search(self, product: Product) -> list[Offer]:
        """Pesquisa um produto e retorna as ofertas encontradas."""
