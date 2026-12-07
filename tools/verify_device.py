import glob
import json
import os
import select
import termios
import time

def open_port(path):
    fd = os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    attrs = termios.tcgetattr(fd)
    attrs[0] = attrs[1] = attrs[3] = 0
    attrs[4] = attrs[5] = termios.B115200
    termios.tcsetattr(fd, termios.TCSANOW, attrs)
    return fd

def request(fd, payload, timeout=3):
    os.write(fd, (json.dumps(payload) + '\n').encode())
    buffer = b''
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        ready, _, _ = select.select([fd], [], [], .1)
        if ready:
            data = os.read(fd, 16384)
            buffer += data
            while b'\n' in buffer:
                line, buffer = buffer.split(b'\n', 1)
                try:
                    result = json.loads(line)
                    if result.get('id') == payload['id']:
                        return result
                except (ValueError, AttributeError):
                    if b'Traceback' in line or b'Error' in line:
                        print('DEVICE:', line.decode(errors='replace'))
    raise TimeoutError('No protocol response')

found = False
for path in glob.glob('/dev/cu.usbmodem*'):
    fd = open_port(path)
    try:
        try:
            hello = request(fd, {'id': 1, 'op': 'hello'})
        except TimeoutError:
            print(path, 'is not the configuration data port')
            continue
        print('HELLO', path, hello)
        assert hello['ok'] and hello['result']['protocol'] == 1
        config = request(fd, {'id': 2, 'op': 'get_config'})
        assert config['ok']
        current = config['result']
        print('DEVICE STATE', current['state'])
        assert current['state']['screen_available']
        applied = request(fd, {'id': 3, 'op': 'apply', 'keymap': current['keymap'], 'screen': current['screen'], 'layer': 0})
        print('APPLY UNCHANGED CONFIG', applied)
        assert applied['ok'] and applied['result']['state']['screen_available']
        rejected = request(fd, {'id': 4, 'op': 'apply', 'keymap': current['keymap'], 'screen': {'rotation': 90}})
        assert not rejected['ok']
        print('INVALID CONFIG REJECTED', rejected['error'])
        found = True
        break
    finally:
        os.close(fd)
assert found, 'No working data port found'
print('PASS: real-device handshake, configuration read, live apply, OLED availability, and invalid-config rejection')
