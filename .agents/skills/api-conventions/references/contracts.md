# Public API contracts and releases

## Sources and namespaces

First-party public sources are `api/proto/`, wire package `caas.crypto.v1`.
The seven services currently define **98 unary RPCs**, not the wiki's 90 or the
older status document's 91. A name containing Streaming does not imply a gRPC stream.

| Service | RPCs | Evidence |
|---|---:|---|
| KeyManagementService | 12 | `api/proto/services/key_management_service.proto:34` |
| CryptoService | 12 | `api/proto/services/crypto_service.proto:31` |
| StreamingCryptoService | 50 | `api/proto/services/streaming_crypto_service.proto:41` |
| KeyEstablishmentService | 6 | `api/proto/services/key_establishment_service.proto:34` |
| CryptoPolicyService | 7 | `api/proto/services/crypto_policy_service.proto:27` |
| AlgorithmDiscoveryService | 3 | `api/proto/services/discovery_service.proto:64` |
| ProviderService | 8 | `api/proto/services/provider_service.proto:37` |

The counts were computed from every service file's RPC declarations. All have
HTTP annotations. Current scope enums define **30 concrete values across 12
primitive families**; unspecified zero values are excluded from that count.
Use `api/proto/types/common.proto:20` through `api/proto/types/common.proto:174`.
`DISK_ENCRYPTION_SCOPE_STANDARD` replaces the stale tweakable-AEAD examples.

## Intent and data ownership

| Surface | Current contract | Evidence |
|---|---|---|
| CreateKey | name/policy; scope_spec=5 plus optional template_id=6; no XOR; provider_configuration=4 is reserved | `api/proto/messages/key_management.proto:88`; `api/proto/messages/key_management.proto:99`; `api/proto/messages/key_management.proto:109` |
| TransformKey | scope_spec=3 plus optional template_id=4; retain_key_bytes is explicit | `api/proto/messages/key_management.proto:444` |
| Runtime key selection | Current core requires policy and concrete scope, including explicit-template calls | `citius-core/service/key_orchestrator_impl.go:144`; `citius-core/service/key_orchestrator_impl.go:148`; `citius-core/service/key_orchestrator_impl.go:171` |
| ScopeSpecification | Required primitive oneof; inner scope enums reject unspecified/undefined values | `api/proto/types/common.proto:286`; `api/proto/types/common.proto:541` |
| AlgorithmDetails | Typed algorithm oneof; template owns key sizes, curves, padding and configured hashes | `api/proto/types/templates.proto:28`; `api/proto/types/templates.proto:63` |
| Operation inputs | Explicit oneof for no-params/AAD/context/tweak/KDF inputs; nonce is not an AEAD request field | `api/proto/messages/encryption.proto:24`; `api/proto/types/operation_params.proto:65` |
| Metadata | uint32 key_version=1, provider_output=2, api_version=3, user_context=4, digest_hash=5 | `api/proto/messages/metadata.proto:308`; `api/proto/messages/metadata.proto:354` |
| Prehashed signing | Key accepted_digest_hashes supplies allowed/preferred hashes; DigestSign specifies one; DigestVerify uses recorded metadata.digest_hash | `api/proto/types/common.proto:303`; `api/proto/messages/signing.proto:88`; `api/proto/messages/signing.proto:112` |
| Key metadata | Exportability enum=20 and generated_in_provider=21; extractable=13 reserved; public key bytes/format optional | `api/proto/messages/key_management.proto:167`; `api/proto/messages/key_management.proto:171`; `api/proto/messages/key_management.proto:194` |
| KEM outputs | Store the shared secret as a named key; return ciphertext and key metadata, not raw public-API shared_secret bytes | `api/proto/messages/key_encapsulation.proto:17`; `api/proto/messages/key_encapsulation.proto:34` |
| Governance | Opaque policy_document plus format and expected_version; language remains implementation-specific | `api/proto/messages/policy.proto:18`; `api/proto/messages/policy.proto:80` |
| Provider instances | disabled=false means enabled; update replaces the complete instance, not a field-mask patch | `api/proto/types/implementation.proto:310`; `api/proto/services/provider_service.proto:192` |
| Sessions | Public Init returns operation_id; clients send it on Update/Final; message sessions finish each message before session teardown | `api/proto/messages/encryption.proto:93`; `api/proto/messages/encryption.proto:226`; `api/proto/messages/encryption.proto:241` |

The outer key/digest request scope fields are ordinary messages, not annotated
required oneofs. Do not claim Protovalidate alone forces their presence.
The core owns semantic selection validation. A defined template/primitive/encoding
does not prove any particular deployment implements it.

## Compatibility

Buf is configured for **FILE**, not WIRE-only: `api/proto/buf.yaml:5`.
It checks source/generated-API compatibility as well as wire shape. Preserve
package/Go-package names, RPC request/response types and streaming flags, field
names/numbers/types/cardinality/oneofs, enum names/numbers, and reservations.
The configured rule list was confirmed with `buf config ls-breaking-rules --configured-only`.
FILE_NO_DELETE, FIELD_NO_DELETE and ENUM_VALUE_NO_DELETE still reject removals
even when removed numbers/names are reserved. The current branch fails against main.
Validation tightening and changed HTTP paths/defaults also need behavioral review;
passing Buf breaking does not test authorization, CEL execution or algorithm semantics.

## Go/gateway/OpenAPI generation

From `api/proto/`, publication runs `buf lint` then `buf generate`.

| Plugin | Output/options | Evidence |
|---|---|---|
| `buf.build/protocolbuffers/go` | `../gen/go`, paths=source_relative; unversioned remote | `api/proto/buf.gen.yaml:3` |
| `buf.build/grpc/go` | Same Go output/options; unversioned remote | `api/proto/buf.gen.yaml:7` |
| `buf.build/grpc-ecosystem/gateway:v2.26.0` | Same output; generate_unbound_methods=true | `api/proto/buf.gen.yaml:11` |
| `buf.build/grpc-ecosystem/openapiv2` | `../gen/openapi`, allow_merge=true, merge_file_name=crypto_service; unversioned | `api/proto/buf.gen.yaml:16` |

The observed OpenAPI file is `api/gen/openapi/crypto_service.swagger.json`.
The Go workflow copies **only** `api/gen/go` to `citius-api-go/gen/go`.
It installs the Go release-tag template and reconstructs go.mod (`go 1.26`),
then runs tidy/build and opens `generated/<source-ref>` against main.
Go consumers import types/messages/services. The barrel package is physically
`github.com/agile-crypto/citius-api-go/gen/go` with package name api despite its
proto go_package suffix `/api`; do not invent a `gen/go/api` directory.
Evidence: `api/.github/workflows/publish-citius-api-go.yml:92`;
`citius-api-go/gen/go/api.pb.go:9`.

## Python generation and distribution

From `api/proto/`: `buf generate --template buf.gen.python.yaml`.
Python and pyi plugins are pinned to v36.1 and include imports; gRPC is pinned to
v1.84.0. `clean: true` removes previous output in the target directory.
Evidence: `api/proto/buf.gen.python.yaml:1`.

`scripts/package_python_bindings.py` rewrites sibling imports under `citius_api`,
keeps Buf validation modules, skips bundled google modules, adds package init files,
py.typed and .pyi package data, copies the license/workflows and writes PROVENANCE.json.
Evidence: `api/scripts/package_python_bindings.py:14`;
`api/scripts/package_python_bindings.py:112`;
`api/scripts/package_python_bindings.py:123`;
`api/scripts/package_python_bindings.py:185`.

Publication builds a wheel, installs it in a fresh venv, imports validation,
EncryptRequest, CryptoServiceStub and AlgorithmDetails, and runs pip check.
These are import/package smoke checks, not crypto execution or validation tests.
The destination verification template regenerates the recorded full source SHA
and compares the complete distribution with diff, excluding .git only.
Evidence: `api/.github/workflows/publish-citius-api-python.yml:79`;
`api/scripts/templates/verify-citius-api-python.yml:70`;
`api/scripts/templates/verify-citius-api-python.yml:111`.

## Versioning and publication order

| Identifier | Meaning / current behavior | Evidence |
|---|---|---|
| `caas.crypto.v1` | Public wire namespace; not repository v0.x tag | `api/proto/api.proto:5` |
| API `v*` | Main push and v* tag both trigger Go/Python workflows; dispatch defaults dry-run true | `api/.github/workflows/publish-citius-api-go.yml:11`; `api/.github/workflows/publish-citius-api-python.yml:8` |
| Python package version | v ref loses its leading v; otherwise 0.0.0.dev0+first12SourceSHA | `api/.github/workflows/publish-citius-api-python.yml:54` |
| `generated/vX.Y.Z` | On merged PR, installed Go/Python templates validate the tag and tag the merge SHA; generated/main does not qualify | `api/scripts/templates/tag-citius-api-go-release.yml:14`; `api/scripts/templates/tag-citius-api-python-release.yml:14` |
| Python bootstrap | If destination main is absent, first publication writes main directly and exits; subsequent updates use PRs | `api/.github/workflows/publish-citius-api-python.yml:124`; `api/.github/workflows/publish-citius-api-python.yml:139` |
| Server `provider-v*` | Provider publication trigger; destination PR asks for tag v* with provider- removed; no automatic tag template is installed | `citius-server/.github/workflows/publish-citius-provider-go.yml:17`; `citius-server/.github/workflows/publish-citius-provider-go.yml:124` |
| `OperationMetadata.api_version` | Artifact format major.minor; empty assumes 1.0, not latest Git tag | `api/proto/messages/metadata.proto:324`; `api/proto/messages/metadata.proto:336` |

Remote tag queries found api v0.2.0/v0.3.0,
citius-api-go v0.1.0/v0.2.0/v0.3.0, citius-api-python v0.2.0/v0.3.0 and
citius-provider-go v0.1.0. Local api-go tags contain only v0.1.0; they are stale.
This confirms ref existence, not publication-run success or source equivalence.

Core/server require citius-api-go v0.3.0; the Go SDK still requires v0.1.0.
The Python SDK pins citius-api-python to a full commit, not a local gen directory.
Evidence: `citius-core/go.mod:8`; `citius-server/go.mod:8`;
`citius-go-sdk/go.mod:6`; `citius-python-sdk/pyproject.toml:14`.
Publish public bindings before a provider release needing new shared types;
then update core/server/SDK dependencies and test those consumers.
There is no C generator in these Buf configurations and no universal SDK regen step.