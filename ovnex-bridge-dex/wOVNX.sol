// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title wOVNX — Wrapped OVNEX
 * @notice ERC-20 / BEP-20 token representing OVNX on EVM chains (BSC, Polygon, Ethereum).
 *
 * Minting and burning is restricted to the designated bridge contract address.
 * The bridge operator locks native OVNX on the OVNEX L1 chain and mints wOVNX
 * on the EVM chain at a 1:1 ratio (8 decimal adjustment: 1 OVNX = 1e8 atomic
 * units on L1 ↔ 1 wOVNX = 1e18 wei on EVM).
 *
 * Deployment:
 *   BSC Mainnet  : deploy with bridgeAddress = BSC bridge hot-wallet
 *   Polygon      : deploy with bridgeAddress = Polygon bridge hot-wallet
 *
 * @dev Inherits OpenZeppelin ERC20 + ERC20Burnable + Ownable2Step + Pausable.
 *      The owner (multisig) can pause all transfers in an emergency.
 *      The bridge address is rotatable by the owner.
 */

// --- Minimal inline OpenZeppelin interfaces (no npm required for audit readability) ---

interface IERC20 {
    function totalSupply() external view returns (uint256);
    function balanceOf(address account) external view returns (uint256);
    function transfer(address to, uint256 amount) external returns (bool);
    function allowance(address owner, address spender) external view returns (uint256);
    function approve(address spender, uint256 amount) external returns (bool);
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
    event Transfer(address indexed from, address indexed to, uint256 value);
    event Approval(address indexed owner, address indexed spender, uint256 value);
}

contract wOVNX is IERC20 {

    // ─────────────────────────────────────────────
    //  Metadata
    // ─────────────────────────────────────────────
    string  public constant name     = "Wrapped OVNEX";
    string  public constant symbol   = "wOVNX";
    uint8   public constant decimals = 18;

    /// @notice Maximum supply mirrors OVNEX L1: 100 million OVNX (all 18-decimal wei).
    uint256 public constant MAX_SUPPLY = 100_000_000 * 1e18;

    // ─────────────────────────────────────────────
    //  State
    // ─────────────────────────────────────────────
    uint256 private _totalSupply;
    mapping(address => uint256)                     private _balances;
    mapping(address => mapping(address => uint256)) private _allowances;

    address public owner;
    address public pendingOwner;
    address public bridge;          // only address allowed to mint / burn
    bool    public paused;

    // ─────────────────────────────────────────────
    //  Events
    // ─────────────────────────────────────────────
    event OwnershipTransferStarted(address indexed previousOwner, address indexed newOwner);
    event OwnershipTransferred(address indexed previousOwner, address indexed newOwner);
    event BridgeUpdated(address indexed oldBridge, address indexed newBridge);
    event Mint(address indexed to, uint256 amount);
    event Burn(address indexed from, uint256 amount);
    event Paused(address account);
    event Unpaused(address account);

    // ─────────────────────────────────────────────
    //  Modifiers
    // ─────────────────────────────────────────────
    modifier onlyOwner() {
        require(msg.sender == owner, "wOVNX: not owner");
        _;
    }

    modifier onlyBridge() {
        require(msg.sender == bridge, "wOVNX: caller is not bridge");
        _;
    }

    modifier whenNotPaused() {
        require(!paused, "wOVNX: token transfers paused");
        _;
    }

    // ─────────────────────────────────────────────
    //  Constructor
    // ─────────────────────────────────────────────
    /**
     * @param _bridge  Address of the bridge hot-wallet / bridge contract.
     *                 Set to deployer initially; rotate after bridge is deployed.
     */
    constructor(address _bridge) {
        require(_bridge != address(0), "wOVNX: zero bridge address");
        owner  = msg.sender;
        bridge = _bridge;
        emit OwnershipTransferred(address(0), msg.sender);
        emit BridgeUpdated(address(0), _bridge);
    }

    // ─────────────────────────────────────────────
    //  ERC-20 Core
    // ─────────────────────────────────────────────
    function totalSupply() external view override returns (uint256) {
        return _totalSupply;
    }

    function balanceOf(address account) external view override returns (uint256) {
        return _balances[account];
    }

    function allowance(address _owner, address spender) external view override returns (uint256) {
        return _allowances[_owner][spender];
    }

    function approve(address spender, uint256 amount) external override whenNotPaused returns (bool) {
        _approve(msg.sender, spender, amount);
        return true;
    }

    function transfer(address to, uint256 amount) external override whenNotPaused returns (bool) {
        _transfer(msg.sender, to, amount);
        return true;
    }

    function transferFrom(address from, address to, uint256 amount) external override whenNotPaused returns (bool) {
        uint256 currentAllowance = _allowances[from][msg.sender];
        require(currentAllowance >= amount, "wOVNX: insufficient allowance");
        unchecked { _allowances[from][msg.sender] = currentAllowance - amount; }
        _transfer(from, to, amount);
        return true;
    }

    // ─────────────────────────────────────────────
    //  Bridge: Mint / Burn
    // ─────────────────────────────────────────────
    /**
     * @notice Mint wOVNX to `to`. Called by bridge when OVNX is locked on L1.
     * @param to     Recipient EVM address.
     * @param amount Amount in wei (18 decimals).
     */
    function mint(address to, uint256 amount) external onlyBridge whenNotPaused {
        require(to != address(0), "wOVNX: mint to zero address");
        require(_totalSupply + amount <= MAX_SUPPLY, "wOVNX: exceeds max supply");
        _totalSupply          += amount;
        _balances[to]         += amount;
        emit Transfer(address(0), to, amount);
        emit Mint(to, amount);
    }

    /**
     * @notice Burn wOVNX from `from`. Called by bridge when user bridges back to L1.
     * @param from   Owner of wOVNX to burn.
     * @param amount Amount in wei (18 decimals).
     */
    function burn(address from, uint256 amount) external onlyBridge whenNotPaused {
        require(_balances[from] >= amount, "wOVNX: burn amount exceeds balance");
        unchecked {
            _balances[from] -= amount;
            _totalSupply    -= amount;
        }
        emit Transfer(from, address(0), amount);
        emit Burn(from, amount);
    }

    /**
     * @notice Self-burn: any holder can burn their own wOVNX (e.g. for L1 withdrawal).
     */
    function burnSelf(uint256 amount) external whenNotPaused {
        require(_balances[msg.sender] >= amount, "wOVNX: burn exceeds balance");
        unchecked {
            _balances[msg.sender] -= amount;
            _totalSupply          -= amount;
        }
        emit Transfer(msg.sender, address(0), amount);
        emit Burn(msg.sender, amount);
    }

    // ─────────────────────────────────────────────
    //  Admin: Bridge rotation
    // ─────────────────────────────────────────────
    function setBridge(address newBridge) external onlyOwner {
        require(newBridge != address(0), "wOVNX: zero bridge address");
        emit BridgeUpdated(bridge, newBridge);
        bridge = newBridge;
    }

    // ─────────────────────────────────────────────
    //  Admin: Emergency pause
    // ─────────────────────────────────────────────
    function pause() external onlyOwner {
        paused = true;
        emit Paused(msg.sender);
    }

    function unpause() external onlyOwner {
        paused = false;
        emit Unpaused(msg.sender);
    }

    // ─────────────────────────────────────────────
    //  Admin: Ownership (2-step)
    // ─────────────────────────────────────────────
    function transferOwnership(address newOwner) external onlyOwner {
        require(newOwner != address(0), "wOVNX: zero address");
        pendingOwner = newOwner;
        emit OwnershipTransferStarted(owner, newOwner);
    }

    function acceptOwnership() external {
        require(msg.sender == pendingOwner, "wOVNX: not pending owner");
        emit OwnershipTransferred(owner, pendingOwner);
        owner        = pendingOwner;
        pendingOwner = address(0);
    }

    // ─────────────────────────────────────────────
    //  Internal helpers
    // ─────────────────────────────────────────────
    function _transfer(address from, address to, uint256 amount) internal {
        require(from != address(0), "wOVNX: transfer from zero");
        require(to   != address(0), "wOVNX: transfer to zero");
        require(_balances[from] >= amount, "wOVNX: insufficient balance");
        unchecked {
            _balances[from] -= amount;
            _balances[to]   += amount;
        }
        emit Transfer(from, to, amount);
    }

    function _approve(address _owner, address spender, uint256 amount) internal {
        require(_owner   != address(0), "wOVNX: approve from zero");
        require(spender  != address(0), "wOVNX: approve to zero");
        _allowances[_owner][spender] = amount;
        emit Approval(_owner, spender, amount);
    }
}
