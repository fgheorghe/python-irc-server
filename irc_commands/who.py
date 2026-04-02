"""
WHO command implementation according to RFC 1459 Section 4.5.1
"""
import fnmatch


class WHOCommand:
    def __init__(self, name=None, operator_only=False):
        self.name = name
        self.operator_only = operator_only

    def validate(self):
        return True

    def execute(self, server, client_socket, address):
        if self.name and (self.name.startswith('#') or self.name.startswith('&')):
            # Channel WHO
            if self.name in server.channels:
                chan = server.channels[self.name]
                for member_addr in chan['members']:
                    member = server.clients.get(member_addr)
                    if not member or not member.get('registered'):
                        continue
                    if ('i' in member.get('modes', set()) and
                            address not in chan['members']):
                        continue
                    if self.operator_only and 'o' not in member.get('modes', set()):
                        continue
                    self._send_who_reply(server, client_socket, address,
                                         self.name, member_addr)
        else:
            for addr, client in server.clients.items():
                if not client.get('registered') or not client['nickname']:
                    continue
                if 'i' in client.get('modes', set()):
                    shares_channel = any(
                        address in chan['members'] and addr in chan['members']
                        for chan in server.channels.values()
                    )
                    if not shares_channel and addr != address:
                        continue
                if self.operator_only and 'o' not in client.get('modes', set()):
                    continue
                if self.name and self.name != '0' and self.name != '*':
                    if not (fnmatch.fnmatch(client['nickname'].lower(), self.name.lower()) or
                            fnmatch.fnmatch(client.get('username', '').lower(), self.name.lower()) or
                            fnmatch.fnmatch(client.get('hostname', '').lower(), self.name.lower()) or
                            fnmatch.fnmatch(client.get('realname', '').lower(), self.name.lower())):
                        continue
                self._send_who_reply(server, client_socket, address,
                                     self.name or '*', addr)

        server._send_numeric(client_socket, address, 315,
                             f"{self.name or '*'} :End of /WHO list")

    def _send_who_reply(self, server, client_socket, address, channel, target_addr):
        target = server.clients.get(target_addr)
        if not target:
            return

        nick = target['nickname']
        user = target.get('username', '*')
        host = target.get('hostname', '*')
        realname = target.get('realname', '')

        chan_display = '*'
        if channel and channel.startswith(('#', '&')) and channel in server.channels:
            chan_display = channel
        else:
            for cname, chan in server.channels.items():
                if target_addr in chan['members']:
                    if 's' not in chan.get('modes', set()) or address in chan['members']:
                        chan_display = cname
                        break

        status = 'G' if target.get('away_message') else 'H'
        if 'o' in target.get('modes', set()):
            status += '*'
        if chan_display in server.channels:
            chan = server.channels[chan_display]
            if target_addr in chan.get('operators', set()):
                status += '@'
            elif target_addr in chan.get('voiced', set()):
                status += '+'

        server._send_numeric(client_socket, address, 352,
                             f"{chan_display} {user} {host} {server.server_name} "
                             f"{nick} {status} :0 {realname}")

    def to_irc_string(self):
        if self.operator_only:
            return f"WHO {self.name} o" if self.name else "WHO"
        if self.name:
            return f"WHO {self.name}"
        return "WHO"
