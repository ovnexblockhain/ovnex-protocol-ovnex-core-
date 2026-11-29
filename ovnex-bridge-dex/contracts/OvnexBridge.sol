// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title OvnexBridge
 * @notice Bi-directional bridge: Native OVNX <-> wOVNX (EVM).
 *
 * Flow EVM -> Native:
 *   User calls bridgeToNative(amount, nativeAddr)
 *   → wOVNX burned, BridgeOutbound event emitted
 *   → Off-chain relayer (bridge_relayer.py) sends native OVNX to nativeAddr
 *
 * Flow Native -> EVM:
 *   User sends native OVNX to relayer's native deposit address
 *   → Relayer calls bridgeToEVM(to, amount, nativeTxHash) on this contract
 *   → wOVNX minted to `to`
 */

import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/security/ReentrancyGuard.sol";
import "@openzeppelin/contracts/security/Pausable.sol";
import "./wOVNX.sol";

contract OvnexBridge is AccessControl, ReentrancyGuard, Pausable {

    bytes32 public constant RELAYER_ROLE = keccak256("RELAYER_ROLE");
    bytes32 public constant ADMIN_ROLE   = keccak256("ADMIN_ROLE");

    wOVNX public immutable token;

    uint256 public minBridgeAmount = 1 * 10**8;   // 1 OVNX minimum
    uint256 public maxBridgeAmount = 1_000_000 * 10**8; // 1M OVNX max per tx
    uint256 public bridgeFeeRate   = 1;             // 0.1% (fee = amount * 1 / 1000)

    mapping(bytes32 => bool) public processedNativeTx; // prevent double-mint

    event BridgeOutbound(address indexed from, uint256 amount, string nativeRecipient, uint256 fee);
    event BridgeInbound(address indexed to, uint256 amount, bytes32 indexed nativeTxHash);
    event FeeUpdated(uint256 newRate);
    event LimitsUpdated(uint256 min, uint256 max);

    constructor(address _token, address admin) {
        token = wOVNX(_token);
        _grantRole(DEFAULT_ADMIN_ROLE, admin);
        _grantRole(ADMIN_ROLE,  admin);
        _grantRole(RELAYER_ROLE, admin);
    }

    // ── EVM -> Native ──────────────────────────────────────────────────────────

    /**
     * @notice Burn wOVNX and request native OVNX on the OVNEX chain.
     * @param amount        Amount in 10^-8 wOVNX.
     * @param nativeAddr    Recipient OVNEX address (starts with W).
     */
    function bridgeToNative(uint256 amount, string calldata nativeAddr)
        external nonReentrant whenNotPaused
    {
        require(amount >= minBridgeAmount, "Bridge: below minimum");
        require(amount <= maxBridgeAmount, "Bridge: above maximum");
        require(bytes(nativeAddr).length >= 90, "Bridge: invalid native address");

        uint256 fee    = (amount * bridgeFeeRate) / 1000;
        uint256 netAmt = amount - fee;

        token.burnForNative(amount, nativeAddr);
        emit BridgeOutbound(msg.sender, netAmt, nativeAddr, fee);
    }

    // ── Native -> EVM (relayer only) ───────────────────────────────────────────

    /**
     * @notice Called by relayer after detecting native OVNX deposit.
     * @param to            EVM recipient address.
     * @param amount        Gross amount received (fee deducted off-chain).
     * @param nativeTxHash  OVNEX chain TX hash (prevents double-minting).
     */
    function bridgeToEVM(address to, uint256 amount, bytes32 nativeTxHash)
        external onlyRole(RELAYER_ROLE) nonReentrant whenNotPaused
    {
        require(!processedNativeTx[nativeTxHash], "Bridge: tx already processed");
        require(to != address(0), "Bridge: zero address");
        processedNativeTx[nativeTxHash] = true;
        token.mint(to, amount, nativeTxHash);
        emit BridgeInbound(to, amount, nativeTxHash);
    }

    // ── Admin ──────────────────────────────────────────────────────────────────

    function setFeeRate(uint256 rate) external onlyRole(ADMIN_ROLE) {
        require(rate <= 50, "Bridge: max fee 5%");
        bridgeFeeRate = rate;
        emit FeeUpdated(rate);
    }

    function setLimits(uint256 min_, uint256 max_) external onlyRole(ADMIN_ROLE) {
        minBridgeAmount = min_; maxBridgeAmount = max_;
        emit LimitsUpdated(min_, max_);
    }

    function addRelayer(address relayer)    external onlyRole(ADMIN_ROLE) { _grantRole(RELAYER_ROLE, relayer); }
    function removeRelayer(address relayer) external onlyRole(ADMIN_ROLE) { _revokeRole(RELAYER_ROLE, relayer); }

    function pause()   external onlyRole(ADMIN_ROLE) { _pause(); }
    function unpause() external onlyRole(ADMIN_ROLE) { _unpause(); }
}
