import asyncio, json, os, secrets, sys

LISTEN_PORT = 24800
BACKEND = ('127.0.0.1', 24802)
HERE = os.path.dirname(os.path.abspath(__file__))
TRUST = os.path.join(HERE, 'trusted.json')
pair_code = ''

def load():
    try:
        with open(TRUST, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}

def save(d):
    with open(TRUST, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)

def new_code():
    global pair_code
    pair_code = '%06d' % secrets.randbelow(1000000)
    print('PAIR CODE:', pair_code, flush=True)

async def pipe(r, w):
    try:
        while True:
            b = await r.read(65536)
            if not b:
                break
            w.write(b)
            await w.drain()
    except Exception:
        pass
    finally:
        try:
            w.close()
        except Exception:
            pass

async def handle(cr, cw):
    peer = cw.get_extra_info('peername')
    try:
        line = await asyncio.wait_for(cr.readline(), 5)
        parts = line.decode('utf-8', 'ignore').strip().split('|', 2)
        if len(parts) != 3 or parts[0] != 'DFAUTH1' or len(line) > 256:
            raise ValueError('bad auth')
        name, secret = parts[1], parts[2]
        trusted = load()
        if secret.startswith('PAIR:'):
            if pair_code and secrets.compare_digest(secret[5:], pair_code):
                tok = secrets.token_hex(16)
                trusted[tok] = {'name': name, 'ip': peer[0]}
                save(trusted)
                new_code()
                cw.write(('OK|' + tok + '\n').encode())
                print('paired', name, peer[0], flush=True)
            else:
                raise ValueError('bad pair code')
        elif secret in trusted:
            cw.write(b'OK|\n')
        else:
            raise ValueError('untrusted')
        await cw.drain()
    except Exception as e:
        print('deny', peer, e, flush=True)
        try:
            cw.write(b'DENY\n')
            await cw.drain()
        except Exception:
            pass
        cw.close()
        return
    try:
        br, bw = await asyncio.open_connection(*BACKEND)
    except Exception as e:
        print('backend down', e, flush=True)
        cw.close()
        return
    await asyncio.gather(pipe(cr, bw), pipe(br, cw))

async def main():
    new_code()
    srv = await asyncio.start_server(handle, '0.0.0.0', LISTEN_PORT)
    print('gateway on', LISTEN_PORT, '->', BACKEND, flush=True)
    async with srv:
        await srv.serve_forever()

asyncio.run(main())
