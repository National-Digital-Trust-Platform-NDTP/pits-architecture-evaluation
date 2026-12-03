// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

/// @title PitsRegistry (AC-02 prototype)
/// @notice Registry of SHA-256 document hashes. Only authorised registrars may register.
/// @dev documentHash is the raw 32-byte SHA-256 digest of the document bytes (not the hex string).
///      No upgrade, revoke or ownership transfer: out of scope for the minimal comparison.
contract PitsRegistry {
    address public owner;
    mapping(address => bool) public registrars;
    /// @notice Block number of the registration; 0 means "not registered".
    mapping(bytes32 => uint256) public registeredAtBlock;

    event Registered(bytes32 indexed documentHash, address indexed registrar, bytes32 issuerRef);
    event RegistrarSet(address indexed account, bool allowed);

    error NotOwner();
    error NotRegistrar();
    error AlreadyRegistered();
    error EmptyHash();

    constructor() {
        owner = msg.sender;
    }

    function setRegistrar(address account, bool allowed) external {
        if (msg.sender != owner) revert NotOwner();
        registrars[account] = allowed;
        emit RegistrarSet(account, allowed);
    }

    /// @param documentHash SHA-256 digest of the document bytes
    /// @param issuerRef pseudonymous 32-byte reference to the publishing institution (no personal data)
    function register(bytes32 documentHash, bytes32 issuerRef) external {
        if (!registrars[msg.sender]) revert NotRegistrar();
        if (documentHash == bytes32(0)) revert EmptyHash();
        if (registeredAtBlock[documentHash] != 0) revert AlreadyRegistered();
        registeredAtBlock[documentHash] = block.number;
        emit Registered(documentHash, msg.sender, issuerRef);
    }
}
