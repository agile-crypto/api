# Adding an algorithm: hard rules

Use in api, citius-core, citius-server and ossl-go. Evidence and gaps: `.agents/skills/add-algorithm/references/`.

| ID | Rule | Enforced |
|---|---|---|
| ALG-1 | Put typed API schema in api/proto; crypto implementations in server internal/provider; libcrypto FFI in ossl-go. Generated binding repos are not implementation owners. | review |
| ALG-2 | Reuse a typed AlgorithmDetails arm where possible. Keep catalog IDs/typed parameters/scopes/operations/properties coherent; keep the API, server and core catalog copies identical and reconcile category files before merging. | test (partial); review |
| ALG-3 | Prehashed templates declare acceptedDigestHashes. Retained-key compatibility requires a keyMaterialFamily and supported typed key shape, not matching taxonomy strings. | test; review |
| ALG-4 | Implement every declared primitive operation; validate requests, honor key encodings, preserve metadata/output and signature rejection semantics. | test; review |
| ALG-5 | Keep C/unsafe inside ossl; close owned resources explicitly, preserve Context routing, raw-digest semantics and !cgo public API parity. | CI; test; review |
| ALG-6 | Advertise template IDs only after full required paths are proven; OpenSSL capabilities are per Context. Startup consistency is not a per-parameter runtime proof. | test; review |
| ALG-7 | Do not broaden policy defaults or allowlists as an algorithm side effect. Required operation/template permissions are explicit and deny by default. | test; review |
| ALG-8 | Add independent vectors/interop and meaningful negative tests; verify outputs, discovery/creation and both directions of any transfer claim. | test; review |
| ALG-9 | Regenerate/publish from owning protos only for schema changes. A new row under an existing schema is not a new generated API. Preserve existing wire values and stored IDs. | review |
| ALG-10 | Substantiate strength/PQ/FIPS/constant-time/zeroization claims. FIPS activation and a provider name do not prove certification or approved key generation. | review |
| R1.1 | Core does not import server, ossl-go or other adapters. | review (core `.golangci.yml` has no adapter depguard rule) |
| R1.3 | Core sibling domains do not import each other; service orchestrates and server internal/app checks template/provider consistency. | lint (core depguard `*-no-siblings`) |
| R1.5 | Algorithm implementations do not go in gRPC handlers or bypass provider ports. | review (server `.golangci.yml` has no handler depguard rule) |
| R1.10 | Do not stage gen or graphify-out as handwritten feature outputs. | review |
| R2.1 | Core services/server providers return core structured errors; ossl remains an independent plain-Go error boundary. | lint (partial: forbidigo `fmt.Errorf`, core/server); review |
| R2.3 | Assert error types/codes with errors.Is/As or core helpers, not strings. | lint (partial); test; review |
| R4.5 | Never weaken existing assertions or edit conformance to make a new algorithm pass. | review |
| R4.6 | Crypto changes require official vectors or independent interop, not self-round-trips alone. | test; review |
| R5.5 | Never log private material, PINs or credentials, including secret-bearing URIs/errors. | review |
| R6.6 | Keep changes scoped, run changed-repo gates, stage explicit paths; never bypass hooks, amend or push without authorization. Report baseline failures. | CI; review |