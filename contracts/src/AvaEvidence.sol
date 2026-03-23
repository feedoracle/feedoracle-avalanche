// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/**
 * @title AvaEvidence — On-Chain Evidence Anchor for Avalanche
 * @notice Anchors SHA-256 hashes of FeedOracle compliance evidence on Avalanche C-Chain.
 *         Any party can verify evidence integrity without FeedOracle involvement.
 * @dev Batch anchoring via Merkle roots for cost efficiency.
 *      "Not just data. Verifiable, on-chain evidence — now on Avalanche."
 */
contract AvaEvidence {
    // ── Types ──
    struct Anchor {
        bytes32 evidenceHash;    // SHA-256 hash of the evidence payload
        bytes32 merkleRoot;      // Merkle root if batch-anchored (0x0 for single)
        uint64 anchoredAt;       // Block timestamp when anchored
        uint32 blockNumber;      // Block number for precise timing
        string requestId;        // FeedOracle request ID (fo-xxxx)
        string evidenceType;     // "mica", "dora", "rwa", "macro", "bundle"
    }

    // ── State ──
    address public owner;
    address public oracle;
    
    mapping(bytes32 => Anchor) public anchors;           // hash → anchor
    mapping(string => bytes32) public requestToHash;     // request_id → hash
    bytes32[] public anchorHistory;                       // chronological list
    uint256 public totalAnchors;

    // Merkle batch tracking
    mapping(bytes32 => bytes32[]) public batchLeaves;    // merkleRoot → leaf hashes

    // ── Events ──
    event EvidenceAnchored(bytes32 indexed evidenceHash, string requestId, string evidenceType, uint64 anchoredAt);
    event BatchAnchored(bytes32 indexed merkleRoot, uint256 leafCount, uint64 anchoredAt);

    modifier onlyOracle() {
        require(msg.sender == oracle || msg.sender == owner, "AvaEvidence: not oracle");
        _;
    }
    modifier onlyOwner() {
        require(msg.sender == owner, "AvaEvidence: not owner");
        _;
    }

    constructor(address _oracle) {
        owner = msg.sender;
        oracle = _oracle;
    }

    // ── Anchor single evidence hash ──
    function anchorEvidence(
        bytes32 evidenceHash,
        string calldata requestId,
        string calldata evidenceType
    ) external onlyOracle {
        require(anchors[evidenceHash].anchoredAt == 0, "AvaEvidence: already anchored");

        anchors[evidenceHash] = Anchor({
            evidenceHash: evidenceHash,
            merkleRoot: bytes32(0),
            anchoredAt: uint64(block.timestamp),
            blockNumber: uint32(block.number),
            requestId: requestId,
            evidenceType: evidenceType
        });
        requestToHash[requestId] = evidenceHash;
        anchorHistory.push(evidenceHash);
        totalAnchors++;

        emit EvidenceAnchored(evidenceHash, requestId, evidenceType, uint64(block.timestamp));
    }

    // ── Batch anchor via Merkle root (cost-efficient) ──
    function anchorBatch(
        bytes32 merkleRoot,
        bytes32[] calldata leafHashes,
        string calldata batchId
    ) external onlyOracle {
        require(anchors[merkleRoot].anchoredAt == 0, "AvaEvidence: batch already anchored");

        anchors[merkleRoot] = Anchor({
            evidenceHash: merkleRoot,
            merkleRoot: merkleRoot,
            anchoredAt: uint64(block.timestamp),
            blockNumber: uint32(block.number),
            requestId: batchId,
            evidenceType: "batch"
        });
        
        for (uint i = 0; i < leafHashes.length; i++) {
            batchLeaves[merkleRoot].push(leafHashes[i]);
        }
        
        anchorHistory.push(merkleRoot);
        totalAnchors++;

        emit BatchAnchored(merkleRoot, leafHashes.length, uint64(block.timestamp));
    }

    // ── Verify: Does this evidence hash exist on-chain? ──
    function verifyEvidence(bytes32 evidenceHash) external view returns (bool exists, uint64 anchoredAt) {
        Anchor memory a = anchors[evidenceHash];
        return (a.anchoredAt > 0, a.anchoredAt);
    }

    // ── Verify by FeedOracle request ID ──
    function verifyByRequestId(string calldata requestId) external view returns (bool exists, bytes32 evidenceHash, uint64 anchoredAt) {
        bytes32 h = requestToHash[requestId];
        if (h == bytes32(0)) return (false, bytes32(0), 0);
        Anchor memory a = anchors[h];
        return (true, h, a.anchoredAt);
    }

    // ── Get full anchor details ──
    function getAnchor(bytes32 evidenceHash) external view returns (Anchor memory) {
        return anchors[evidenceHash];
    }

    // ── Get recent anchors ──
    function getRecentAnchors(uint256 count) external view returns (bytes32[] memory) {
        uint256 len = anchorHistory.length;
        if (count > len) count = len;
        bytes32[] memory recent = new bytes32[](count);
        for (uint i = 0; i < count; i++) {
            recent[i] = anchorHistory[len - count + i];
        }
        return recent;
    }

    // ── Admin ──
    function setOracle(address _oracle) external onlyOwner {
        oracle = _oracle;
    }
    function transferOwnership(address newOwner) external onlyOwner {
        owner = newOwner;
    }
}
