"""
IRC TOPIC command implementation
RFC 1459 Section 4.2.4
"""


class TOPICCommand:
    def __init__(self, channel, topic=None):
        self.channel = channel
        self.topic = topic

    def validate(self):
        if not self.channel:
            return False
        if not (self.channel.startswith('#') or self.channel.startswith('&')):
            return False
        if ' ' in self.channel or '\r' in self.channel or '\n' in self.channel:
            return False
        if self.topic:
            if '\r' in self.topic or '\n' in self.topic:
                return False
        return True

    def execute(self, server, client_socket, address):
        if self.channel not in server.channels:
            server._send_numeric(client_socket, address, 403,
                                 f"{self.channel} :No such channel")
            return

        chan = server.channels[self.channel]

        if address not in chan['members']:
            server._send_numeric(client_socket, address, 442,
                                 f"{self.channel} :You're not on that channel")
            return

        if self.topic is None:
            if chan['topic']:
                server._send_numeric(client_socket, address, 332,
                                     f"{self.channel} :{chan['topic']}")
            else:
                server._send_numeric(client_socket, address, 331,
                                     f"{self.channel} :No topic is set")
        else:
            if 't' in chan.get('modes', set()):
                if address not in chan['operators'] and not server._is_operator(address):
                    server._send_numeric(client_socket, address, 482,
                                         f"{self.channel} :You're not channel operator")
                    return
            with server.lock:
                chan['topic'] = self.topic
            prefix = server._get_prefix(address)
            server._send_to_channel(self.channel,
                                    f":{prefix} TOPIC {self.channel} :{self.topic}\r\n")

    def to_irc_string(self):
        if self.topic:
            return f"TOPIC {self.channel} :{self.topic}"
        return f"TOPIC {self.channel}"
