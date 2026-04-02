"""
IRC LIST command implementation
RFC 1459 Section 4.2.6
"""


class LISTCommand:
    def __init__(self, channels=None, server_target=None):
        self.channels = channels
        self.server_target = server_target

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
        server._send_numeric(client_socket, address, 321, "Channel :Users  Name")

        if self.channels:
            channels = [c.strip() for c in self.channels.split(',')]
        else:
            channels = list(server.channels.keys())

        for channel_name in channels:
            if channel_name in server.channels:
                chan = server.channels[channel_name]
                if 's' in chan.get('modes', set()) and address not in chan['members']:
                    continue
                topic = chan.get('topic') or ''
                server._send_numeric(client_socket, address, 322,
                                     f"{channel_name} {len(chan['members'])} :{topic}")

        server._send_numeric(client_socket, address, 323, ":End of /LIST")

    def to_irc_string(self):
        if self.server_target:
            return f"LIST {self.channels} {self.server_target}" if self.channels else f"LIST {self.server_target}"
        return f"LIST {self.channels}" if self.channels else "LIST"
