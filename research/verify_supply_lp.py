"""Verify: real ERC20 totalSupply, and who owns/locks the graduated LP.

Answers two questions the dataset alone cannot:
  1. Is the 1e9 curve reserve the whole supply, or is more minted for vesting?
  2. Is the graduated Uniswap LP actually locked, and by whom?
"""
import json, os
from onchain import call, words, RPCS, SEL

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "analysis")
VIRTUAL = "0x0b3e328455c4059EEb9e3f84b5543f74E24e7E1b"
BAL = "0x70a08231"
ZERO = "0x000000000000000000000000000000000000dead"

TARGETS = [
    # name, virtual_id, token, lp/pair, note
    ("REPPO", 41356, "0xFf8104251E7761163faC3211eF5583FB3F8583d6", "0x357C620F454f3b37a67e0231255b479654778580", "BONDING_V2 + Genesis"),
    ("HALO", 130418, "0xbbd27C575fB0e113219D610cc787B02Eeff71d42", "0x85900924bD09898C73EF8B931691D069a943e54A", "ERC20_PRO, declared-only vesting"),
    ("TIBBIR", 18820, None, None, "largest liquidity in sample"),
]


def bal(token, holder):
    r = call(RPCS["BASE"], token, BAL + "0" * 24 + holder.lower().replace("0x", ""))
    w = words(r)
    return w[0] / 1e18 if w else None


def supply(token):
    w = words(call(RPCS["BASE"], token, SEL["totalSupply()"]))
    return w[0] / 1e18 if w else None


def main():
    out = {}
    for name, vid, token, lp, note in TARGETS:
        if not token:
            continue
        rec = {"virtual_id": vid, "app_url": f"https://app.virtuals.io/virtuals/{vid}",
               "token": token, "lp_or_pair": lp, "note": note}
        rec["erc20_total_supply"] = supply(token)
        if lp:
            # is `lp` a Uniswap V2 pair? then it holds both tokens
            rec["lp_holds_agent_token"] = bal(token, lp)
            rec["lp_holds_virtual"] = bal(VIRTUAL, lp)
            lp_supply = supply(lp)
            rec["lp_token_total_supply"] = lp_supply
            if lp_supply:
                for label, holder in (("burn_dead", ZERO),):
                    rec[f"lp_held_by_{label}"] = bal(lp, holder)
        out[name] = rec
        print(json.dumps({name: rec}, indent=2))

    with open(os.path.join(OUT, "supply_lp_check.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
    print("\nwrote analysis/supply_lp_check.json")


if __name__ == "__main__":
    main()
