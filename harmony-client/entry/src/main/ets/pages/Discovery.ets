import { socket } from '@kit.NetworkKit';
import { util } from '@kit.ArkTS';

export class ServerInfo {
  name: string = '';
  host: string = '';
  port: number = 24800;
}

const DISC_PORT = 24801;

/** 监听服务端 UDP 广播 durationMs 毫秒，返回去重后的服务端列表。 */
export async function scanServers(durationMs: number): Promise<ServerInfo[]> {
  const found: ServerInfo[] = [];
  const udp: socket.UDPSocket = socket.constructUDPSocketInstance();
  const addr: socket.NetAddress = { address: '0.0.0.0', port: DISC_PORT, family: 1 };
  await udp.bind(addr);
  udp.on('message', (v: socket.SocketMessageInfo) => {
    const text = new util.TextDecoder('utf-8').decodeToString(new Uint8Array(v.message));
    const parts = text.split('|');
    if (parts.length < 3 || parts[0] !== 'DFDISC1') {
      return;
    }
    const host = v.remoteInfo.address;
    for (const s of found) {
      if (s.host === host) {
        return;
      }
    }
    const info = new ServerInfo();
    info.name = parts[1];
    info.host = host;
    info.port = Number(parts[2]);
    found.push(info);
  });
  await new Promise<void>((resolve: () => void) => { setTimeout(resolve, durationMs); });
  udp.off('message');
  await udp.close();
  return found;
}
