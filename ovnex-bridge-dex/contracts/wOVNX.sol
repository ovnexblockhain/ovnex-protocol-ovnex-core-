// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title wOVNX — Wrapped OVNEX
 * @notice ERC-20 / BEP-20 representation of native OVNEX (OVNX).
 *         Minted by the OvnexBridge when native OVNX is locked on the OVNEX chain.
 *         Burned by the OvnexBridge when wOVNX is redeemed for native OVNX.
 *
 *  Max Supply:   100,000,000 wOVNX  (mirrors native OVNEX max supply)
 *  Decimals:     8  (mirrors native OVNEX 10^8 atomic)
 */

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import "@openzeppelin/contracts/token/ERC20/extensions/ERC20Burnable.sol";
import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/security/Pausable.sol";

contract wOVNX is ERC20, ERC20Burnable, AccessControl, Pausable {

    bytes32 public constant MINTER_ROLE  = keccak256("MINTER_ROLE");
    bytes32 public constant PAUSER_ROLE  = keccak256("PAUSER_ROLE");

    uint256 public constant MAX_SUPPLY   = 100_000_000 * 10**8; // 100M with 8 decimals

    // Events
    event Minted(address indexed to, uint256 amount, bytes32 indexed nativeTxHash);
    event Burned(address indexed from, uint256 amount, string nativeRecipient);

    constructor(address admin) ERC20("Wrapped OVNEX", "wOVNX") {
        _grantRole(DEFAULT_ADMIN_ROLE, admin);
        _grantRole(MINTER_ROLE,  admin);
        _grantRole(PAUSER_ROLE,  admin);
    }

    /// @dev 8 decimals to match native OVNEX
    function decimals() public pure override returns (uint8) { return 8; }

    /**
     * @notice Mint wOVNX when native OVNX is bridged in.
     *         Only callable by MINTER_ROLE (OvnexBridge contract / relayer).
     * @param to            Recipient EVM address.
     * @param amount        Amount in smallest unit (1 OVNX = 10^8).
     * @param nativeTxHash  Native OVNEX chain TX hash (for audit trail).
     */
    function mint(address to, uint256 amount, bytes32 nativeTxHash)
        external onlyRole(MINTER_ROLE) whenNotPaused
    {
        require(totalSupply() + amount <= MAX_SUPPLY, "wOVNX: max supply exceeded");
        _mint(to, amount);
        emit Minted(to, amount, nativeTxHash);
    }

    /**
     * @notice Burn wOVNX when user wants to redeem native OVNX.
     *         The relayer watches BurnForNative events and sends native OVNX.
     * @param amount          Amount to burn (in 10^-8 wOVNX).
     * @param nativeRecipient OVNEX chain wallet address (W...).
     */
    function burnForNative(uint256 amount, string calldata nativeRecipient)
        external whenNotPaused
    {
        require(bytes(nativeRecipient).length >= 90, "wOVNX: invalid native address");
        _burn(msg.sender, amount);
        emit Burned(msg.sender, amount, nativeRecipient);
    }

    function pause()   external onlyRole(PAUSER_ROLE) { _pause(); }
    function unpause() external onlyRole(PAUSER_ROLE) { _unpause(); }

    function _beforeTokenTransfer(address from, address to, uint256 amount)
        internal override whenNotPaused
    { super._beforeTokenTransfer(from, to, amount); }
}
