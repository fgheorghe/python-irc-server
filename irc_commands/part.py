"""
IRC PART command implementation
RFC 1459 Section 4.2.2
"""


class PARTCommand:
    def __init__(self, channels, part_message=None):
        self.channels = channels
        self.part_message = part_message

    def validate(self):
        if not self.channels:
            return False
        for channel in self.channels.split(','):
            channel = channel.strip()
            if not channel:
                return False
            if not (channel.startswith('#') or channel.startswith('&')):
                return False
            if ' ' in channel or '\r' in channel or '\n' in channel:
                return False
        return True

    def execute(self, server, client_socket, address):
        prefix = server._get_prefix(address)

        with server.lock:
            for channel_name in self.channels.split(','):
                channel_name = channel_name.strip()
                if not channel_name:
                    continue

                if channel_name not in server.channels:
                    server._send_numeric(client_socket, address, 403,
                                         f"{channel_name} :No such channel")
                    continue

                chan = server.channels[channel_name]
                if address not in chan['members']:
                    server._send_numeric(client_socket, address, 442,
                                         f"{channel_name} :You're not on that channel")
                    continue

                part_msg = f":{prefix} PART {channel_name}"
                if self.part_message:
                    part_msg += f" :{self.part_message}"
                part_msg += "\r\n"
                server._send_to_channel(channel_name, part_msg)

                chan['members'].discard(address)
                chan['operators'].discard(address)
                chan['voiced'].discard(address)

                if not chan['members']:
                    del server.channels[channel_name]

    def to_irc_string(self):
        if self.part_message:
            return f"PART {self.channels} :{self.part_message}"
        return f"PART {self.channels}"
