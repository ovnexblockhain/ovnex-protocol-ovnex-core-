// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title OvnexPresale
 * @notice On-chain presale: users send USDT/BNB and receive wOVNX immediately.
 *
 * Tier structure (mirrors presale.html):
 *   Tier 1: 0 – 1,000,000 OVNX sold  → $0.015/OVNX (66.67 OVNX per USDT)
 *   Tier 2: 1,000,001 – 2,000,000     → $0.025/OVNX (40 OVNX per USDT)
 *   Tier 3: 2,000,001 – 3,000,000     → $0.050/OVNX (20 OVNX per USDT)
 *
 * Accepted payment: USDT (BEP-20/ERC-20) or BNB/ETH native coin.
 */

import "@openzeppelin/contracts/access/Ownable.sol";
import "@openzeppelin/contracts/security/ReentrancyGuard.sol";
import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import "./wOVNX.sol";

contract OvnexPresale is Ownable, ReentrancyGuard {
    using SafeERC20 for IERC20;

    wOVNX   public immutable ovnx;
    IERC20  public immutable usdt;

    // Presale totals (in 10^-8 OVNX units)
    uint256 public constant TIER1_END   = 1_000_000  * 10**8;
    uint256 public constant TIER2_END   = 2_000_000  * 10**8;
    uint256 public constant TOTAL_CAP   = 3_000_000  * 10**8;

    // Prices: OVNX per USDT (USDT has 18 decimals on ETH, 6 on BSC — set at deploy)
    // We store rate as OVNX_per_1_USDT_in_8_decimals
    uint256 public constant TIER1_RATE  = 6667;  // 66.67 OVNX per USDT (8dec: 66_67000000)
    uint256 public constant TIER2_RATE  = 4000;  // 40 OVNX per USDT
    uint256 public constant TIER3_RATE  = 2000;  // 20 OVNX per USDT

    uint256 public usdtDecimals;      // 6 for BSC, 18 for ETH
    uint256 public sold;              // total OVNX sold (atomic)
    bool    public active = true;

    uint256 public minUSDT;  // minimum buy in USDT atomic
    uint256 public maxUSDT;  // maximum buy in USDT atomic

    // BNB price in USDT (set by oracle/admin, 8 decimals, e.g. 630_00000000 = $630)
    uint256 public bnbPriceUSD = 630_00000000;

    mapping(address => uint256) public purchased; // buyer -> OVNX bought

    event Purchased(address indexed buyer, uint256 usdtAmount, uint256 ovnxAmount, uint8 tier);
    event PurchasedBNB(address indexed buyer, uint256 bnbAmount, uint256 ovnxAmount);
    event Withdrawn(address indexed to, uint256 amount);

    constructor(address _ovnx, address _usdt, uint256 _usdtDecimals, address _owner) Ownable(_owner) {
        ovnx        = wOVNX(_ovnx);
        usdt        = IERC20(_usdt);
        usdtDecimals = _usdtDecimals;
        // min 50 USDT, max 5000 USDT
        minUSDT = 50  * 10**_usdtDecimals;
        maxUSDT = 5000 * 10**_usdtDecimals;
    }

    // ── Buy with USDT ──────────────────────────────────────────────────────────
    function buyWithUSDT(uint256 usdtAmount) external nonReentrant {
        require(active, "Presale: not active");
        require(usdtAmount >= minUSDT, "Presale: below minimum");
        require(usdtAmount <= maxUSDT, "Presale: above maximum");
        require(sold < TOTAL_CAP, "Presale: sold out");

        uint256 ovnxAmount = _calcOVNX(usdtAmount);
        require(sold + ovnxAmount <= TOTAL_CAP, "Presale: would exceed cap");

        uint8 tier = _tier();
        usdt.safeTransferFrom(msg.sender, address(this), usdtAmount);

        sold += ovnxAmount;
        purchased[msg.sender] += ovnxAmount;
        ovnx.mint(msg.sender, ovnxAmount, bytes32(0));
        emit Purchased(msg.sender, usdtAmount, ovnxAmount, tier);
    }

    // ── Buy with BNB/ETH ───────────────────────────────────────────────────────
    receive() external payable {
        require(active, "Presale: not active");
        require(msg.value > 0, "Presale: zero value");
        require(sold < TOTAL_CAP, "Presale: sold out");

        // Convert BNB to USDT equivalent (8-decimal BNB price)
        uint256 usdtEquiv = (msg.value * bnbPriceUSD) / (10**8) * 10**usdtDecimals / 10**18;
        uint256 ovnxAmount = _calcOVNX(usdtEquiv);
        require(sold + ovnxAmount <= TOTAL_CAP, "Presale: would exceed cap");

        sold += ovnxAmount;
        purchased[msg.sender] += ovnxAmount;
        ovnx.mint(msg.sender, ovnxAmount, bytes32(0));
        emit PurchasedBNB(msg.sender, msg.value, ovnxAmount);
    }

    // ── Helpers ────────────────────────────────────────────────────────────────
    function _tier() internal view returns (uint8) {
        if (sold < TIER1_END) return 1;
        if (sold < TIER2_END) return 2;
        return 3;
    }

    function _rateFor(uint256 soldSoFar) internal pure returns (uint256) {
        if (soldSoFar < TIER1_END) return TIER1_RATE;
        if (soldSoFar < TIER2_END) return TIER2_RATE;
        return TIER3_RATE;
    }

    function _calcOVNX(uint256 usdtAtomicAmount) internal view returns (uint256) {
        // rate = OVNX units per USDT unit (both in their respective base units)
        // 1 USDT (atomic) → rate * 10^8 / 10^usdtDecimals / 100  OVNX atomic
        uint256 rate = _rateFor(sold);
        return (usdtAtomicAmount * rate * 10**8) / (100 * 10**usdtDecimals);
    }

    function currentTier() external view returns (uint8) { return _tier(); }
    function remainingCap() external view returns (uint256) { return TOTAL_CAP - sold; }

    // ── Admin ──────────────────────────────────────────────────────────────────
    function setActive(bool _active) external onlyOwner { active = _active; }
    function setBNBPrice(uint256 price) external onlyOwner { bnbPriceUSD = price; }
    function setLimits(uint256 min_, uint256 max_) external onlyOwner { minUSDT = min_; maxUSDT = max_; }

    function withdrawUSDT(address to) external onlyOwner {
        uint256 bal = usdt.balanceOf(address(this));
        usdt.safeTransfer(to, bal);
        emit Withdrawn(to, bal);
    }

    function withdrawBNB(address payable to) external onlyOwner {
        uint256 bal = address(this).balance;
        (bool ok,) = to.call{value: bal}("");
        require(ok, "Presale: BNB transfer failed");
        emit Withdrawn(to, bal);
    }
}
