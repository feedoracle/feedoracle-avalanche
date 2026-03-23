# 🏔️ FeedOracle × Avalanche — Compliance & Evidence Infrastructure

> **"Avalanche has price oracles. FeedOracle brings risk oracles, compliance oracles, and evidence infrastructure."**

Three verified smart contracts and five MCP servers providing the missing compliance layer for Avalanche's institutional adoption.

## Smart Contracts — Avalanche C-Chain Mainnet

| Contract | Address | Verified |
|----------|---------|----------|
| **AvaRisk** — Institutional Risk Oracle | [`0xc194...451a0`](https://snowtrace.io/address/0xc194bfee3d508fb361e90f638611271b222451a0) | ✅ |
| **AvaEvidence** — On-Chain Evidence Anchor | [`0x4f1d...cab50`](https://snowtrace.io/address/0x4f1d269286ba8b42960765f4f16b7a172cab0a50) | ✅ |
| **SubnetGuard** — Cross-Subnet Compliance Passport | [`0x16b8...bf251`](https://snowtrace.io/address/0x16b827f23c104ee98564fdfea1ace533bfcbf251) | ✅ |

## AvaRisk — Institutional Risk Oracle

**The question Chainlink doesn't answer:** Can a regulated institution use this token?

```solidity
// Any Avalanche smart contract can call:
bool safe = AvaRisk(0xc194...).isCompliant(tokenAddress);
// Returns: true (PASS), false (WARN/BLOCK)

AvaRisk.Status status = AvaRisk(0xc194...).riskStatus(tokenAddress);
// Returns: PASS / WARN / BLOCK with evidence hash
```

**Live data on-chain:**
- USDC → `PASS` ✅ (Circle EMI-licensed, MiCA-compliant)
- USDT → `BLOCK` 🔴 (No EU authorization, MiCA non-compliant)

### What AvaRisk checks:
- MiCA compliance score (0-100)
- Reserve quality (MiCA Art. 53)
- EMI license status
- Sanctions screening (EU/OFAC/UN)
- Peg stability (MiCA Art. 35)
- Evidence hash linking to off-chain FeedOracle assessment

## AvaEvidence — On-Chain Evidence Anchor

Every FeedOracle compliance assessment gets a SHA-256 hash anchored on Avalanche C-Chain.

```solidity
// Verify any evidence hash exists on-chain:
(bool exists, uint64 timestamp) = AvaEvidence(0x4f1d...).verifyEvidence(hash);

// Batch verification via Merkle roots for cost efficiency
AvaEvidence(0x4f1d...).anchorBatch(merkleRoot, leafHashes, batchId);
```

**Key property:** Verification works without FeedOracle. Anyone can check if evidence was anchored and when.

## SubnetGuard — Cross-Subnet Compliance Passport

**The killer feature nobody else has.** When institutional Subnet A wants to interact with Subnet B, SubnetGuard provides a verifiable compliance passport.

```solidity
// Can these two subnets safely interact?
bool ok = SubnetGuard(0x16b8...).canInteract(subnetIdA, subnetIdB);

// Is this subnet institutional-grade?
bool institutional = SubnetGuard(0x16b8...).isInstitutionalGrade(subnetId);

// Get full compliance passport
SubnetGuard.SubnetPassport memory passport = SubnetGuard(0x16b8...).getPassport(subnetId);
```

### Passport dimensions:
- Validator decentralization
- Smart contract audit score
- Stablecoin exposure (MiCA-compliant?)
- Governance structure
- Regulatory status
- Incident history

## MCP Servers (15 Tools)

All five plugins are also available as MCP servers for AI agent integration:

| Server | Endpoint | Tools |
|--------|----------|-------|
| AvaRisk | `feedoracle.io/mcp/avarisk/` | `avarisk_assess`, `avarisk_batch`, `avarisk_can_use` |
| AvaEvidence | `feedoracle.io/mcp/avaevidence/` | `avaevidence_anchor`, `avaevidence_verify`, `avaevidence_batch` |
| SubnetGuard | `feedoracle.io/mcp/subnetguard/` | `subnetguard_assess`, `subnetguard_can_interact`, `subnetguard_list` |
| AvaRWA | `feedoracle.io/mcp/avarwa/` | `avarwa_due_diligence`, `avarwa_scan`, `avarwa_reserve_proof` |
| AvaAmpel | `feedoracle.io/mcp/avaampel/` | `avaampel_assess`, `avaampel_dashboard`, `avaampel_stablecoin_check` |

## Architecture

```
┌─────────────────────────────────────────────┐
│           Avalanche C-Chain (43114)          │
│  ┌──────────┐ ┌───────────┐ ┌────────────┐ │
│  │ AvaRisk  │ │AvaEvidence│ │SubnetGuard │ │
│  │ (verified)│ │ (verified)│ │ (verified) │ │
│  └────┬─────┘ └─────┬─────┘ └─────┬──────┘ │
└───────┼─────────────┼─────────────┼─────────┘
        │             │             │
┌───────┴─────────────┴─────────────┴─────────┐
│       FeedOracle Evidence Layer (MCP)        │
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌────┐ ┌─────┐ │
│  │Risk  │ │Evid. │ │Subnet│ │RWA │ │Ampel│ │
│  │3 tools│ │3 tools│ │3 tools│ │3t  │ │3t   │ │
│  └──────┘ └──────┘ └──────┘ └────┘ └─────┘ │
└─────────────────────────────────────────────┘
```

## Building & Deploying

```bash
# Prerequisites: Foundry (forge, cast)
cd contracts
forge build

# Deploy to mainnet (requires AVAX)
source ../.env
forge create src/AvaRisk.sol:AvaRisk \
  --private-key $PRIVATE_KEY \
  --rpc-url https://api.avax.network/ext/bc/C/rpc \
  --constructor-args $ORACLE_ADDRESS \
  --broadcast
```

## About FeedOracle

FeedOracle is a compliance evidence infrastructure platform providing cryptographically signed, blockchain-anchored data for MiCA, DORA, and RWA compliance. Every API response includes ECDSA signatures, SHA-256 hashes, and XRPL/Polygon/Avalanche blockchain anchors.

- **Website:** [feedoracle.io](https://feedoracle.io)
- **Ampel Dashboard:** [feedoracle.io/ampel](https://feedoracle.io/ampel/)
- **Blog Post:** [FeedOracle × Avalanche](https://feedoracle.io/blog/feedoracle-avalanche-infrastructure)
- **Core MCP:** [feedoracle.io/mcp/](https://feedoracle.io/mcp/)
- **Total Platform:** 484 MCP tools across 49 servers (44 core + 5 Avalanche)

## License

MIT
