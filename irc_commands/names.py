"""
IRC NAMES command implementation
RFC 1459 Section 4.2.5
"""


class NAMESCommand:
    def __init__(self, channels=None):
        self.channels = channels

    def validate(self):
        if self.channels:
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
        if self.channels:
            channels = [c.strip() for c in self.channels.split(',')]
        else:
            channels = list(server.channels.keys())

        for channel_name in channels:
            if channel_name in server.channels:
                chan = server.channels[channel_name]
                if 's' in chan.get('modes', set()) and address not in chan['members']:
                    continue
                server._send_names_for_channel(client_socket, address, channel_name)
            else:
                server._send_numeric(client_socket, address, 366,
                                     f"{channel_name} :End of /NAMES list")

        if not self.channels:
            visible_nicks = []
            for addr, client in server.clients.items():
                if client['nickname'] and client.get('registered'):
                    in_channel = any(
                        addr in chan['members']
                        for chan in server.channels.values()
                    )
                    if not in_channel and 'i' not in client.get('modes', set()):
                        visible_nicks.append(client['nickname'])
            if visible_nicks:
                server._send_numeric(client_socket, address, 353,
                                     f"* * :{' '.join(visible_nicks)}")
            server._send_numeric(client_socket, address, 366,
                                 f"* :End of /NAMES list")

    def to_irc_string(self):
        if self.channels:
            return f"NAMES {self.channels}"
        return "NAMES"
