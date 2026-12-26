"""All importers. Add a new one to the list."""

from tintrunk.importers.base import Importer, Message
from tintrunk.importers.google_chat import GoogleChat
from tintrunk.importers.instagram import Instagram
from tintrunk.importers.whatsapp import WhatsApp

IMPORTERS: list[Importer] = [WhatsApp(), Instagram(), GoogleChat()]

__all__ = ["IMPORTERS", "Importer", "Message"]
