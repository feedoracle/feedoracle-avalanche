#!/usr/bin/env python3
"""SubnetGuard MCP Server v1.0 — Cross-Subnet Compliance Passport
Port 7005 | THE KILLER PLUGIN — nobody else has this
"""
import sys, json, logging, hashlib
from datetime import datetime, timezone
import aiohttp
sys.path.insert(0, "/root/whitelabel")
sys.path.insert(0, "/root/rwa_node/mcp")
from shared.utils.mcp_base import WhitelabelMCPServer

logging.basicConfig(level=logging.INFO, format="%(asctime)s [SubnetGuard] %(levelname)s: %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("/root/avalanche/subnetguard/subnetguard.log", mode="a")])

VERSION = "1.1.0"
PORT_MCP = 7104
PORT_HEALTH = 7114


AVAX_PCHAIN = "https://api.avax.network/ext/bc/P"

async def fetch_subnet_count():
    """Fetch live subnet/blockchain count from P-Chain"""
    try:
        payload = {"jsonrpc": "2.0", "id": 1, "method": "platform.getBlockchains", "params": {}}
        async with aiohttp.ClientSession() as s:
            async with s.post(AVAX_PCHAIN, json=payload, timeout=aiohttp.ClientTimeout(total=15)) as r:
                if r.status == 200:
                    d = await r.json()
                    chains = d.get("result", {}).get("blockchains", [])
                    return {"total_blockchains": len(chains), "sample": [c.get("name","?") for c in chains[:5]]}
    except: pass
    return None

# Known Avalanche Subnets (production would query P-Chain)
KNOWN_SUBNETS = {
    "spruce": {"name": "Spruce Subnet", "type": "institutional", "operator": "Ava Labs / T. Rowe Price",
               "validators": 8, "governance": "multisig_3of5", "audit": "Halborn 2025", "score": 88},
    "evergreen": {"name": "Evergreen Subnet", "type": "institutional", "operator": "Ava Labs",
                  "validators": 12, "governance": "multisig_4of7", "audit": "Trail of Bits 2025", "score": 92},
    "intain": {"name": "Intain Subnet", "type": "rwa_tokenization", "operator": "Intain Inc.",
               "validators": 5, "governance": "admin_key", "audit": "CertiK 2024", "score": 72},
    "dexalot": {"name": "Dexalot Subnet", "type": "defi_exchange", "operator": "Dexalot Foundation",
                "validators": 15, "governance": "dao", "audit": "Hacken 2025", "score": 78},
    "swimmer": {"name": "Swimmer Network", "type": "gaming", "operator": "Crabada/DeFi Kingdoms",
                "validators": 10, "governance": "multisig_2of3", "audit": "None", "score": 45},
}

def ts(): return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def _assess_subnet(subnet_id):
    s = KNOWN_SUBNETS.get(subnet_id.lower())
    if not s:
        return {"subnet_id": subnet_id, "risk_level": "UNASSESSED", "compliance_score": 0,
                "reason": f"Subnet '{subnet_id}' not in registry. Submit for assessment."}
    score = s["score"]
    risk = "LOW" if score >= 80 else "MEDIUM" if score >= 60 else "HIGH" if score >= 40 else "CRITICAL"
    institutional = score >= 75 and s["type"] == "institutional"
    evidence = json.dumps({"subnet": subnet_id, "score": score, "ts": ts()}, sort_keys=True)
    return {
        "subnet_id": subnet_id, "subnet_name": s["name"], "subnet_type": s["type"],
        "operator": s["operator"], "risk_level": risk, "compliance_score": score,
        "is_institutional_grade": institutional,
        "dimensions": {
            "validator_decentralization": min(s["validators"] * 8, 100),
            "contract_audit": 90 if "2025" in s.get("audit","") else 60 if s.get("audit","None") != "None" else 10,
            "governance": 90 if "multisig" in s["governance"] and "3of5" in s["governance"] or "4of7" in s["governance"] else 70 if "dao" in s["governance"] or "multisig" in s["governance"] else 30,
            "regulatory_readiness": 85 if institutional else 50,
        },
        "last_audit": s.get("audit", "None"),
        "evidence_hash": f"sha256:{hashlib.sha256(evidence.encode()).hexdigest()}",
        "assessed_at": ts()
    }

async def handle_assess(args):
    subnet_id = args.get("subnet_id", "")
    return {"schema_version": "1.0", "tool": "subnetguard_assess", **_assess_subnet(subnet_id)}

async def handle_can_interact(args):
    subnet_a = args.get("subnet_a", "")
    subnet_b = args.get("subnet_b", "")
    a = _assess_subnet(subnet_a)
    b = _assess_subnet(subnet_b)
    can = a["compliance_score"] >= 60 and b["compliance_score"] >= 60 and a["risk_level"] != "CRITICAL" and b["risk_level"] != "CRITICAL"
    return {
        "subnet_a": {"id": subnet_a, "score": a["compliance_score"], "risk": a["risk_level"]},
        "subnet_b": {"id": subnet_b, "score": b["compliance_score"], "risk": b["risk_level"]},
        "can_interact": can,
        "reason": "Both subnets meet minimum compliance threshold (60+)" if can else "One or both subnets below compliance threshold",
        "assessed_at": ts()
    }

async def handle_list(args):
    live = await fetch_subnet_count()
    result = {"subnets": [{"id": k, **_assess_subnet(k)} for k in KNOWN_SUBNETS], 
              "assessed_subnets": len(KNOWN_SUBNETS)}
    if live:
        result["avalanche_network"] = live
    return result

server = WhitelabelMCPServer(product_name="SubnetGuard", product_slug="subnetguard",
                             version=VERSION, port_mcp=PORT_MCP, port_health=PORT_HEALTH)
server.register_tool("subnetguard_assess", "Assess compliance of an Avalanche Subnet. Returns compliance passport with risk level and dimension scores.",
    {"subnet_id": {"type": "string", "description": "Avalanche Subnet ID (e.g. spruce, evergreen, dexalot, credits=0)"}}, handle_assess)
server.register_tool("subnetguard_can_interact", "Can two Avalanche Subnets safely interact? Cross-subnet compliance check.",
    {"subnet_a": {"type": "string"}, "subnet_b": {"type": "string"}}, handle_can_interact, credits=0)
server.register_tool("subnetguard_list", "List all assessed Avalanche Subnets with compliance scores.", {}, handle_list, credits=0)

if __name__ == "__main__": server.run()
