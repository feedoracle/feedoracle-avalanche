// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/**
 * @title AvaRisk — Institutional Risk Oracle for Avalanche
 * @notice PASS/WARN/BLOCK compliance status for any token on Avalanche.
 * @dev "Chainlink tells you the price. AvaRisk tells you if a bank can touch it."
 */
contract AvaRisk {
    enum Status { UNKNOWN, PASS, WARN, BLOCK }

    struct Assessment {
        Status status;
        uint8 riskScore;          // 0-100
        uint8 micaCompliance;     // 0-100
        uint8 reserveQuality;     // 0-100
        bool sanctioned;
        bool pegStable;
        bool emiLicensed;
        uint64 updatedAt;
        bytes32 evidenceHash;
    }

    address public owner;
    address public oracle;
    mapping(address => Assessment) public assessments;

    event Updated(address indexed token, Status status, uint8 riskScore, bytes32 evidenceHash);
    event OracleSet(address indexed newOracle);

    modifier onlyOracle() { require(msg.sender == oracle || msg.sender == owner, "!oracle"); _; }
    modifier onlyOwner() { require(msg.sender == owner, "!owner"); _; }

    constructor(address _oracle) { owner = msg.sender; oracle = _oracle; }

    function update(
        address token,
        uint8 status,
        uint8 riskScore,
        uint8 micaCompliance,
        uint8 reserveQuality,
        bool sanctioned,
        bool pegStable,
        bool emiLicensed,
        bytes32 evidenceHash
    ) external onlyOracle {
        assessments[token] = Assessment({
            status: Status(status),
            riskScore: riskScore,
            micaCompliance: micaCompliance,
            reserveQuality: reserveQuality,
            sanctioned: sanctioned,
            pegStable: pegStable,
            emiLicensed: emiLicensed,
            updatedAt: uint64(block.timestamp),
            evidenceHash: evidenceHash
        });
        emit Updated(token, Status(status), riskScore, evidenceHash);
    }

    function riskStatus(address token) external view returns (Status) { return assessments[token].status; }
    function isCompliant(address token) external view returns (bool) { return assessments[token].status == Status.PASS; }
    function getAssessment(address token) external view returns (Assessment memory) { return assessments[token]; }
    function isFresh(address token, uint256 maxAge) external view returns (bool) { return block.timestamp - assessments[token].updatedAt <= maxAge; }

    function batchStatus(address[] calldata tokens) external view returns (Status[] memory r) {
        r = new Status[](tokens.length);
        for (uint i = 0; i < tokens.length; i++) r[i] = assessments[tokens[i]].status;
    }

    function setOracle(address o) external onlyOwner { oracle = o; emit OracleSet(o); }
    function transferOwnership(address o) external onlyOwner { owner = o; }
}
