"""All importers. Add a new one to the list."""

from tintrunk.importers.base import Importer, Message
from tintrunk.importers.google_chat import GoogleChat
from tintrunk.importers.instagram import Instagram
from tintrunk.importers.mbox import Mbox
from tintrunk.importers.whatsapp import WhatsApp

# GoogleChat is before Mbox, because a Takeout archive can hold mail too.
IMPORTERS: list[Importer] = [WhatsApp(), Instagram(), GoogleChat(), Mbox()]

__all__ = ["IMPORTERS", "Importer", "Message"]
