import logging

import pandas as pd

from src.models import Offer

logger = logging.getLogger(__name__)


def send_offers_email(offers: list[Offer], recipient: str) -> None:
    """Envia email via Outlook com a tabela de ofertas encontradas."""
    if not offers:
        logger.info("Nenhuma oferta para enviar por email")
        return

    if not recipient:
        logger.warning("Destinatário de email não configurado (EMAIL_RECIPIENT)")
        return

    try:
        import win32com.client as win32
    except ImportError:
        logger.error(
            "pywin32 não está instalado. "
            "O envio de email via Outlook só funciona no Windows."
        )
        return

    data = [
        {"Produto": o.produto, "Preço": f"R$ {o.preco:.2f}", "Link": o.link, "Fonte": o.fonte}
        for o in offers
    ]
    df = pd.DataFrame(data)
    table_html = df.to_html(index=False, escape=False)

    try:
        outlook = win32.Dispatch("Outlook.Application")
        mail = outlook.CreateItem(0)
        mail.To = recipient
        mail.Subject = "Produto(s) Encontrado(s) na Faixa de Preço Desejada"
        mail.HTMLBody = f"""
        <p>Prezados,</p>
        <p>Encontramos <b>{len(offers)}</b> produto(s) em oferta dentro da faixa de preço desejada:</p>
        {table_html}
        <p>Att.,<br>Automação de Pesquisa de Preços</p>
        """
        mail.Send()
        logger.info(f"Email enviado para '{recipient}' com {len(offers)} oferta(s)")
    except Exception as e:
        logger.error(f"Erro ao enviar email: {e}")
