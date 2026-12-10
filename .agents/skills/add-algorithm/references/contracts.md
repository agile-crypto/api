# Algorithm addition: contracts touched

Classify the change first; most algorithm additions touch data and provider code, not wire schemas.
For cross-repository compatibility and publication rules use [agilecrypto-contracts](../../agilecrypto-contracts/SKILL.md).

## Public schema and catalog (api)

| Contract | What an algorithm may change | Evidence |
|---|---|---|
| `AlgorithmDetails` oneof `algorithm` | New arm only for a genuinely new family; never renumber or reuse arms | `api/proto/types/templates.proto` (`AlgorithmDetails`) |
| Parameter messages | New fields or a new `*Params` message for the arm | `api/proto/types/algorithm_params.proto` (`MlDsaParams`, `EcdsaParams`) |
| `TemplateInfo` | Data only: template_id, scoped_capabilities, algorithm, status, standards, security_guarantees, key_material_family | `api/proto/types/templates.proto` (`TemplateInfo`, `ScopedCapabilities`, `TemplateStatus`) |
| Catalog rows | New template entry, key equal to `templateId` | `api/proto/standard_algorithms.json`; `citius-server/proto/standard_algorithms.json`; `citius-core/data/standard_algorithms.json` |
| Operation metadata | Providers fill `ProviderOutput.algorithm_output`; a new output arm is a schema change | `api/proto/messages/metadata.proto` (`ProviderOutput`, `OperationMetadata`) |

A new catalog row under the existing schema needs no regeneration: discovery returns it as data.
A new oneof arm, parameter field or output arm needs `api` publication, then consumer updates.

## Provider protocol (citius-server proto, published as citius-provider-go)

| Contract | Relevance | Evidence |
|---|---|---|
| `GenerateKeyRequest.algorithm`, `GenerateKeyResponse` | Generation receives the template's AlgorithmDetails; the whole response is persisted | `citius-server/proto/server/provider/key_management.proto` (`GenerateKeyRequest`, `GenerateKeyResponse`) |
| Primitive requests | Sign/Verify, SignDigest/VerifyDigest, Encrypt/Decrypt, Mac, Digest carry typed scope parameters | `citius-server/proto/server/provider/crypto.proto` (`CryptoService`) |
| Key encodings | A new key shape may need a `PrivateKeyEncoding`/`PublicKeyEncoding` value | `citius-server/proto/server/provider/key_encoding.proto` (`PrivateKeyEncoding`, `PublicKeyEncoding`) |

Change these only in `citius-server/proto/server/provider/`; citius-provider-go is regenerated from it.
Field numbers in GenerateKeyResponse are also stored data: preserve them.

## Core ports and checks (citius-core)

| Contract | Relevance | Evidence |
|---|---|---|
| Optional primitive interfaces | Template operations map to required capabilities | `citius-core/provider/capability.go` (`RequiredCapabilities`, `HasCapability`) |
| Transfer capabilities | Retained-key moves need provider emit/accept channels | `citius-core/provider/transfer.go` (`TransferOf`) |
| Output helpers | Providers build ProviderOutput with these | `citius-core/provider/output.go` (`NoOutput`, `NoOutputUnencoded`, `AeadOutput`, `BlockCipherOutput`) |
| Retained-key shape | Typed key shape per family | `citius-core/template/key_material_compatibility.go` (`KeyMaterialProfileFor`, `CompatibleKeyMaterial`) |
| Prehashed scopes | Accepted digest hashes validated at load | `citius-core/template/digest_hashes.go` (`ValidateAcceptedDigestHashes`) |
| Startup consistency | Advertised IDs must resolve to templates and required interfaces | `citius-server/internal/app/validate.go` (`ValidateProviderCapabilities`, `ValidateAllProviders`) |
