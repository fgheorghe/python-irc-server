"""
IRC JOIN command implementation
RFC 1459 Section 4.2.1
"""
import fnmatch


class JOINCommand:
    def __init__(self, channels, keys=None):
        self.channels = channels
        self.keys = keys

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
        channel_list = self.channels.split(',')
        keys_list = self.keys.split(',') if self.keys else []
        prefix = server._get_prefix(address)

        with server.lock:
            for i, channel_name in enumerate(channel_list):
                channel_name = channel_name.strip()
                if not channel_name:
                    continue

                key = keys_list[i].strip() if i < len(keys_list) else None

                if channel_name not in server.channels:
                    # Create new channel, creator becomes operator
                    server.channels[channel_name] = {
                        'topic': None,
                        'members': set(),
                        'operators': set(),
                        'voiced': set(),
                        'modes': set(),
                        'key': None,
                        'limit': None,
                        'ban_list': [],
                        'invite_list': set(),
                    }
                    server.channels[channel_name]['members'].add(address)
                    server.channels[channel_name]['operators'].add(address)
                else:
                    chan = server.channels[channel_name]

                    if address in chan['members']:
                        continue

                    # Check invite-only (+i)
                    if 'i' in chan['modes']:
                        if address not in chan.get('invite_list', set()):
                            server._send_numeric(client_socket, address, 473,
                                                 f"{channel_name} :Cannot join channel (+i)")
                            continue

                    # Check ban list (+b)
                    client = server.clients.get(address)
                    if client and chan.get('ban_list'):
                        client_mask = (f"{client['nickname']}!"
                                       f"{client.get('username', '*')}"
                                       f"@{client.get('hostname', address[0])}")
                        banned = any(
                            fnmatch.fnmatch(client_mask.lower(), ban.lower())
                            for ban in chan['ban_list']
                        )
                        if banned:
                            server._send_numeric(client_socket, address, 474,
                                                 f"{channel_name} :Cannot join channel (+b)")
                            continue

                    # Check channel key (+k)
                    if chan.get('key'):
                        if key != chan['key']:
                            server._send_numeric(client_socket, address, 475,
                                                 f"{channel_name} :Cannot join channel (+k)")
                            continue

                    # Check user limit (+l)
                    if chan.get('limit') is not None:
                        if len(chan['members']) >= chan['limit']:
                            server._send_numeric(client_socket, address, 471,
                                                 f"{channel_name} :Cannot join channel (+l)")
                            continue

                    chan['members'].add(address)
                    chan.get('invite_list', set()).discard(address)

                # Send JOIN to all channel members
                server._send_to_channel(channel_name,
                                        f":{prefix} JOIN {channel_name}\r\n")

                # Send topic
                chan = server.channels[channel_name]
                if chan['topic']:
                    server._send_numeric(client_socket, address, 332,
                                         f"{channel_name} :{chan['topic']}")
                else:
                    server._send_numeric(client_socket, address, 331,
                                         f"{channel_name} :No topic is set")

                # Send NAMES list
                server._send_names_for_channel(client_socket, address, channel_name)

    def to_irc_string(self):
        if self.keys:
            return f"JOIN {self.channels} {self.keys}"
        return f"JOIN {self.channels}"
