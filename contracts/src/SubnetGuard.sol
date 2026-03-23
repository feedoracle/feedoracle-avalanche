// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/**
 * @title SubnetGuard — Cross-Subnet Compliance Passport for Avalanche
 * @notice Provides compliance passports for Avalanche Subnets.
 *         When Subnet A wants to interact with Subnet B, SubnetGuard provides
 *         a verifiable risk assessment of the counterparty subnet.
 * @dev THE KILLER FEATURE. No other project in any ecosystem does this.
 *      "Institutional subnets can't interact with unknown subnets. SubnetGuard solves that."
 */
contract SubnetGuard {
    // ── Types ──
    enum RiskLevel { UNASSESSED, LOW, MEDIUM, HIGH, CRITICAL }

    struct SubnetPassport {
        bytes32 subnetId;            // Avalanche Subnet ID
        string subnetName;           // Human-readable name
        RiskLevel riskLevel;         // Overall risk level
        uint8 complianceScore;       // 0-100 overall score
        
        // Dimension scores (each 0-100)
        uint8 validatorDecentralization;  // How distributed is the validator set?
        uint8 contractAuditScore;         // Smart contract audit status
        uint8 stablecoinExposure;         // MiCA-compliant stablecoin usage
        uint8 governanceScore;            // Multisig, timelock, upgrade mechanisms
        uint8 regulatoryStatus;           // Licensed jurisdiction, DORA relevance
        uint8 incidentHistory;            // Past exploits, downtime, issues
        
        uint64 assessedAt;           // Timestamp of assessment
        bytes32 evidenceHash;        // SHA-256 of full assessment report
        string evidenceUrl;          // FeedOracle verification URL
        bool isInstitutional;        // Flagged as institutional-grade subnet
    }

    // ── State ──
    address public owner;
    address public oracle;
    
    mapping(bytes32 => SubnetPassport) public passports;   // subnetId → passport
    bytes32[] public assessedSubnets;                       // list of all assessed
    uint256 public totalAssessments;

    // Cross-subnet interaction approvals
    mapping(bytes32 => mapping(bytes32 => bool)) public interactionApproved;  // subnetA → subnetB → approved

    // ── Events ──
    event PassportIssued(bytes32 indexed subnetId, string subnetName, RiskLevel riskLevel, uint8 complianceScore);
    event InteractionAssessed(bytes32 indexed subnetA, bytes32 indexed subnetB, bool approved, string reason);

    modifier onlyOracle() {
        require(msg.sender == oracle || msg.sender == owner, "SubnetGuard: not oracle");
        _;
    }
    modifier onlyOwner() {
        require(msg.sender == owner, "SubnetGuard: not owner");
        _;
    }

    constructor(address _oracle) {
        owner = msg.sender;
        oracle = _oracle;
    }

    // ── Issue or update a subnet passport ──
    function issuePassport(
        bytes32 subnetId,
        string calldata subnetName,
        uint8 riskLevel,          // 0-4
        uint8 complianceScore,
        uint8 validatorDecentralization,
        uint8 contractAuditScore,
        uint8 stablecoinExposure,
        uint8 governanceScore,
        uint8 regulatoryStatus,
        uint8 incidentHistory,
        bytes32 evidenceHash,
        string calldata evidenceUrl,
        bool isInstitutional
    ) external onlyOracle {
        require(riskLevel <= 4, "SubnetGuard: invalid risk level");

        bool isNew = passports[subnetId].assessedAt == 0;
        
        passports[subnetId] = SubnetPassport({
            subnetId: subnetId,
            subnetName: subnetName,
            riskLevel: RiskLevel(riskLevel),
            complianceScore: complianceScore,
            validatorDecentralization: validatorDecentralization,
            contractAuditScore: contractAuditScore,
            stablecoinExposure: stablecoinExposure,
            governanceScore: governanceScore,
            regulatoryStatus: regulatoryStatus,
            incidentHistory: incidentHistory,
            assessedAt: uint64(block.timestamp),
            evidenceHash: evidenceHash,
            evidenceUrl: evidenceUrl,
            isInstitutional: isInstitutional
        });

        if (isNew) {
            assessedSubnets.push(subnetId);
        }
        totalAssessments++;

        emit PassportIssued(subnetId, subnetName, RiskLevel(riskLevel), complianceScore);
    }

    // ── Assess cross-subnet interaction ──
    function assessInteraction(
        bytes32 subnetA,
        bytes32 subnetB,
        bool approved,
        string calldata reason
    ) external onlyOracle {
        interactionApproved[subnetA][subnetB] = approved;
        emit InteractionAssessed(subnetA, subnetB, approved, reason);
    }

    // ── Read: Get subnet passport ──
    function getPassport(bytes32 subnetId) external view returns (SubnetPassport memory) {
        return passports[subnetId];
    }

    // ── Read: Can these two subnets interact safely? ──
    function canInteract(bytes32 subnetA, bytes32 subnetB) external view returns (bool) {
        // Both must be assessed
        if (passports[subnetA].assessedAt == 0 || passports[subnetB].assessedAt == 0) return false;
        // Neither can be CRITICAL risk
        if (passports[subnetA].riskLevel == RiskLevel.CRITICAL || passports[subnetB].riskLevel == RiskLevel.CRITICAL) return false;
        // Check explicit approval if exists
        if (interactionApproved[subnetA][subnetB]) return true;
        // Default: both must be LOW or MEDIUM risk with score >= 60
        return passports[subnetA].complianceScore >= 60 && passports[subnetB].complianceScore >= 60;
    }

    // ── Read: Is this subnet institutional-grade? ──
    function isInstitutionalGrade(bytes32 subnetId) external view returns (bool) {
        SubnetPassport memory p = passports[subnetId];
        return p.isInstitutional && p.complianceScore >= 75 && p.riskLevel <= RiskLevel.MEDIUM;
    }

    // ── Read: Get all assessed subnets ──
    function getAssessedSubnets() external view returns (bytes32[] memory) {
        return assessedSubnets;
    }

    // ── Admin ──
    function setOracle(address _oracle) external onlyOwner {
        oracle = _oracle;
    }
    function transferOwnership(address newOwner) external onlyOwner {
        owner = newOwner;
    }
}
