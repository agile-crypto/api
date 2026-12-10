# Full cross-repository rule catalogue

AC IDs are the catalog IDs. Golden IDs retain their existing meaning; do not create competing R rules.
“Local” means an available check, not a configured CI gate. A named test covers only its scenarios.

## Contracts and generated code

| ID | Rule | Evidence | Enforced |
|---|---|---|---|
| AC-1 | Keep public/provider/storage source owners, wire packages and published import identity distinct. Provider-go does not publish storage; Python bindings are a separate distribution. | `api/proto/messages/key_management.proto`; `citius-server/proto/server/provider/key_management.proto`; `citius-core/proto/store/key.proto`; `citius-python-sdk/pyproject.toml` (`project`) | review |
| AC-2 | Preserve numbers, names, types, optional presence and oneof semantics. Reserve removed fields/enum values; run FILE comparison against an explicit supported baseline. Reservations do not make deletions FILE-compatible. | `api/proto/buf.yaml` (`breaking`); `api/proto/messages/key_management.proto` (`CreateKeyRequest`, `KeyMetadata`); `citius-core/proto/store/key.proto` (`KeyVersion`); `citius-server/proto/server/provider/key_management.proto` (`GenerateKeyResponse`) | local `buf breaking`; reservations/semantic migration: review; no workflow or Makefile runs breaking |
| AC-3 | Change sources/generators, not generated bindings manually. Review full source-SHA-linked publication, module dependencies and downstream updates. R1.10 excludes graph artifacts; generated-only destinations and canonical core store are scoped exceptions. | `citius-plans/GOLDEN_RULES.md`; `api/.github/workflows/publish-citius-api-go.yml` (`publish.steps["Assemble citius-api-go module tree"].run`, `publish.steps["Open PR against citius-api-go"].run`); `citius-server/.github/workflows/publish-citius-provider-go.yml` (`publish.steps["Open PR against citius-provider-go"].run`); `citius-core/proto/buf.gen.yaml` (`plugins`) | review; named `publish` jobs generate/build but do not diff existing Go bindings against their source |

## Layering

| ID | Rule | Evidence | Enforced |
|---|---|---|---|
| AC-4 | Apply R1: vocabulary/error leaves, adapter-free core and sibling isolation; core service orchestrates, handlers use narrow request factories, conversions stay in core, new ports are remotable. Optional missing provider capabilities return CodeNotImplemented. Do not cache factory results. | `citius-plans/GOLDEN_RULES.md` (§ 1. Layering (DDD)); `citius-core/.golangci.yml` (`core-is-leaf`, `errors-is-leaf`, `template-no-siblings`) | depguard `core-is-leaf`, `errors-is-leaf`, `*-no-siblings` (core); adapter-free core, thin handlers, orchestration, conversion, lifetime, capabilities, remotability: review (§7's `core-no-adapters` and `grpc-handlers-thin` are not in `main` configs) |

## Errors

| ID | Rule | Evidence | Enforced |
|---|---|---|---|
| AC-5 | R2.1–R2.3: return domain errors or nil; typed Op/Code; New/Wrap with outer context; test IsXxx/As/codes, not strings. Entity validator fmt.Errorf exceptions do not authorize service errors. | `citius-core/errors/errors.go` (`New`, `Wrap`); `citius-core/errors/codes.go` (`IsKeyNotFound`); `citius-core/.golangci.yml` (`forbidigo`, `exclusions`) | forbidigo `fmt.Errorf` (core exempts key/policy/template); errorlint partial; typed Op/complete error-return contract: review |
| AC-6 | R2.4: implemented handler errors go through ToStatusError; GRPCCode owns the mapping. Handlers must not call status.Error/Errorf/New/Newf directly, including an import alias. Core does not import grpc/status. | `citius-core/errors/codes.go` (`GRPCCode`); `citius-server/internal/grpc/status/status.go` (`ToStatusError`); `citius-plans/GOLDEN_RULES.md` (§ 7. Mechanical checks) | review; neither `.golangci.yml` on `main` forbids gRPC `status` calls or imports |
| AC-7 | R2.5/A1: only outer domain Message crosses northbound, not Wrapped/Op. R2.6/A2: unexpected non-domain errors are logged and returned as Internal / internal error. Do not add cause disclosure to “improve” error detail. | `citius-plans/GOLDEN_RULES.md`; `citius-server/internal/grpc/status/status.go` (`ToStatusError`); `citius-server/internal/grpc/status/status_test.go` (`TestToStatusError_WrappedDomainError_ExposesOnlyOuterMessage`, `TestToStatusError_UnknownError_ReturnsInternal`) | `TestToStatusError_WrappedDomainError_ExposesOnlyOuterMessage`, `TestToStatusError_UnknownError_ReturnsInternal`; logging/redaction on new paths: review |

## Validation and metadata

| ID | Rule | Evidence | Enforced |
|---|---|---|---|
| AC-8 | R3: authorize before protected access, reject unconsumed fields, convert with core helpers and revalidate domain rules. Nil dependencies fail explicitly; start-up checks establish provider/template consistency. Wire annotations need an actual validator on each entrypoint. | `citius-plans/GOLDEN_RULES.md`; `citius-server/internal/grpc/keymanagement/key_management_handler.go` (`KeyManagementHandler.CreateKey`, `rejectUnconsumedCreateFields`); `citius-server/internal/provider/software/reqvalidate.go` (`validateRequest`); `api/proto/messages/encryption.proto` (`EncryptRequest`) | review; `TestProviderMethods_rejectRequestsViolatingCELConstraints` at software provider boundary only, not universal northbound enforcement |
| AC-9 | R2.7: missing ProviderOutput/algorithm_output is Internal, not successful empty metadata; unknown policy fields fail; unreported implementation properties cannot satisfy required assurance. | `citius-core/service/key/provider_output.go` (`requireProviderOutput`); `citius-core/service/key/provider_output_test.go` (`TestRequireProviderOutput`); `citius-core/policy/rules_test.go` (`TestParseRules_unknownFieldsRejected`); `citius-core/provider/match_internal_test.go` (`TestSatisfies`); `citius-server/internal/provider/contract_test.go` (`TestBackends_alwaysSetProviderOutput`) | `TestRequireProviderOutput`, `TestParseRules_unknownFieldsRejected`, `TestSatisfies`, `TestBackends_alwaysSetProviderOutput`; backend enumeration/new-path completeness: review |
| AC-10 | Preserve typed scope/parameter ownership and optional false vs absent. Carry complete metadata through storage/replay, including digest_hash; user_context is not authenticated identity. Test supported SDK and embedded/remote parity rather than assuming it. | `api/proto/messages/key_management.proto` (`CreateKeyRequest`); `api/proto/messages/metadata.proto` (`OperationMetadata`, `OperationMetadata.digest_hash`); `citius-python-sdk/src/citius_sdk/metadata.py` (`OperationMetadata.to_dict`); `citius-server/embed/embed.go` | review; consumer tests are repository-specific, no universal parity gate |

## Tests and conformance

| ID | Rule | Evidence | Enforced |
|---|---|---|---|
| AC-11 | Preserve the C snapshot pin, RPC manifest and declared divergences; field-number-derived unions, C presence, struct_size and ABI are separate contracts. Human-approved pin changes require an explicit reconciliation; agents must not weaken cases. | `citius-c-api/conformance/DESCRIPTOR_PROVENANCE.md`; `citius-c-api/conformance/rpc_manifest.yaml`; `citius-c-api/conformance/DIVERGENCES.yaml`; `citius-c-api/include/agc/agc_abi.h` (`AGC_API_VERSION_STRING`); `citius-c-api/tests/CMakeLists.txt`; `citius-c-api/conformance/tier4_abi_baseline.sh` | CTest `tier1_vocabulary`, `tier1b_surface`, `tier1c_fields`, `tier1c_oneof_tags` when Python has protobuf and pyyaml; `tier4_abi` only with abidw, `AGC_ABI_LIB` and a baseline; no CI workflow; ABI/pin review |
| AC-12 | R4: table/negative tests, exact status.Code, real-wiring smoke and provider contracts; independent crypto vectors/interop. Every new check needs a negative control. Never loosen expectations or edit conformance cases to pass; test scenarios/contracts/invariants, not trivial mocks/getters. | `citius-plans/GOLDEN_RULES.md` (§ 4. Tests); `citius-server/Makefile` (target `smoke`) | depguard `no-test-deps-in-prod`; smoke/provider tests run in server `ci`; exact coverage, independent proof, negative controls and assertion changes: review |

## Security

| ID | Rule | Evidence | Enforced |
|---|---|---|---|
| AC-13 | R5: opaque provider material, metadata/public halves in KeyMetadata, catalogue clones, policy in core and per-resource authz. Explicit ExportKey material is a separate authorized contract, not permission to leak stored private envelopes. Versions are non-extractable by default; retained material cannot regain extractability/approved lineage. Never log secrets/PINs/credentials; use secret references where the design requires them. | `citius-plans/GOLDEN_RULES.md` (§ 5. Security); `citius-core/service/key/key_metadata.go` (`Metadata.ToProto`); `api/proto/messages/key_management.proto` (`ExportKeyRequest`); `citius-core/service/key/key_provenance.go` (`keptProvenance`); `citius-core/service/key/key_provenance_test.go` (`TestKeptProvenance_neverRegainsExtractabilityOrLineage`); `citius-core/key/options.go` (`WithProvenance`) | `TestKeptProvenance_neverRegainsExtractabilityOrLineage` covers retained-material non-escalation; custody/export/secret logging/authz/policy/full provenance: review |

## Style, commits and declarations

| ID | Rule | Evidence | Enforced |
|---|---|---|---|
| AC-14 | R6 and R2.8: no shipping panic/exit/fatal stubs; ctx first, domain-only functional options, server-interface assertions, documented mappings, slog key/value logs, lowercase aliases/snake_case/export docs; core does not log. One plan task per commit and the repo gate before commit; no process IDs in new production comments; explicit paths, no bypass/amend/unrequested push. | `citius-plans/GOLDEN_RULES.md` (§ 6. Style and commits); `citius-core/.golangci.yml` (`forbidigo`, `revive`); `citius-server/.golangci.yml` (`forbidigo`, `revive`); `citius-server/.githooks/pre-push` | forbidigo `os.Exit`, `log.Fatal*`, `log.Panic*` and revive (`deep-exit`, `import-alias-naming`, `filename-format`, `exported`) in default builds; server pre-push `make ci` once installed; panic, comment IDs, ctx, options, core logging, commits, staging, approval: review |
| AC-15 | Per change, declare symbols/signatures/errors/breaking status, affected RPCs and changed arrows in design.md; use recorded impact.json and after pages. These declarations do not prove wire/SDK/C ABI completeness. | `citius-plans/PLAN_FORMAT.md` | review; citius-plans has no tracked plan checker or CI |

## Golden-rule crosswalk

| Golden family | Applied here | Evidence | Enforcement boundary |
|---|---|---|---|
| R1.1–R1.10 Layering | AC-1/3/4: owners, leaves, sibling/adapter fences, orchestration, factories, core conversion, capabilities, narrow/remotable ports, generation | `citius-plans/GOLDEN_RULES.md` (§ 1. Layering (DDD)) | Core leaf and sibling depguard rules only; adapter and handler fences, lifetime, port semantics, conversion and generation ownership remain review |
| R2.1–R2.8 Errors | AC-5/6/7/9/14: structured errors, exact mapper, A1/A2, fail closed, no fatal stubs | `citius-plans/GOLDEN_RULES.md` (§ 2. Errors) | forbidigo/errorlint and named tests are partial; do not invent detailed wire-code support |
| R3.1–R3.5 Boundaries | AC-8: authz, unsupported inputs, conversion, domain revalidation, constructor/start-up checks | `citius-plans/GOLDEN_RULES.md` (§ 3. Boundaries and validation) | Mostly review; provider validator is not a northbound interceptor |
| R4.1–R4.7 Tests | AC-11/12: real scenarios, exact errors, smoke, controls, no weakening, interop | `citius-plans/GOLDEN_RULES.md` (§ 4. Tests) | Test dependency fence and configured tests; assertion weakening: review; no universal conformance protection |
| R5.1–R5.5 Security | AC-7/13: material/public boundary, non-escalation, policy/authz, secrets | `citius-plans/GOLDEN_RULES.md` (§ 5. Security) | R5.2's non-extractable default matches `citius-core/key/options.go` (`WithProvenance`); retained provenance test is not per-key HSM attestation |
| R6.1–R6.6 Style/commits | AC-14: comments, ctx/options, interface/mapping docs, logs/names, human-controlled commits | `citius-plans/GOLDEN_RULES.md` (§ 6. Style and commits) | revive/forbidigo naming and exit rules plus the server pre-push hook once installed; comment IDs, approval and staging: review |