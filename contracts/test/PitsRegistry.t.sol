// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

import {PitsRegistry} from "../src/PitsRegistry.sol";

interface Vm {
    struct Log {
        bytes32[] topics;
        bytes data;
        address emitter;
    }

    function prank(address caller) external;
    function roll(uint256 newHeight) external;
    function expectRevert(bytes4 revertData) external;
    function expectEmit(bool checkTopic1, bool checkTopic2, bool checkTopic3, bool checkData) external;
    function recordLogs() external;
    function getRecordedLogs() external returns (Log[] memory logs);
    function assume(bool condition) external pure;
}

contract PitsRegistryTest {
    Vm internal constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));

    PitsRegistry internal registry;
    address internal registrar = address(0xA11CE);
    address internal otherRegistrar = address(0xB0B);
    address internal attacker = address(0xBAD);
    bytes32 internal constant ISSUER = keccak256("issuer:test-institution");

    event Registered(bytes32 indexed documentHash, address indexed registrar, bytes32 issuerRef);
    event RegistrarSet(address indexed account, bool allowed);
    event log_named_uint(string key, uint256 val);

    // The test contract deploys the registry, so it is the owner. It is NOT a registrar.
    function setUp() public {
        registry = new PitsRegistry();
        registry.setRegistrar(registrar, true);
    }

    // ---- helpers -------------------------------------------------------------------------------

    function _h(string memory s) internal pure returns (bytes32) {
        return sha256(bytes(s));
    }

    function _ok(bool condition, string memory message) internal pure {
        require(condition, message);
    }

    function _eqUint(uint256 a, uint256 b, string memory message) internal pure {
        require(a == b, message);
    }

    function _eqBytes32(bytes32 a, bytes32 b, string memory message) internal pure {
        require(a == b, message);
    }

    function _eqAddr(address a, address b, string memory message) internal pure {
        require(a == b, message);
    }

    // ---- convention ----------------------------------------------------------------------------

    /// Documents are hashed with SHA-256; this pins the convention to the standard test vector for "abc".
    function test_Sha256PrecompileMatchesKnownVector() public pure {
        _eqBytes32(
            sha256("abc"),
            0xba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad,
            "sha256 vector"
        );
    }

    // ---- authorisation -------------------------------------------------------------------------

    function test_DeployerIsOwner() public view {
        _eqAddr(registry.owner(), address(this), "owner");
    }

    function test_SetRegistrarEmitsEventAndUpdatesState() public {
        vm.expectEmit(true, false, false, true);
        emit RegistrarSet(otherRegistrar, true);
        registry.setRegistrar(otherRegistrar, true);
        _ok(registry.registrars(otherRegistrar), "registrar not set");
    }

    function test_OnlyOwnerCanSetRegistrar() public {
        vm.prank(attacker);
        vm.expectRevert(PitsRegistry.NotOwner.selector);
        registry.setRegistrar(attacker, true);
        _ok(!registry.registrars(attacker), "attacker became registrar");
    }

    function test_UnauthorisedAccountCannotRegister() public {
        bytes32 h = _h("doc-unauthorised");
        vm.prank(attacker);
        vm.expectRevert(PitsRegistry.NotRegistrar.selector);
        registry.register(h, ISSUER);
        _eqUint(registry.registeredAtBlock(h), 0, "hash was stored");
    }

    function test_OwnerIsNotImplicitlyRegistrar() public {
        bytes32 h = _h("doc-owner");
        vm.expectRevert(PitsRegistry.NotRegistrar.selector);
        registry.register(h, ISSUER);
    }

    function test_RemovedRegistrarCannotRegister() public {
        bytes32 h = _h("doc-removed");
        registry.setRegistrar(registrar, false);
        vm.prank(registrar);
        vm.expectRevert(PitsRegistry.NotRegistrar.selector);
        registry.register(h, ISSUER);
    }

    // ---- registration and events ---------------------------------------------------------------

    function test_RegistrarCanRegisterAndStoresBlock() public {
        bytes32 h = _h("doc-1");
        vm.roll(100);
        vm.prank(registrar);
        registry.register(h, ISSUER);
        _eqUint(registry.registeredAtBlock(h), 100, "block number");
    }

    function test_RegisterEmitsIndexedEvent() public {
        bytes32 h = _h("doc-event");
        vm.expectEmit(true, true, false, true);
        emit Registered(h, registrar, ISSUER);
        vm.prank(registrar);
        registry.register(h, ISSUER);
    }

    /// Layout that `eth_getLogs` filtering relies on: topic0 = signature, topic1 = hash, topic2 = registrar.
    function test_EventTopicsAndDataLayout() public {
        bytes32 h = _h("doc-logs");
        vm.recordLogs();
        vm.prank(registrar);
        registry.register(h, ISSUER);
        Vm.Log[] memory logs = vm.getRecordedLogs();

        _eqUint(logs.length, 1, "one log");
        _eqUint(logs[0].topics.length, 3, "three topics");
        _eqBytes32(logs[0].topics[0], keccak256("Registered(bytes32,address,bytes32)"), "topic0");
        _eqBytes32(logs[0].topics[1], h, "topic1 is the document hash");
        _eqBytes32(logs[0].topics[2], bytes32(uint256(uint160(registrar))), "topic2 is the registrar");
        _eqBytes32(abi.decode(logs[0].data, (bytes32)), ISSUER, "data is issuerRef");
        _eqAddr(logs[0].emitter, address(registry), "emitter");
    }

    // ---- duplicates and invalid input ----------------------------------------------------------

    function test_DuplicateRegistrationRevertsAndKeepsFirstRecord() public {
        bytes32 h = _h("doc-dup");
        registry.setRegistrar(otherRegistrar, true);

        vm.roll(10);
        vm.prank(registrar);
        registry.register(h, ISSUER);

        vm.roll(20);
        vm.prank(otherRegistrar);
        vm.expectRevert(PitsRegistry.AlreadyRegistered.selector);
        registry.register(h, ISSUER);

        _eqUint(registry.registeredAtBlock(h), 10, "first record kept");
    }

    function test_ZeroHashIsRejected() public {
        vm.prank(registrar);
        vm.expectRevert(PitsRegistry.EmptyHash.selector);
        registry.register(bytes32(0), ISSUER);
    }

    // ---- retrieval and modification detection --------------------------------------------------

    function test_UnregisteredHashReadsZero() public view {
        _eqUint(registry.registeredAtBlock(_h("never registered")), 0, "unknown hash");
    }

    function test_ModifiedDocumentIsNotRegistered() public {
        bytes32 original = _h("official document v1");
        bytes32 modified = _h("official document v1 ");   // one byte appended
        vm.prank(registrar);
        registry.register(original, ISSUER);
        _ok(registry.registeredAtBlock(original) != 0, "original not registered");
        _eqUint(registry.registeredAtBlock(modified), 0, "modified document must not match");
    }

    // ---- gas -----------------------------------------------------------------------------------

    /// Execution gas of the FIRST registration in a test (cold storage, as in a real transaction).
    /// Not comparable to a receipt's gasUsed: that also includes the 21,000 base cost and calldata cost.
    function test_ExecutionGasOfFirstRegistration() public {
        bytes32 h = _h("gas-doc");
        vm.prank(registrar);
        uint256 before = gasleft();
        registry.register(h, ISSUER);
        uint256 used = before - gasleft();
        emit log_named_uint("register(first) execution gas incl. call overhead", used);
        _ok(used > 0, "gas not measured");
    }

    // ---- fuzz ----------------------------------------------------------------------------------

    function testFuzz_AnyNonZeroHashCanBeRegisteredOnce(bytes32 h, bytes32 ref) public {
        vm.assume(h != bytes32(0));
        vm.prank(registrar);
        registry.register(h, ref);
        _eqUint(registry.registeredAtBlock(h), block.number, "stored block");

        vm.prank(registrar);
        vm.expectRevert(PitsRegistry.AlreadyRegistered.selector);
        registry.register(h, ref);
    }
}
