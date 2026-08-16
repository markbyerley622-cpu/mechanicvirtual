"""Shared multi-chain RPC plumbing for Phase 2 forensics."""
import json, time, urllib.request

UA = "virtuals-launch-research/2.0"

RPCS = {
    "BASE": [
        "https://base-rpc.publicnode.com",
        "https://1rpc.io/base",
        "https://mainnet.base.org",
    ],
    "ROBINHOOD": [
        "https://rpc.mainnet.chain.robinhood.com",
    ],
}

SEL = {
    "getReserves()":  "0x0902f1ac",
    "totalSupply()":  "0x18160ddd",
    "token0()":       "0x0dfe1681",
    "token1()":       "0xd21220a7",
    "tokenA()":       "0x0fc63d10",
    "tokenB()":       "0x5f64b55b",
    "decimals()":     "0x313ce567",
    "owner()":        "0x8da5cb5b",
    "factory()":      "0xc45a0155",
    "balanceOf(a)":   "0x70a08231",
}
TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
ZERO40 = "0" * 40
_id = [0]


def rpc(chain, method, params, retries=2):
    urls = RPCS.get(chain, [])
    last = {"error": {"message": f"no rpc for {chain}"}}
    for attempt in range(retries):
        for url in urls:
            _id[0] += 1
            body = json.dumps({"jsonrpc": "2.0", "id": _id[0],
                               "method": method, "params": params}).encode()
            req = urllib.request.Request(url, data=body, headers={
                "content-type": "application/json", "accept": "application/json",
                "user-agent": UA})
            try:
                with urllib.request.urlopen(req, timeout=45) as r:
                    out = json.loads(r.read().decode())
                if "result" in out:
                    return out
                last = out
            except Exception as exc:
                last = {"error": {"message": f"{url}: {exc}"}}
        time.sleep(0.4)
    return last


def call(chain, to, data):
    return rpc(chain, "eth_call", [{"to": to, "data": data}, "latest"]).get("result")


def words(hexstr):
    if not hexstr or not hexstr.startswith("0x"):
        return []
    h = hexstr[2:]
    return [int(h[i:i + 64], 16) for i in range(0, len(h) - 63, 64)]


def addr_arg(a):
    return "0" * 24 + a.lower().replace("0x", "")


def balance_of(chain, token, holder):
    w = words(call(chain, token, SEL["balanceOf(a)"] + addr_arg(holder)))
    return w[0] / 1e18 if w else None


def total_supply(chain, token):
    w = words(call(chain, token, SEL["totalSupply()"]))
    return w[0] / 1e18 if w else None


def get_code(chain, addr):
    return rpc(chain, "eth_getCode", [addr, "latest"]).get("result")


def chain_id(chain):
    r = rpc(chain, "eth_chainId", []).get("result")
    return int(r, 16) if r else None


def get_logs(chain, address, topics, from_block="0x0", to_block="latest"):
    out = rpc(chain, "eth_getLogs", [{
        "address": address, "topics": topics,
        "fromBlock": from_block, "toBlock": to_block}])
    return out.get("result"), out.get("error")


def topic_addr(topic):
    return "0x" + topic[-40:] if topic and len(topic) >= 42 else None
