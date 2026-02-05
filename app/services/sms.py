import logging

import httpx
import smpplib.client
import smpplib.consts

from app.core.config import Settings

logger = logging.getLogger(__name__)


class SMSProvider:
    def send(self, to_phone: str, message: str) -> None:
        raise NotImplementedError


class SMPPProvider(SMSProvider):
    def __init__(self, settings: Settings):
        self.settings = settings

    def send(self, to_phone: str, message: str) -> None:
        client = smpplib.client.Client(self.settings.smpp_host, self.settings.smpp_port)
        client.connect()
        client.bind_transceiver(
            system_id=self.settings.smpp_system_id,
            password=self.settings.smpp_password,
        )
        client.send_message(
            source_addr_ton=smpplib.consts.SMPP_TON_ALNUM,
            source_addr_npi=smpplib.consts.SMPP_NPI_UNKNOWN,
            source_addr=self.settings.smpp_source_addr,
            dest_addr_ton=smpplib.consts.SMPP_TON_INTL,
            dest_addr_npi=smpplib.consts.SMPP_NPI_ISDN,
            destination_addr=to_phone,
            short_message=message.encode("utf-8"),
            data_coding=0,
        )
        client.unbind()
        client.disconnect()


class KannelProvider(SMSProvider):
    def __init__(self, settings: Settings):
        self.settings = settings

    def send(self, to_phone: str, message: str) -> None:
        params = {
            "username": self.settings.kannel_username,
            "password": self.settings.kannel_password,
            "to": to_phone,
            "from": self.settings.kannel_sender,
            "text": message,
        }
        with httpx.Client(timeout=10.0) as client:
            response = client.get(self.settings.kannel_url, params=params)
            response.raise_for_status()


def get_sms_provider(settings: Settings) -> SMSProvider:
    if settings.sms_provider == "smpp":
        return SMPPProvider(settings)
    if settings.sms_provider == "kannel":
        return KannelProvider(settings)
    logger.warning("invalid_sms_provider_fallback", extra={"provider": settings.sms_provider})
    return KannelProvider(settings)
