#!/bin/bash
# FeedOracle × Avalanche — Deploy to Mainnet Testnet
# Usage: ./deploy-mainnet.sh
set -e

cd /root/avalanche/contracts
source /root/avalanche/.env

echo "╔══════════════════════════════════════════════════════════╗"
echo "║  🏔️  FeedOracle × Avalanche — Mainnet Deploy               ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""
echo "Deployer: $DEPLOYER_ADDRESS"
echo "Oracle:   $ORACLE_ADDRESS"
echo "RPC:      $MAINNET_RPC"
echo ""

# Check balance
BAL=$(cast balance $DEPLOYER_ADDRESS --rpc-url $MAINNET_RPC 2>/dev/null)
echo "Balance: $BAL wei ($(echo "scale=4; $BAL / 1000000000000000000" | bc) AVAX)"

if [ "$BAL" = "0" ]; then
  echo ""
  echo "❌ No AVAX! Get testnet AVAX from:"
  echo "   https://you need real AVAX/?subnet=c&token=c"
  echo "   Address: $DEPLOYER_ADDRESS"
  exit 1
fi

echo ""
echo "=== Deploying AvaRisk ==="
RISK=$(forge create src/AvaRisk.sol:AvaRisk \
  --private-key $PRIVATE_KEY \
  --rpc-url $MAINNET_RPC \
  --constructor-args $ORACLE_ADDRESS \
  --broadcast 2>&1)
RISK_ADDR=$(echo "$RISK" | grep -oP 'Deployed to: \K0x[0-9a-fA-F]+')
echo "✅ AvaRisk: $RISK_ADDR"

echo ""
echo "=== Deploying AvaEvidence ==="
EVID=$(forge create src/AvaEvidence.sol:AvaEvidence \
  --private-key $PRIVATE_KEY \
  --rpc-url $MAINNET_RPC \
  --constructor-args $ORACLE_ADDRESS \
  --broadcast 2>&1)
EVID_ADDR=$(echo "$EVID" | grep -oP 'Deployed to: \K0x[0-9a-fA-F]+')
echo "✅ AvaEvidence: $EVID_ADDR"

echo ""
echo "=== Deploying SubnetGuard ==="
GUARD=$(forge create src/SubnetGuard.sol:SubnetGuard \
  --private-key $PRIVATE_KEY \
  --rpc-url $MAINNET_RPC \
  --constructor-args $ORACLE_ADDRESS \
  --broadcast 2>&1)
GUARD_ADDR=$(echo "$GUARD" | grep -oP 'Deployed to: \K0x[0-9a-fA-F]+')
echo "✅ SubnetGuard: $GUARD_ADDR"

echo ""
echo "═══════════════════════════════════════════════════════"
echo " 🏔️  ALL CONTRACTS DEPLOYED ON AVALANCHE FUJI TESTNET"
echo "═══════════════════════════════════════════════════════"
echo "  AvaRisk:      $RISK_ADDR"
echo "  AvaEvidence:  $EVID_ADDR"
echo "  SubnetGuard:  $GUARD_ADDR"
echo ""
echo "Explorer:"
echo "  https://snowtrace.io/address/$RISK_ADDR"
echo "  https://snowtrace.io/address/$EVID_ADDR"
echo "  https://snowtrace.io/address/$GUARD_ADDR"

# Save addresses
cat > /root/avalanche/deployed-mainnet.env << EOF
# Deployed: $(date -u +"%Y-%m-%d %H:%M:%S UTC")
AVARISK_ADDRESS=$RISK_ADDR
AVAEVIDENCE_ADDRESS=$EVID_ADDR
SUBNETGUARD_ADDRESS=$GUARD_ADDR
CHAIN_ID=43114
EXPLORER=https://snowtrace.io
EOF
echo ""
echo "Addresses saved to /root/avalanche/deployed-mainnet.env"
