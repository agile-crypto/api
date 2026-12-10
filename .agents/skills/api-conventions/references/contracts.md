# Public API contracts and releases

## Sources and namespaces

First-party public sources are `api/proto/`, wire package `caas.crypto.v1`.
There are seven services. Every RPC is unary; a name containing Streaming does
not imply a gRPC stream. The wiki's RPC totals are stale: count the `rpc`
declarations in the service files whenever a total matters.

| Service | Evidence |
|---|---|
| KeyManagementService | `api/proto/services/key_management_service.proto` (`KeyManagementService`) |
| CryptoService | `api/proto/services/crypto_service.proto` (`CryptoService`) |
| StreamingCryptoService | `api/proto/services/streaming_crypto_service.proto` (`StreamingCryptoService`) |
| KeyEstablishmentService | `api/proto/services/key_establishment_service.proto` (`KeyEstablishmentService`) |
| CryptoPolicyService | `api/proto/services/crypto_policy_service.proto` (`CryptoPolicyService`) |
| AlgorithmDiscoveryService | `api/proto/services/discovery_service.proto` (`AlgorithmDiscoveryService`) |
| ProviderService | `api/proto/services/provider_service.proto` (`ProviderService`) |

All have HTTP annotations. Scope enums are one per primitive family, from
`api/proto/types/common.proto` (`SignatureScope`) through `api/proto/types/common.proto` (`AsymmetricEncryptionScope`).
`DISK_ENCRYPTION_SCOPE_STANDARD` replaces the stale tweakable-AEAD examples.

## Intent and data ownership

| Surface | Current contract | Evidence |
|---|---|---|
| CreateKey | name/policy; scope_spec=5 plus optional template_id=6; no XOR. Ad-hoc provider_configuration=4 is still declared; the server rejects a non-empty value | `api/proto/messages/key_management.proto` (`CreateKeyRequest`); `citius-server/internal/grpc/keymanagement/key_management_handler.go` (`rejectUnconsumedCreateFields`) |
| TransformKey | scope_spec=3 plus optional template_id=4; retain_key_bytes is explicit | `api/proto/messages/key_management.proto` (`TransformKeyRequest`) |
| Runtime key selection | Core requires policy and concrete scope, including explicit-template calls | `citius-core/service/key/key_orchestrator_impl.go` (`keyOrchestrator.CreateKey`) |
| ScopeSpecification | Required primitive oneof; inner scope enums reject unspecified/undefined values | `api/proto/types/common.proto` (`ScopeSpecification`, `SignatureScopeSpec`) |
| AlgorithmDetails | Typed algorithm oneof; template owns key sizes, curves, padding and configured hashes | `api/proto/types/templates.proto` (`AlgorithmDetails`) |
| Operation inputs | Explicit oneof for no-params/AAD/context/tweak/KDF inputs; nonce is not an AEAD request field | `api/proto/messages/encryption.proto` (`EncryptRequest`); `api/proto/types/operation_params.proto` (`AeadEncryptParams`) |
| Metadata | uint32 key_version=1, provider_output=2, api_version=3, user_context=4, digest_hash=5 | `api/proto/messages/metadata.proto` (`OperationMetadata`, `OperationMetadata.digest_hash`) |
| Prehashed signing | Key accepted_digest_hashes supplies allowed/preferred hashes; DigestSign specifies one; DigestVerify uses recorded metadata.digest_hash | `api/proto/types/common.proto` (`SignatureScopeSpec.accepted_digest_hashes`); `api/proto/messages/signing.proto` (`DigestSignRequest`, `DigestVerifyRequest`) |
| Key metadata | extractable=13 says whether material can leave its provider; origin=19 records how material came to exist; public key bytes/format optional | `api/proto/messages/key_management.proto` (`KeyMetadata`); `api/proto/types/common.proto` (`KeyOrigin`) |
| KEM outputs | Store the shared secret as a named key; return ciphertext and key metadata, not raw public-API shared_secret bytes | `api/proto/messages/key_encapsulation.proto` (`EncapsulateKeyRequest`, `EncapsulateKeyResponse`) |
| Governance | Opaque policy_document plus format and expected_version; language remains implementation-specific | `api/proto/messages/policy.proto` (`UpdateCryptoPolicyRequest.expected_version`) |
| Provider instances | disabled=false means enabled; update replaces the complete instance, not a field-mask patch | `api/proto/types/implementation.proto` (`ProviderInstance.disabled`); `api/proto/services/provider_service.proto` (`UpdateProviderInstanceRequest`) |
| Sessions | Public Init returns operation_id; clients send it on Update/Final; message sessions finish each message before session teardown | `api/proto/messages/encryption.proto` (`EncryptInitResponse.operation_id`, `EncryptMessageNextRequest.end_of_message`, `EncryptMessageFinalRequest.operation_id`) |

The outer key/digest request scope fields are ordinary messages, not annotated
required oneofs. Do not claim Protovalidate alone forces their presence.
The core owns semantic selection validation. A defined template/primitive/encoding
does not prove any particular deployment implements it.

## Compatibility

Buf is configured for **FILE**, not WIRE-only: `api/proto/buf.yaml` (`breaking`).
It checks source/generated-API compatibility as well as wire shape. Preserve
package/Go-package names, RPC request/response types and streaming flags, field
names/numbers/types/cardinality/oneofs, enum names/numbers, and reservations.
The configured rule list was confirmed with `buf config ls-breaking-rules --configured-only`.
FILE_NO_DELETE, FIELD_NO_DELETE and ENUM_VALUE_NO_DELETE still reject removals
even when removed numbers/names are reserved. Run breaking against `main` on a branch.
Validation tightening and changed HTTP paths/defaults also need behavioral review;
passing Buf breaking does not test authorization, CEL execution or algorithm semantics.

## Go/gateway/OpenAPI generation

From `api/proto/`, publication runs `buf lint` then `buf generate`.

| Plugin | Output/options | Evidence |
|---|---|---|
| `buf.build/protocolbuffers/go` | `../gen/go`, paths=source_relative; unversioned remote | `api/proto/buf.gen.yaml` (`plugins["buf.build/protocolbuffers/go"]`) |
| `buf.build/grpc/go` | Same Go output/options; unversioned remote | `api/proto/buf.gen.yaml` (`plugins["buf.build/grpc/go"]`) |
| `buf.build/grpc-ecosystem/gateway:v2.26.0` | Same output; generate_unbound_methods=true | `api/proto/buf.gen.yaml` (`plugins["buf.build/grpc-ecosystem/gateway:v2.26.0"]`) |
| `buf.build/grpc-ecosystem/openapiv2` | `../gen/openapi`, allow_merge=true, merge_file_name=crypto_service; unversioned | `api/proto/buf.gen.yaml` (`plugins["buf.build/grpc-ecosystem/openapiv2"]`) |

The merged OpenAPI file is `gen/openapi/crypto_service.swagger.json` (git-ignored output).
The Go workflow copies **only** the generated `gen/go` tree to `citius-api-go/gen/go`.
It installs the Go release-tag template and writes a minimal go.mod (Go version set in the workflow),
then runs tidy/build and opens `generated/<source-ref>` against main.
Go consumers import types/messages/services. The barrel package is physically
`github.com/agile-crypto/citius-api-go/gen/go` with package name api despite its
proto go_package suffix `/api`; do not invent a `gen/go/api` directory.
Evidence: `api/.github/workflows/publish-citius-api-go.yml` (`publish.steps["Assemble citius-api-go module tree"].run`);
`citius-api-go/gen/go/api.pb.go`.

## Python generation and distribution

From `api/proto/`: `buf generate --template buf.gen.python.yaml`.
The Python, pyi and gRPC plugin versions are pinned in that template, which includes
imports. `clean: true` removes previous output in the target directory.
Evidence: `api/proto/buf.gen.python.yaml` (`plugins`).

`scripts/package_python_bindings.py` rewrites sibling imports under `citius_api`,
keeps Buf validation modules, skips bundled google modules, adds package init files,
py.typed and .pyi package data, copies the license/workflows and writes PROVENANCE.json.
Evidence: `api/scripts/package_python_bindings.py` (`rewrite_imports`, `assemble`).

Publication builds a wheel, installs it in a fresh venv, imports validation,
EncryptRequest, CryptoServiceStub and AlgorithmDetails, and runs pip check.
These are import/package smoke checks, not crypto execution or validation tests.
The destination verification template regenerates the recorded full source SHA
and compares the complete distribution with diff, excluding .git only.
Evidence: `api/.github/workflows/publish-citius-api-python.yml` (`jobs.publish.steps["Build and import generated wheel"]`);
`api/scripts/templates/verify-citius-api-python.yml` (`jobs.verify.steps["Checkout recorded API revision"]`);
`api/scripts/templates/verify-citius-api-python.yml` (`verify.steps["Reject generated-code drift"].run`).

## Versioning and publication order

| Identifier | Meaning / current behavior | Evidence |
|---|---|---|
| `caas.crypto.v1` | Public wire namespace; not repository v0.x tag | `api/proto/api.proto` |
| API `v*` | Main push and v* tag both trigger Go/Python workflows; dispatch defaults dry-run true | `api/.github/workflows/publish-citius-api-go.yml` (`on.push`); `api/.github/workflows/publish-citius-api-python.yml` (`on.push`) |
| Python package version | v ref loses its leading v; otherwise 0.0.0.dev0+first12SourceSHA | `api/.github/workflows/publish-citius-api-python.yml` (`publish.steps["Select package version"].run`) |
| `generated/vX.Y.Z` | On merged PR, installed Go/Python templates validate the tag and tag the merge SHA; generated/main does not qualify | `api/scripts/templates/tag-citius-api-go-release.yml` (`jobs.tag.if`); `api/scripts/templates/tag-citius-api-python-release.yml` (`jobs.tag.if`) |
| Python bootstrap | If destination main is absent, first publication writes main directly and exits; subsequent updates use PRs | `api/.github/workflows/publish-citius-api-python.yml` (`publish.steps["Publish generated repository"].run`) |
| Server `provider-v*` | Provider publication trigger; destination PR asks for tag v* with provider- removed; no automatic tag template is installed | `citius-server/.github/workflows/publish-citius-provider-go.yml` (`on.push.tags`, `publish.steps["Open PR against citius-provider-go"].run`) |
| `OperationMetadata.api_version` | Artifact format major.minor; empty assumes 1.0, not latest Git tag | `api/proto/messages/metadata.proto` (`OperationMetadata`) |

List source and binding releases with `git ls-remote --tags` on each repo; a local
tag list can be stale. A tag proves ref existence, not publication-run success or
source equivalence.

The api-go version each consumer builds against is the one its `go.mod` requires;
the Python SDK pins citius-api-python to a full commit, not a local gen directory.
Evidence: `citius-core/go.mod`; `citius-server/go.mod`;
`citius-go-sdk/go.mod`; `citius-python-sdk/pyproject.toml` (`project`).
Publish public bindings before a provider release needing new shared types;
then update core/server/SDK dependencies and test those consumers.
There is no C generator in these Buf configurations and no universal SDK regen step.