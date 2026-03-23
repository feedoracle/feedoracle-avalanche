// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "forge-std/Script.sol";
import "../src/AvaRisk.sol";
import "../src/AvaEvidence.sol";
import "../src/SubnetGuard.sol";

contract DeployAll is Script {
    function run() external {
        uint256 deployerPrivateKey = vm.envUint("PRIVATE_KEY");
        address oracle = vm.envAddress("ORACLE_ADDRESS");

        vm.startBroadcast(deployerPrivateKey);

        AvaRisk risk = new AvaRisk(oracle);
        AvaEvidence evidence = new AvaEvidence(oracle);
        SubnetGuard guard = new SubnetGuard(oracle);

        vm.stopBroadcast();

        console.log("AvaRisk deployed:", address(risk));
        console.log("AvaEvidence deployed:", address(evidence));
        console.log("SubnetGuard deployed:", address(guard));
    }
}
