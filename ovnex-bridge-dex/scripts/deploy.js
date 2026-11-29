/**
 * deploy.js — Deploy wOVNX, OvnexBridge and OvnexPresale to BSC/ETH
 * Usage: npx hardhat run scripts/deploy.js --network bsc_testnet
 */
const { ethers } = require("hardhat");

async function main() {
  const [deployer] = await ethers.getSigners();
  console.log("Deploying with:", deployer.address);
  console.log("Balance:", ethers.formatEther(await ethers.provider.getBalance(deployer.address)), "BNB");

  // 1. wOVNX token
  console.log("\n1. Deploying wOVNX...");
  const wOVNX = await ethers.deployContract("wOVNX", [deployer.address]);
  await wOVNX.waitForDeployment();
  console.log("   wOVNX deployed to:", await wOVNX.getAddress());

  // 2. OvnexBridge
  console.log("\n2. Deploying OvnexBridge...");
  const bridge = await ethers.deployContract("OvnexBridge", [
    await wOVNX.getAddress(),
    deployer.address
  ]);
  await bridge.waitForDeployment();
  console.log("   OvnexBridge deployed to:", await bridge.getAddress());

  // Grant MINTER_ROLE to bridge
  const MINTER_ROLE = await wOVNX.MINTER_ROLE();
  await (await wOVNX.grantRole(MINTER_ROLE, await bridge.getAddress())).wait();
  console.log("   MINTER_ROLE granted to bridge.");

  // 3. OvnexPresale — USDT address on BSC mainnet: 0x55d398326f99059fF775485246999027B3197955
  const USDT_BSC = process.env.USDT_ADDRESS || "0x55d398326f99059fF775485246999027B3197955";
  console.log("\n3. Deploying OvnexPresale...");
  const presale = await ethers.deployContract("OvnexPresale", [
    await wOVNX.getAddress(),
    USDT_BSC,
    18,                    // USDT decimals (18 on BSC)
    deployer.address
  ]);
  await presale.waitForDeployment();
  console.log("   OvnexPresale deployed to:", await presale.getAddress());

  // Grant MINTER_ROLE to presale
  await (await wOVNX.grantRole(MINTER_ROLE, await presale.getAddress())).wait();
  console.log("   MINTER_ROLE granted to presale.");

  console.log("\n=== DEPLOYMENT SUMMARY ===");
  console.log(`wOVNX:        ${await wOVNX.getAddress()}`);
  console.log(`OvnexBridge:  ${await bridge.getAddress()}`);
  console.log(`OvnexPresale: ${await presale.getAddress()}`);
  console.log("\nAdd these to your .env and bridge_relayer.py BRIDGE_CONTRACT variable.");
}

main().catch(err => { console.error(err); process.exitCode = 1; });
