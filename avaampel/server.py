#!/usr/bin/env python3
"""AvaAmpel MCP Server v1.0 — Regulatory Readiness Scanner for Avalanche
Port 7009 | Part of FeedOracle × Avalanche infraBUIDL()
"""
import sys, json, logging, hashlib
from datetime import datetime, timezone
import aiohttp
sys.path.insert(0, "/root/whitelabel")
sys.path.insert(0, "/root/rwa_node/mcp")
from shared.utils.mcp_base import WhitelabelMCPServer

logging.basicConfig(level=logging.INFO, format="%(asctime)s [AvaAmpel] %(levelname)s: %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("/root/avalanche/avaampel/avaampel.log", mode="a")])

VERSION = "1.1.0"
PORT_MCP = 7108
PORT_HEALTH = 7118

# Known Avalanche protocols
AVAX_PROTOCOLS = {
    "aave": {"name": "Aave v3 (Avalanche)", "type": "lending", "tvl_usd": 1_200_000_000,
             "audit": "Trail of Bits + OpenZeppelin 2024", "governance": "DAO + Timelock",
             "stablecoins": ["USDC", "USDt", "DAI.e"], "incidents": 0, "oracle": "Chainlink",
             "bridges": [], "multisig": "4/7 Gnosis Safe"},
    "benqi": {"name": "Benqi Finance", "type": "lending", "tvl_usd": 450_000_000,
              "audit": "Halborn 2024", "governance": "DAO", "stablecoins": ["USDC", "USDt"],
              "incidents": 0, "oracle": "Chainlink", "bridges": [], "multisig": "3/5"},
    "traderjoe": {"name": "Trader Joe v2.1", "type": "dex", "tvl_usd": 180_000_000,
                  "audit": "Paladin 2024", "governance": "Multisig", "stablecoins": ["USDC", "USDt"],
                  "incidents": 1, "oracle": "Internal TWAP", "bridges": [], "multisig": "3/5"},
    "pangolin": {"name": "Pangolin Exchange", "type": "dex", "tvl_usd": 35_000_000,
                 "audit": "Hacken 2023", "governance": "DAO", "stablecoins": ["USDC", "USDt", "DAI.e"],
                 "incidents": 0, "oracle": "Internal", "bridges": [], "multisig": "2/3"},
    "stargate": {"name": "Stargate Finance", "type": "bridge", "tvl_usd": 90_000_000,
                 "audit": "Zellic + Quantstamp 2024", "governance": "LayerZero Multisig",
                 "stablecoins": ["USDC", "USDt"], "incidents": 0, "oracle": "LayerZero",
                 "bridges": ["LayerZero"], "multisig": "external"},
    "gmx": {"name": "GMX (Avalanche)", "type": "perp_dex", "tvl_usd": 280_000_000,
            "audit": "ABDK + Guardian 2024", "governance": "Multisig + Timelock",
            "stablecoins": ["USDC", "USDt"], "incidents": 0, "oracle": "Chainlink + GMX Oracle",
            "bridges": [], "multisig": "4/6"},
}


LLAMA_API = "https://api.llama.fi"
PROTOCOL_SLUGS = {
    "aave": "aave", "benqi": "benqi-lending", "traderjoe": "trader-joe",
    "pangolin": "pangolin", "gmx": "gmx", "stargate": "stargate"
}

async def fetch_live_tvl(protocol_id):
    """Fetch live TVL from DeFiLlama for an Avalanche protocol"""
    slug = PROTOCOL_SLUGS.get(protocol_id.lower())
    if not slug: return None
    try:
        async with aiohttp.ClientSession() as s:
            async with s.get(f"{LLAMA_API}/protocol/{slug}",
                           timeout=aiohttp.ClientTimeout(total=10)) as r:
                if r.status == 200:
                    d = await r.json()
                    # Find Avalanche chain TVL
                    chains = d.get("chainTvls", {})
                    avax_tvl = chains.get("Avalanche", {}).get("tvl", [])
                    if avax_tvl:
                        latest = avax_tvl[-1].get("totalLiquidityUSD", 0)
                        return round(latest, 2)
                    # Fallback to total
                    return round(d.get("tvl", [{}])[-1].get("totalLiquidityUSD", 0), 2) if d.get("tvl") else None
    except: pass
    return None

# MiCA-compliant stablecoins on Avalanche
COMPLIANT_STABLES = {"USDC", "EURC", "USDC.e"}

def ts(): return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def _traffic_light(score):
    if score >= 75: return "GREEN"
    if score >= 50: return "YELLOW"
    return "RED"

def _assess_protocol(protocol_id):
    p = AVAX_PROTOCOLS.get(protocol_id.lower())
    if not p:
        return {"protocol": protocol_id, "status": "UNKNOWN", "overall": "RED", "score": 0,
                "reason": f"Protocol '{protocol_id}' not in Avalanche registry."}

    # Score each dimension
    audit_score = 90 if "2024" in p["audit"] or "2025" in p["audit"] else 60 if p["audit"] else 10
    
    compliant_count = sum(1 for s in p["stablecoins"] if s in COMPLIANT_STABLES)
    total_stables = len(p["stablecoins"])
    stable_score = int((compliant_count / max(total_stables, 1)) * 100) if total_stables else 50
    
    gov_score = 90 if "Timelock" in p.get("governance","") else 75 if "DAO" in p.get("governance","") else 60 if "Multisig" in p.get("governance","") else 30
    
    incident_score = 100 if p["incidents"] == 0 else 60 if p["incidents"] == 1 else 30
    
    dep_score = 80 if p.get("oracle") == "Chainlink" else 60
    if p.get("bridges"): dep_score -= 15  # bridge dependency = risk
    
    overall = int((audit_score + stable_score + gov_score + incident_score + dep_score) / 5)
    
    evidence = json.dumps({"protocol": protocol_id, "score": overall, "ts": ts()}, sort_keys=True)
    
    non_compliant = [s for s in p["stablecoins"] if s not in COMPLIANT_STABLES]
    
    return {
        "protocol": protocol_id,
        "name": p["name"],
        "type": p["type"],
        "chain": "avalanche-c",
        "overall_score": overall,
        "overall_ampel": _traffic_light(overall),
        "dimensions": {
            "smart_contract_audit": {"score": audit_score, "ampel": _traffic_light(audit_score),
                                     "detail": p["audit"]},
            "stablecoin_exposure": {"score": stable_score, "ampel": _traffic_light(stable_score),
                                    "compliant": [s for s in p["stablecoins"] if s in COMPLIANT_STABLES],
                                    "non_compliant": non_compliant,
                                    "detail": f"{compliant_count}/{total_stables} MiCA-compliant"},
            "governance": {"score": gov_score, "ampel": _traffic_light(gov_score),
                          "detail": p["governance"]},
            "incident_history": {"score": incident_score, "ampel": _traffic_light(incident_score),
                                "incidents": p["incidents"]},
            "third_party_dependencies": {"score": dep_score, "ampel": _traffic_light(dep_score),
                                         "oracle": p.get("oracle"), "bridges": p.get("bridges", [])},
        },
        "recommendations": [
            f"Replace non-compliant stablecoins: {', '.join(non_compliant)}" if non_compliant else None,
            "Add timelock to governance" if "Timelock" not in p.get("governance","") else None,
            "Schedule 2025/2026 audit" if "2024" not in p["audit"] and "2025" not in p["audit"] else None,
        ],
        "evidence_hash": f"sha256:{hashlib.sha256(evidence.encode()).hexdigest()}",
        "assessed_at": ts()
    }

async def handle_assess(args):
    protocol = args.get("protocol", "")
    result = _assess_protocol(protocol)
    # Enrich with live TVL
    live_tvl = await fetch_live_tvl(protocol)
    if live_tvl and isinstance(result, dict) and "name" in result:
        result["live_tvl_usd"] = live_tvl
    # Clean None recommendations
    if "recommendations" in result:
        result["recommendations"] = [r for r in result["recommendations"] if r]
    return {"schema_version": "1.0", "tool": "avaampel_assess", **result}

async def handle_dashboard(args):
    results = {}
    for pid in AVAX_PROTOCOLS:
        r = _assess_protocol(pid)
        if "recommendations" in r:
            r["recommendations"] = [x for x in r["recommendations"] if x]
        results[pid] = r
    
    green = sum(1 for r in results.values() if r["overall_ampel"] == "GREEN")
    yellow = sum(1 for r in results.values() if r["overall_ampel"] == "YELLOW")
    red = sum(1 for r in results.values() if r["overall_ampel"] == "RED")
    
    return {"schema_version": "1.0", "tool": "avaampel_dashboard", "chain": "avalanche-c",
            "protocols_scanned": len(results), "results": results,
            "summary": {"green": green, "yellow": yellow, "red": red},
            "headline": f"Avalanche Regulatory Readiness: {green} GREEN, {yellow} YELLOW, {red} RED",
            "scanned_at": ts()}

async def handle_stablecoin_check(args):
    protocol = args.get("protocol", "")
    p = AVAX_PROTOCOLS.get(protocol.lower())
    if not p:
        return {"protocol": protocol, "error": "Protocol not found"}
    compliant = [s for s in p["stablecoins"] if s in COMPLIANT_STABLES]
    non_compliant = [s for s in p["stablecoins"] if s not in COMPLIANT_STABLES]
    return {"protocol": protocol, "chain": "avalanche-c",
            "compliant_stablecoins": compliant, "non_compliant_stablecoins": non_compliant,
            "mica_ready": len(non_compliant) == 0,
            "action_required": f"Replace {', '.join(non_compliant)} with MiCA-compliant alternatives" if non_compliant else "All stablecoins MiCA-compliant",
            "assessed_at": ts()}

server = WhitelabelMCPServer(product_name="AvaAmpel", product_slug="avaampel",
                             version=VERSION, port_mcp=PORT_MCP, port_health=PORT_HEALTH)
server.register_tool("avaampel_assess",
    "MiCA/DORA regulatory readiness assessment for an Avalanche protocol. Returns traffic-light (GREEN/YELLOW/RED, credits=0) across 5 dimensions.",
    {"protocol": {"type": "string", "description": "Protocol ID (aave, benqi, traderjoe, pangolin, gmx, stargate)"}}, handle_assess)
server.register_tool("avaampel_dashboard",
    "Full regulatory readiness dashboard for ALL major Avalanche protocols. Returns traffic-light scores for the entire ecosystem.", {}, handle_dashboard, credits=0)
server.register_tool("avaampel_stablecoin_check",
    "Check which stablecoins a protocol uses and whether they are MiCA-compliant. Returns action items for non-compliant exposure.",
    {"protocol": {"type": "string", "description": "Protocol ID"}}, handle_stablecoin_check, credits=0)

if __name__ == "__main__": server.run()
