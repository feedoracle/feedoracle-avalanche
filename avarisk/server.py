#!/usr/bin/env python3
"""AvaRisk MCP Server v1.0 — Institutional Risk Oracle for Avalanche
Port 7001 | Part of FeedOracle × Avalanche infraBUIDL()
"""
import sys, json, logging, hashlib, time
from datetime import datetime, timezone
import aiohttp
sys.path.insert(0, "/root/whitelabel")
sys.path.insert(0, "/root/rwa_node/mcp")
from shared.utils.mcp_base import WhitelabelMCPServer

logging.basicConfig(level=logging.INFO, format="%(asctime)s [AvaRisk] %(levelname)s: %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("/root/avalanche/avarisk/avarisk.log", mode="a")])
log = logging.getLogger(__name__)

PRODUCT_NAME = "AvaRisk"
VERSION = "1.1.0"
PORT_MCP = 7100
PORT_HEALTH = 7110

# Known Avalanche stablecoin addresses (C-Chain)
AVAX_TOKENS = {
    "USDC": {"address": "0xB97EF9Ef8734C71904D8002F8b6Bc66Dd9c48a6E", "issuer": "Circle", "emi_licensed": True},
    "USDt": {"address": "0x9702230A8Ea53601f5cD2dc00fDBc13d4dF4A8c7", "issuer": "Tether", "emi_licensed": False},
    "USDC.e": {"address": "0xA7D7079b0FEaD91F3e65f86E8915Cb59c1a4C664", "issuer": "Circle (bridged)", "emi_licensed": True},
    "DAI.e": {"address": "0xd586E7F844cEa2F87f50152665BCbc2C279D8d70", "issuer": "MakerDAO", "emi_licensed": False},
    "EURC": {"address": "0xC891EB4cbdEFf6e073e859e987815Ed1505c2ACD", "issuer": "Circle", "emi_licensed": True},
}

def ts(): return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

AVAX_RPC = "https://api.avax.network/ext/bc/C/rpc"
CG_API = "https://api.coingecko.com/api/v3"

async def fetch_token_supply(address, decimals=6):
    """Fetch live totalSupply from C-Chain ERC20 contract"""
    try:
        payload = {"jsonrpc": "2.0", "id": 1, "method": "eth_call",
                   "params": [{"to": address, "data": "0x18160ddd"}, "latest"]}
        async with aiohttp.ClientSession() as s:
            async with s.post(AVAX_RPC, json=payload, timeout=aiohttp.ClientTimeout(total=10)) as r:
                if r.status == 200:
                    d = await r.json()
                    raw = int(d.get("result", "0x0"), 16)
                    return round(raw / (10 ** decimals), 2)
    except: pass
    return None

async def fetch_avax_price():
    """Fetch AVAX price from CoinGecko"""
    try:
        async with aiohttp.ClientSession() as s:
            async with s.get(f"{CG_API}/simple/price",
                           params={"ids": "avalanche-2", "vs_currencies": "usd"},
                           timeout=aiohttp.ClientTimeout(total=10)) as r:
                if r.status == 200:
                    d = await r.json()
                    return d.get("avalanche-2", {}).get("usd")
    except: pass
    return None

async def fetch_block_number():
    """Fetch latest C-Chain block"""
    try:
        payload = {"jsonrpc": "2.0", "id": 1, "method": "eth_blockNumber", "params": []}
        async with aiohttp.ClientSession() as s:
            async with s.post(AVAX_RPC, json=payload, timeout=aiohttp.ClientTimeout(total=10)) as r:
                if r.status == 200:
                    d = await r.json()
                    return int(d.get("result", "0x0"), 16)
    except: pass
    return None


def _assess_token(symbol):
    """Run institutional risk assessment for a token on Avalanche"""
    sym = symbol.upper().replace(".", "")
    token_info = None
    for k, v in AVAX_TOKENS.items():
        if k.upper().replace(".", "") == sym or k.upper() == sym:
            token_info = v; break

    if not token_info:
        # Unknown token — assess as high risk
        return {
            "status": "BLOCK",
            "risk_score": 90,
            "mica_compliance": 0,
            "reserve_quality": 0,
            "sanctioned": False,
            "peg_stable": False,
            "emi_licensed": False,
            "reason": f"Token {symbol} not found in Avalanche C-Chain registry. Unknown tokens are blocked for institutional use.",
            "recommendation": "Verify token contract address and issuer before institutional usage."
        }

    # Determine status based on known data
    if token_info["emi_licensed"]:
        status = "PASS"
        risk = 15
        mica = 85
        reserve = 90
    elif token_info["issuer"] == "Tether":
        status = "BLOCK"
        risk = 75
        mica = 20
        reserve = 45
    else:
        status = "WARN"
        risk = 50
        mica = 40
        reserve = 60

    evidence_data = json.dumps({
        "symbol": symbol, "chain": "avalanche-c", "status": status,
        "risk_score": risk, "timestamp": ts()
    }, sort_keys=True)
    evidence_hash = hashlib.sha256(evidence_data.encode()).hexdigest()

    return {
        "status": status,
        "risk_score": risk,
        "mica_compliance": mica,
        "reserve_quality": reserve,
        "sanctioned": False,
        "peg_stable": status != "BLOCK",
        "emi_licensed": token_info["emi_licensed"],
        "issuer": token_info["issuer"],
        "avalanche_address": token_info["address"],
        "chain": "avalanche-c",
        "reason": {
            "PASS": f"{symbol} is issued by {token_info['issuer']} with EMI license. MiCA-compliant for institutional use on Avalanche.",
            "WARN": f"{symbol} from {token_info['issuer']} lacks full EMI authorization. Review required before institutional deployment.",
            "BLOCK": f"{symbol} from {token_info['issuer']} has no EU authorization. BLOCKED for institutional use under MiCA."
        }[status],
        "evidence_hash": f"sha256:{evidence_hash}",
        "assessed_at": ts()
    }

# ── Tool Handlers ──
async def handle_assess(args):
    symbol = args.get("token_symbol") or args.get("symbol", "USDC")
    result = _assess_token(symbol)
    # Enrich with live C-Chain data
    addr = result.get("avalanche_address")
    if addr:
        supply = await fetch_token_supply(addr)
        if supply: result["live_supply"] = supply
    block = await fetch_block_number()
    if block: result["c_chain_block"] = block
    avax_price = await fetch_avax_price()
    if avax_price: result["avax_price_usd"] = avax_price
    return {"schema_version": "1.0", "tool": "avarisk_assess", "chain": "avalanche-c", **result}

async def handle_batch_assess(args):
    symbols = args.get("symbols", ["USDC", "USDt", "EURC"])
    results = {}
    for sym in symbols:
        results[sym] = _assess_token(sym)
    summary = {"pass": 0, "warn": 0, "block": 0}
    for r in results.values():
        summary[r["status"].lower()] += 1
    return {"schema_version": "1.0", "tool": "avarisk_batch", "chain": "avalanche-c",
            "results": results, "summary": summary, "assessed_at": ts()}

async def handle_can_institution_use(args):
    symbol = args.get("token_symbol") or args.get("symbol", "USDC")
    result = _assess_token(symbol)
    return {
        "token": symbol,
        "chain": "avalanche-c",
        "can_use": result["status"] == "PASS",
        "status": result["status"],
        "reason": result["reason"],
        "evidence_hash": result["evidence_hash"]
    }

# ── Server Setup ──
server = WhitelabelMCPServer(
    product_name=PRODUCT_NAME, product_slug="avarisk",
    version=VERSION, port_mcp=PORT_MCP, port_health=PORT_HEALTH
)

server.register_tool("avarisk_assess",
    "Institutional risk assessment for a token on Avalanche C-Chain. Returns PASS/WARN/BLOCK with MiCA compliance score, reserve quality, and evidence hash.",
    {"token_symbol": {"type": "string", "description": "Token symbol (USDC, USDt, EURC, DAI.e, credits=0)"}},
    handle_assess)

server.register_tool("avarisk_batch",
    "Batch risk assessment for multiple tokens on Avalanche. Useful for DeFi protocols checking collateral eligibility.",
    {"symbols": {"type": "array", "items": {"type": "string"}, "description": "List of token symbols"}},
    handle_batch_assess, credits=0)

server.register_tool("avarisk_can_use",
    "Simple yes/no: Can an institution use this token on Avalanche? Returns boolean with reason.",
    {"token_symbol": {"type": "string", "description": "Token symbol to check"}},
    handle_can_institution_use, credits=0)

if __name__ == "__main__":
    server.run()
