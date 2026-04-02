"""
IRC MODE command implementation
RFC 1459 Section 4.2.3
"""


class MODECommand:
    def __init__(self, target, modes=None, params=None):
        self.target = target
        self.modes = modes
        self.params = params

    def validate(self):
        if not self.target:
            return False
        if self.target.startswith('#') or self.target.startswith('&'):
            if self.modes:
                if not (self.modes.startswith('+') or self.modes.startswith('-')):
                    return False
                for char in self.modes:
                    if char not in "+-oipstnmlbvk":
                        return False
        else:
            if self.modes:
                if not (self.modes.startswith('+') or self.modes.startswith('-')):
                    return False
                for char in self.modes:
                    if char not in "+-iwso":
                        return False
        return True

    def execute(self, server, client_socket, address):
        if self.target.startswith('#') or self.target.startswith('&'):
            self._execute_channel_mode(server, client_socket, address)
        else:
            self._execute_user_mode(server, client_socket, address)

    def _execute_channel_mode(self, server, client_socket, address):
        channel_name = self.target
        if channel_name not in server.channels:
            server._send_numeric(client_socket, address, 403,
                                 f"{channel_name} :No such channel")
            return

        chan = server.channels[channel_name]

        if not self.modes:
            mode_string = '+' + ''.join(sorted(chan.get('modes', set())))
            mode_param_parts = []
            if chan.get('key'):
                mode_param_parts.append(chan['key'])
            if chan.get('limit') is not None:
                mode_param_parts.append(str(chan['limit']))
            reply = f"{channel_name} {mode_string}"
            if mode_param_parts:
                reply += ' ' + ' '.join(mode_param_parts)
            server._send_numeric(client_socket, address, 324, reply)
            return

        if address not in chan['operators'] and not server._is_operator(address):
            server._send_numeric(client_socket, address, 482,
                                 f"{channel_name} :You're not channel operator")
            return

        mode_params = self.params.split() if self.params else []
        adding = True
        param_idx = 0
        applied_modes = ''
        applied_params = []
        current_dir = '+'

        with server.lock:
            for char in self.modes:
                if char == '+':
                    adding = True
                    if current_dir != '+':
                        applied_modes += '+'
                        current_dir = '+'
                    continue
                elif char == '-':
                    adding = False
                    if current_dir != '-':
                        applied_modes += '-'
                        current_dir = '-'
                    continue

                if char == 'o':
                    if param_idx < len(mode_params):
                        target_nick = mode_params[param_idx]
                        param_idx += 1
                        target_nick_lower = target_nick.lower()
                        if target_nick_lower in server.nicknames:
                            target_addr = server.nicknames[target_nick_lower]
                            if target_addr in chan['members']:
                                if adding:
                                    chan['operators'].add(target_addr)
                                else:
                                    chan['operators'].discard(target_addr)
                                applied_modes += char
                                applied_params.append(target_nick)
                            else:
                                server._send_numeric(client_socket, address, 441,
                                                     f"{target_nick} {channel_name} "
                                                     f":They aren't on that channel")
                        else:
                            server._send_numeric(client_socket, address, 401,
                                                 f"{target_nick} :No such nick/channel")

                elif char == 'v':
                    if param_idx < len(mode_params):
                        target_nick = mode_params[param_idx]
                        param_idx += 1
                        target_nick_lower = target_nick.lower()
                        if target_nick_lower in server.nicknames:
                            target_addr = server.nicknames[target_nick_lower]
                            if target_addr in chan['members']:
                                if adding:
                                    chan['voiced'].add(target_addr)
                                else:
                                    chan['voiced'].discard(target_addr)
                                applied_modes += char
                                applied_params.append(target_nick)

                elif char == 'k':
                    if adding:
                        if chan.get('key'):
                            server._send_numeric(client_socket, address, 467,
                                                 f"{channel_name} :Channel key already set")
                            if param_idx < len(mode_params):
                                param_idx += 1
                            continue
                        if param_idx < len(mode_params):
                            key = mode_params[param_idx]
                            param_idx += 1
                            chan['key'] = key
                            chan['modes'].add('k')
                            applied_modes += char
                            applied_params.append(key)
                    else:
                        if param_idx < len(mode_params):
                            param_idx += 1
                        chan['key'] = None
                        chan['modes'].discard('k')
                        applied_modes += char
                        applied_params.append('*')

                elif char == 'l':
                    if adding:
                        if param_idx < len(mode_params):
                            try:
                                limit = int(mode_params[param_idx])
                                param_idx += 1
                                chan['limit'] = limit
                                chan['modes'].add('l')
                                applied_modes += char
                                applied_params.append(str(limit))
                            except ValueError:
                                param_idx += 1
                    else:
                        chan['limit'] = None
                        chan['modes'].discard('l')
                        applied_modes += char

                elif char == 'b':
                    if param_idx < len(mode_params):
                        mask = mode_params[param_idx]
                        param_idx += 1
                        if adding:
                            if mask not in chan['ban_list']:
                                chan['ban_list'].append(mask)
                        else:
                            if mask in chan['ban_list']:
                                chan['ban_list'].remove(mask)
                        applied_modes += char
                        applied_params.append(mask)
                    else:
                        for ban in chan['ban_list']:
                            server._send_numeric(client_socket, address, 367,
                                                 f"{channel_name} {ban}")
                        server._send_numeric(client_socket, address, 368,
                                             f"{channel_name} :End of channel ban list")

                elif char in 'psitnm':
                    if adding:
                        chan['modes'].add(char)
                    else:
                        chan['modes'].discard(char)
                    applied_modes += char

                else:
                    server._send_numeric(client_socket, address, 472,
                                         f"{char} :is unknown mode char to me")

            if applied_modes and applied_modes not in ('+', '-'):
                if not applied_modes.startswith(('+', '-')):
                    applied_modes = ('+' if adding else '-') + applied_modes
                prefix = server._get_prefix(address)
                mode_msg = f":{prefix} MODE {channel_name} {applied_modes}"
                if applied_params:
                    mode_msg += ' ' + ' '.join(applied_params)
                mode_msg += "\r\n"
                server._send_to_channel(channel_name, mode_msg)

    def _execute_user_mode(self, server, client_socket, address):
        target_nick = self.target
        client = server.clients.get(address)
        if not client:
            return

        if target_nick.lower() != (client['nickname'] or '').lower():
            server._send_numeric(client_socket, address, 502,
                                 ":Cant change mode for other users")
            return

        if not self.modes:
            mode_string = '+' + ''.join(sorted(client.get('modes', set())))
            server._send_numeric(client_socket, address, 221, mode_string)
            return

        adding = True
        applied_modes = ''
        current_dir = '+'

        with server.lock:
            for char in self.modes:
                if char == '+':
                    adding = True
                    if current_dir != '+':
                        applied_modes += '+'
                        current_dir = '+'
                    continue
                elif char == '-':
                    adding = False
                    if current_dir != '-':
                        applied_modes += '-'
                        current_dir = '-'
                    continue

                if char == 'o':
                    # Users cannot set +o via MODE, only remove it
                    if not adding:
                        client['modes'].discard('o')
                        applied_modes += char
                elif char in 'iws':
                    if adding:
                        client['modes'].add(char)
                    else:
                        client['modes'].discard(char)
                    applied_modes += char
                else:
                    server._send_numeric(client_socket, address, 501,
                                         ":Unknown MODE flag")

        if applied_modes and applied_modes not in ('+', '-'):
            if not applied_modes.startswith(('+', '-')):
                applied_modes = ('+' if adding else '-') + applied_modes
            prefix = server._get_prefix(address)
            server._send(client_socket,
                         f":{prefix} MODE {target_nick} {applied_modes}\r\n")

    def to_irc_string(self):
        if self.modes and self.params:
            return f"MODE {self.target} {self.modes} {self.params}"
        elif self.modes:
            return f"MODE {self.target} {self.modes}"
        return f"MODE {self.target}"
