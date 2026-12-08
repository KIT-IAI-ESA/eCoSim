from __future__ import annotations

from typing import Type

from ecosim_common.communication.channel.esp_channel_message import ESPChannelMessage
from ecosim_common.communication.channel.message_data import MESSAGE_DATA
from ecosim_common.config.client_id import ClientID


class ClientMessage:
    """A message together with the client it came from."""

    def __init__(
        self,
        client_id: ClientID,
        message: ESPChannelMessage,
    ):
        self.client_id = client_id
        self.message = message

    def payload(
        self,
        clazz: Type[MESSAGE_DATA],
    ) -> MESSAGE_DATA:
        return self.message.payload(clazz)
