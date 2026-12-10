# Wire, persistence, consumer and error contracts

## Three namespaces, not one protocol

| Contract | Canonical source and package | Generated identity |
|---|---|---|
| Public | `api/proto`; `caas.crypto.v1` | `github.com/agile-crypto/citius-api-go/gen/go/{types,messages,services}`; separate Python `citius_api.*` |
| Provider | `citius-server/proto/server/provider`; `caas.provider.v1` | `github.com/agile-crypto/citius-provider-go/gen/provider` |
| Persisted storage | `citius-core/proto/store`; `caas.storage.v1` | `github.com/agile-crypto/citius-core/store` |

Evidence: `api/proto/messages/key_management.proto`;
`citius-server/proto/server/provider/key_management.proto`;
`citius-core/proto/store/key.proto`.
Server `proto/server/store` is an older duplicate whose go_package points into the server's own
`gen/go/server/store`; the vault key adapter imports canonical core storage instead.
Evidence: `citius-server/proto/server/store/key.proto`; `citius-server/vault-storage/key/vault_repository.go`.

The public barrel has Go package `api` at physical `gen/go`, not `gen/go/api`.
Evidence: `api/proto/api.proto`; `citius-api-go/gen/go/api.pb.go`.
Wire package v1, Git/module v0.x releases, C library/SONAME and OperationMetadata.api_version
are different version axes; none substitutes for a compatibility comparison.
Metadata defines major.minor and empty-as-1.0 semantics: `api/proto/messages/metadata.proto` (`OperationMetadata`).

## Compatibility obligations

- Preserve published field/enum numbers and names. Use fresh numbers for additions; never repurpose a gap without checking history.
- Preserve field types, presence and oneof membership; additive source changes can still break Go interfaces, SDKs or persisted records.
- Reserve removed numbers AND names. On `main`, `api/proto/messages/key_management.proto` has no
  `reserved` statements: CreateKeyRequest still declares provider_configuration=4 and KeyMetadata
  extractable=13. Removing either needs a reservation in the same change.
  Evidence: `api/proto/messages/key_management.proto` (`CreateKeyRequest`, `KeyMetadata`).
- Reservations prevent reuse, not FILE deletion diagnostics. Public/core/server configure FILE;
  BASIC lint excludes legacy/package-layout checks. No workflow or Makefile invokes breaking.
  Evidence: `api/proto/buf.yaml` (`breaking.use`, `lint.use`, `lint.except`);
  `citius-server/proto/buf.yaml` (`breaking.use`); `citius-core/proto/buf.yaml` (`breaking.use`).
- Persisted GenerateKeyResponse is the ENTIRE serialized provider message, not raw private bytes.
  Preserve key_material=1, public_key_bytes=2, output=3, private encoding=5 and public encoding=6.
  Provider field 4 is a gap, not a verified reservation. Check history before allocating it.
  Evidence: `citius-server/proto/server/provider/key_management.proto` (`GenerateKeyResponse`);
  `citius-core/service/key/key_orchestrator_impl.go` (`keyOrchestrator.generateAndPersistKey`).
- Canonical stored KeyVersion keeps material fields 6/7 and provenance fields extractable=15,
  origin=16 and approved_lineage=17; the server duplicate lacks 15–17.
  Evidence: `citius-core/proto/store/key.proto` (`KeyVersion`, `KeyOrigin`);
  `citius-server/proto/server/store/key.proto` (`KeyVersion`).

## Generation and release consumers

| Boundary | Actual mechanism | Contract consequence / evidence |
|---|---|---|
| Public Go | api `publish` job: buf lint/generate, copy full generated tree, reconstruct go.mod, tidy/build, generated/source-ref PR | No independent Go destination CI/drift check found; `api/.github/workflows/publish-citius-api-go.yml` (`publish.steps["buf lint"].run`, `publish.steps["Assemble citius-api-go module tree"].run`, `publish.steps["go mod tidy and build"].run`) |
| Public Python | Python/pyi/gRPC plugins, package into citius_api namespace, build/import wheel and pip check; recorded source SHA | Binding distribution is not raw gen/python; `api/proto/buf.gen.python.yaml` (`plugins`); `api/.github/workflows/publish-citius-api-python.yml` (`publish.steps["Assemble distribution tree"].run`, `publish.steps["Build and import generated wheel"].run`) |
| Python drift template | Generated destination workflow regenerates its recorded API SHA and diffs the distribution | Real template, not verified remote installation/current-main parity; `api/scripts/templates/verify-citius-api-python.yml` (`jobs.verify.steps["Checkout recorded API revision"]`, `verify.steps["Reject generated-code drift"].run`) |
| Provider Go | Server provider-v* tag/dispatch; generate only server/provider, copy staging path to gen/provider, tidy/build and PR | Storage is not copied; no breaking/drift gate; `citius-server/.github/workflows/publish-citius-provider-go.yml` (`on.push.tags`, `publish.steps["buf generate"].run`, `publish.steps["Assemble citius-provider-go module tree"].run`) |
| Core/domain/server | Core Backend uses provider requests; server uses public bindings and core metadata projection | New provider fields must reach actual requests/results, not only descriptors; `citius-core/provider/backend.go` (`Backend`); `citius-core/service/key/key_orchestrator_impl.go` (`generateKeyMaterial`); `citius-core/service/key/key_metadata.go` (`Metadata.ToProto`) |
| Go SDK | Depends on citius-api-go only (no core dependency); hand-written client wrappers; no embedded module on `main` | Update/test wrappers; in-process embedding is the server's `embed` package; `citius-go-sdk/go.mod`; `citius-go-sdk/.github/workflows/merge-gate.yml`; `citius-server/embed/embed.go` |
| Python SDK | Full-commit pin to citius-api-python; imports citius_api messages and stubs | Validate against the new distribution and its Python floor; `citius-python-sdk/pyproject.toml` (`project`); `citius-python-sdk/src/citius_sdk/services/key_management.py` |
| UI | Session-bound SDK clients plus direct generated-message use; SDK is an editable git submodule | SDK bump and UI serialization/errors/forms require review; `citius-ui/src/citius_ui/grpc_client/client.py` (`CitiusClients.__init__`); `citius-ui/pyproject.toml` (`tool.uv.sources`); `citius-ui/src/citius_ui/grpc_client/serialization.py` (`error_result`) |
| C | Header-only contract; descriptor-based vocabulary/manifest/field checks; library lives in citius-rust | Not a generated provider/API-Go consumer and not live-server conformance; `citius-c-api/README.md` (§ Layout); `citius-c-api/conformance/DESCRIPTOR_PROVENANCE.md` |

Publication order is required public bindings, then provider bindings, then dependent core/server/SDK/UI updates.
Consumers do not move in step: compare the citius-api-go and citius-provider-go versions each
`go.mod` requires (core, server, provider-go, go-sdk) and any `replace` or `go.work` entries before release.
Evidence: `citius-core/go.mod`; `citius-server/go.mod`; `citius-provider-go/go.mod`; `citius-go-sdk/go.mod`.
Use the sibling proto-sync skill for exact publication/tag/provenance steps; do not reproduce them here.

## Error vocabularies and mapping

Do not equate three numeric vocabularies: core errors.Code, gRPC codes, and public CryptoErrorCode.
Core `Code` is iota-based; public `CryptoErrorCode` has grouped values and documented ErrorInfo usage.
Evidence: `citius-core/errors/codes.go` (`Code`, `CodeInternal`); `api/proto/types/common.proto` (`CryptoErrorCode`).

| Core input | Northbound gRPC status | Evidence |
|---|---|---|
| nil | OK / nil error | `citius-core/errors/codes.go` (`GRPCCode`); `citius-server/internal/grpc/status/status.go` (`ToStatusError`) |
| NotFound, KeyNotFound, PolicyNotFound, TemplateNotFound, ProviderNotFound | NotFound | `citius-core/errors/codes.go` (`GRPCCode`) |
| PolicyViolation | PermissionDenied | `citius-core/errors/codes.go` (`GRPCCode`) |
| InvalidArgument | InvalidArgument | `citius-core/errors/codes.go` (`GRPCCode`) |
| AlreadyExists | AlreadyExists | `citius-core/errors/codes.go` (`GRPCCode`) |
| NotImplemented | Unimplemented | `citius-core/errors/codes.go` (`GRPCCode`) |
| Unauthenticated | Unauthenticated | `citius-core/errors/codes.go` (`GRPCCode`) |
| Unavailable | Unavailable | `citius-core/errors/codes.go` (`GRPCCode`) |
| DataLoss | DataLoss | `citius-core/errors/codes.go` (`GRPCCode`) |
| FailedPrecondition | FailedPrecondition | `citius-core/errors/codes.go` (`GRPCCode`) |
| Internal, unknown Code, non-domain error | Internal | `citius-core/errors/codes.go` (`GRPCCode`); `citius-server/internal/grpc/status/status.go` (`ToStatusError`) |

Handlers must use ToStatusError, never construct status.Error/Errorf/New/Newf directly (review: no lint rule on `main`).
A1 returns outer Message only, even if empty; Wrapped/Op stay off the wire.
A2 logs a non-domain error and returns exactly `internal error` with Internal.
Evidence: `citius-server/internal/grpc/status/status.go` (`ToStatusError`, `internalErrorMessage`);
`citius-server/internal/grpc/status/status_test.go` (`TestToStatusError_WrappedDomainError_ExposesOnlyOuterMessage`).
No CryptoErrorCode/ErrorInfo details are added by this mapper. That is a documented contract gap,
not permission to expose inner causes or replace the A1 decision. Remote domain adapters would
need a distinct internal detail contract; the northbound mapping deliberately loses Code/Op.
Evidence: `api/proto/types/common.proto` (`CryptoErrorCode`); `citius-server/internal/grpc/status/status.go`.
Python maps selected statuses to subclasses and otherwise keeps code/message on CitiusError;
UI maps selected subclasses to ResultStatus. Transport deadlines are not core Code ordinals.
Evidence: `citius-python-sdk/src/citius_sdk/errors.py` (`from_rpc_error`);
`citius-ui/src/citius_ui/grpc_client/serialization.py` (`RequestError`).
C's generated crypto return codes instead satisfy `agc_rc = -(1000 + wire_value)`;
local ABI/allocation errors occupy a separate vocabulary.
Evidence: `citius-c-api/conformance/tier1_vocabulary.py`; `citius-c-api/tools/gen_agc_types.py`.

## Metadata and C conformance

Preserve OperationMetadata fields 1–5: key_version, typed provider_output, api_version,
user_context and digest_hash. Providers own output only; core owns the surrounding envelope.
An absent algorithm_output is a provider violation; explicit no_output is valid.
User context is unauthenticated; replay uses the original version/output, not current defaults.
Evidence: `api/proto/messages/metadata.proto` (`VendorOutput`, `ProviderOutput`);
`api/proto/messages/metadata.proto` (`OperationMetadata.key_version`, `OperationMetadata.provider_output`);
`api/proto/messages/metadata.proto` (`OperationMetadata`, `OperationMetadata.digest_hash`).
C conformance checks the headers against the descriptor pinned in `DESCRIPTOR_PROVENANCE.md`
(§ Current pin), not against api `main`; compare the recorded source commit before claiming parity.
Its YAML files are rpc_manifest and DIVERGENCES, not universal cross-SDK security/KAT cases.
Evidence: `citius-c-api/conformance/DESCRIPTOR_PROVENANCE.md` (§ Current pin);
`citius-c-api/conformance/tier1b_surface.py`; `citius-c-api/conformance/DIVERGENCES.yaml`.
Tier1c_fields is a token-presence heuristic with declared blind spots.
ABI conformance exits 0 without abidw, an implementation library (`AGC_ABI_LIB`) or a baseline.
Keep struct_size/AGC_INIT/three-valued booleans intact; do not treat the return code alone as proof that ABI was checked.
Evidence: `citius-c-api/conformance/tier1c_fields.py`; `citius-c-api/conformance/tier4_abi_baseline.sh`;
`citius-c-api/include/agc/agc_abi.h` (`AGC_API_VERSION_STRING`, `AGC_INIT`).

## How a change declares its contracts

In `citius-plans/changes/<id>/design.md`, Contract rows declare Symbol, Change, Before,
After, Errors, Breaking and Rules. impact.json records the contract commit's changed exported
symbols, compatibility and reached RPCs. Flow changes declares RPC/Steps/Tasks/Note and links
after pages; a justified `*` row covers reached RPCs whose arrows do not change.
Evidence: `citius-plans/PLAN_FORMAT.md`.
This declaration/check format is not a claim that every protobuf, Python or C ABI change is
discovered mechanically. Keep the cross-repository consumer review explicit.