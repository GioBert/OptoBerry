"""OptoBerry P300 protocol and bounded user controls for WO1C 204D."""
import time

# Period, bytes per value, conversion, addresses
GROUPS = [
    (5,1,'state','0480'), (5,1,'Hz','1A54'), (5,4,'W','16A4 16A0 16A1'),
    (10,2,'C','0105 0106 010D'), (10,1,'state','0484 048D 0490 0494 0488 0489 04C6'),
    (15,3,'bar','B410 B411'), (15,3,'C','0E10 0E12 0E1B'), (15,2,'C','011E'),
    (30,2,'C','0101 010B'), (30,32,'raw','0700 0704 0708'),
    (30,9,'raw','0710'), (30,1,'state','04C1'),
    (60,2,'C','6000 600C 2000 2001'), (60,1,'code','B000 7902 6015'),
    (60,8,'raw','08E0'), (60,2,'ratio','2007'),
    (300,4,'count','0500'), (300,4,'h','0580 0584 0588 0589 0590'),
    (300,1,'count','163F'), (300,4,'energy','1640 1650 1660 1670'),
    (300,1,'index','1680 1681 1682')
]
PLAN = {k:(period,n,kind) for period,n,kind,keys in GROUPS for k in keys.split()}


def decode(k, data, factor=None):
    _, n, kind = PLAN[k]
    if len(data) != n:
        raise ValueError('size')
    x = int.from_bytes(data, 'little')
    quality = 'ok'
    if kind in ('C','bar','ratio'):
        x = int.from_bytes(data[:2], 'little', signed=True)/10
        if n == 3:
            quality = 'status:' + str(data[2])
        if kind == 'C' and x == 0:
            quality = 'check_sensor'
        return x, {'C':'°C','bar':'bar','ratio':''}[kind], quality
    if kind == 'h':
        return round(x/3600,3), 'h', quality
    if kind == 'energy':
        return (x*factor/10 if factor else None), 'kWh', 'estimate' if factor else 'missing_factor'
    if kind == 'raw':
        return None, '', 'raw'
    if kind == 'index':
        return x/10, '', quality
    if kind == 'state' and x not in (0,1):
        quality = 'check_state'
    return x, kind if kind in ('W','Hz') else '', quality


def packet(body):
    payload = bytes([len(body)]) + body
    return b'\x41' + payload + bytes([sum(payload) & 255])


def parse(frame, op, address, size):
    if (len(frame)<9 or frame[:2]!=b'\x06A' or len(frame)!=frame[2]+4
            or sum(frame[2:-1]) & 255 != frame[-1]
            or frame[3:7]!=bytes([1,op])+bytes.fromhex(address)):
        raise ValueError('invalid P300 response '+address)
    if op==1 and (frame[7]!=size or len(frame)!=9+size):
        raise ValueError('invalid read length')
    if op==2 and (frame[7] not in (0,size) or len(frame)!=9):
        raise ValueError('unexpected write receipt')
    return frame[8:-1]


class Controller:
    def __init__(self, port):
        self.port = port
        self.ready = False
        self.last = 0

    def start(self):
        if self.port.read(1)!=b'\x05':
            raise ValueError('missing ENQ')
        self.port.write(b'\x16\x00\x00')
        if self.port.read(1)!=b'\x06':
            raise ValueError('missing ACK')
        if self.read('00F8')!=b'\x20\x4d':
            raise ValueError('wrong controller')
        self.ready = True

    def close(self):
        self.ready = False
        self.port.write(b'\x04')
        self.port.flush()
        if self.port.read(1)!=b'\x05':
            raise ValueError('missing final ENQ')

    def read(self, k):
        if k != '00F8' and not self.ready:
            raise ValueError('not identified')
        n = 2 if k=='00F8' else PLAN[k][1]
        return self._exchange(1,k,n,b'')

    def _exchange(self, op,k,n,data):
        time.sleep(max(0,self.last+0.14-time.monotonic()))
        body = bytes([0,op])+bytes.fromhex(k)+bytes([n])+data
        self.port.write(packet(body))
        h = self.port.read(3)
        # Only the read-only HC1 label has a 42-byte payload.
        limit = 47 if self.ready and (op,k,n,data)==(1,'B280',42,b'') else 37
        if len(h)!=3 or h[:2]!=b'\x06A' or not 5<=h[2]<=limit:
            raise ValueError('response header '+k)
        self.frame = h+self.port.read(h[2]+1)
        result = parse(self.frame,op,k,n)
        self.port.write(b'\x06')
        self.last = time.monotonic()
        return result

    def history_slot(self, index):
        """Fixed read-only RPC. Never accept arbitrary operations or payloads."""
        if not self.ready or type(index) is not int or not 0 <= index < 30:
            raise ValueError('invalid history request')
        from message_log import captured_slot
        port = self.port
        timeout, write_timeout = port.timeout, port.write_timeout
        try:
            port.timeout, port.write_timeout = .35, .08
            port.write(packet(bytes.fromhex('0007a80109') + bytes([index])))
            frame = port.read(18)
            if captured_slot(frame)['slot'] != index:
                raise ValueError('history slot mismatch')
            port.write(b'\x06')
            self.last = time.monotonic()
            return frame
        finally:
            port.timeout, port.write_timeout = timeout, write_timeout

    def change(self, db, cfg, request):
        if (not self.ready or cfg.get('writes_enabled') is not True
                or cfg.get('allow')!=['room_normal'] or request.get('name')!='room_normal'):
            return 'disabled'
        expected, target, ts = (request.get(k) for k in ('expected','target','created'))
        if (any(type(x) is not int for x in (expected,target,ts))
                or not 18<=target<=22 or abs(target-expected)!=1
                or not 0<=time.time()-ts<=15):
            return 'invalid'
        if db.execute("SELECT 1 FROM commands WHERE outcome='pending'").fetchone():
            return 'locked'
        if db.execute("SELECT 1 FROM commands WHERE created>=?",(ts-300,)).fetchone():
            return 'duplicate_or_cooldown'
        current = int.from_bytes(self.read('2000'),'little')
        if current!=expected*10 or not 0<=time.time()-ts<=15:
            return 'stale'
        db.execute("INSERT INTO commands VALUES (?,?,?,'pending')",(ts,expected,target))
        db.commit()
        # Never retry a write, even on timeout or restart.
        data = (target*10).to_bytes(2,'little')
        self._exchange(2,'2000',2,data)
        if self.read('2000')!=data:
            return 'uncertain'
        db.execute("UPDATE commands SET outcome='verified' WHERE created=?", (ts,))
        db.commit()
        return 'verified'
