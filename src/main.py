import logging
import sys

from src import config
from src.scrapers import BuscapeScraper, GoogleShoppingScraper
from src.models import Offer
from src.services.excel_service import load_products, save_offers
from src.services.email_service import send_offers_email

LOG_FILE = config.BASE_DIR / "logs" / "pesquisa.log"


def setup_logging() -> None:
    LOG_FILE.parent.mkdir(exist_ok=True)

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)

    # Terminal: apenas INFO
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    ))
    root.addHandler(console)

    # Arquivo: DEBUG completo
    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    ))
    root.addHandler(file_handler)


logger = logging.getLogger(__name__)


def main() -> None:
    setup_logging()
    logger.info("=== Iniciando pesquisa de preços ===")

    # 1. Carregar produtos
    products = load_products(config.INPUT_FILE)
    if not products:
        logger.warning("Nenhum produto encontrado no arquivo de entrada")
        sys.exit(0)

    # 2. Executar scrapers
    all_offers: list[Offer] = []
    scrapers = [
        GoogleShoppingScraper(headless=config.HEADLESS),
        BuscapeScraper(headless=config.HEADLESS),
    ]

    for scraper in scrapers:
        with scraper:
            for product in products:
                offers = scraper.search(product)
                all_offers.extend(offers)

    # 3. Salvar resultados
    save_offers(all_offers, config.OUTPUT_FILE)

    # 4. Enviar email
    send_offers_email(all_offers, config.EMAIL_RECIPIENT)

    logger.info(
        f"=== Pesquisa finalizada: {len(all_offers)} oferta(s) encontrada(s) ==="
    )
    logger.info(f"Log detalhado salvo em: {LOG_FILE}")


if __name__ == "__main__":
    main()
