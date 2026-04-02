"""
IRC NOTICE command implementation
RFC 1459 Section 4.4.2
NOTICE is like PRIVMSG but MUST NOT generate automatic error replies.
"""


class NOTICECommand:
    def __init__(self, target, text):
        self.target = target
        self.text = text

    def validate(self):
        if not self.target or not self.text:
            return False
        if '\r' in self.target or '\n' in self.target:
            return False
        if '\r' in self.text or '\n' in self.text:
            return False
        return True

    def execute(self, server, client_socket, address):
        prefix = server._get_prefix(address)

        for recv in self.target.split(','):
            recv = recv.strip()
            if not recv:
                continue

            if recv.startswith('#') or recv.startswith('&'):
                if recv in server.channels:
                    chan = server.channels[recv]
                    if 'n' in chan.get('modes', set()) and address not in chan['members']:
                        continue
                    if 'm' in chan.get('modes', set()):
                        if (address not in chan['operators'] and
                                address not in chan['voiced'] and
                                not server._is_operator(address)):
                            continue
                    msg = f":{prefix} NOTICE {recv} :{self.text}\r\n"
                    server._send_to_channel(recv, msg, exclude=address)
            else:
                recv_lower = recv.lower()
                if recv_lower in server.nicknames:
                    target_addr = server.nicknames[recv_lower]
                    target_client = server.clients.get(target_addr)
                    if target_client:
                        msg = f":{prefix} NOTICE {recv} :{self.text}\r\n"
                        server._send(target_client['socket'], msg)

    def to_irc_string(self):
        return f"NOTICE {self.target} :{self.text}"
