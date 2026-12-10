# API hard rules

These rules apply to `api`. Evidence, check results and exceptions are in `.agents/skills/api-conventions/references/`.

| ID | Rule | Enforced |
|---|---|---|
| API-1 | Public protos use `caas.crypto.v1` and the existing `citius-api-go/gen/go/{types,messages,services}` paths. Preserve the root barrel's actual `gen/go` layout. | lint/CI; path review |
| API-2 | Do not renumber or reuse published fields/enum values. Reserve removed numbers and names. Run FILE breaking against the supported baseline; reservations alone do not make deletion FILE-compatible. | review; explicit Buf breaking, not CI |
| API-3 | Use PascalCase types/services/RPCs, lower_snake_case fields/oneofs, UPPER_SNAKE_CASE enum values and zero unspecified. Do not enable enum aliases. Preserve existing value prefixes/ranges. | lint/CI; prefix/range review |
| API-4 | Scope denotes caller input shape. Create/transform scope and optional template are independent fields; core requires a concrete scope and policy. Explicit templates must match scope and policy. | review; consumer validation/tests |
| API-5 | Template `AlgorithmDetails` owns algorithm configuration; requests own application inputs; providers own typed `ProviderOutput`. Extend typed families before using vendor escape hatches. | review; partial consumer tests |
| API-6 | Preserve optional/message/oneof presence. Do not synthesize false/default capability claims for unknown values. | review; consumer tests |
| API-7 | Keep required oneof, enum, field and CEL constraints where appropriate. Generation embeds them; only explicit runtime validation enforces them. Review every tightened constraint as a behavior change. | review; explicit runtime validation/tests |
| API-8 | Preserve full `OperationMetadata`: key version, provider output, API version, user context and digest hash. Prehashed verification takes its hash from metadata. User context is not authenticated identity. | review; consumer tests |
| API-9 | Keep algorithm guarantees separate from implementation assurance. `disabled=false` means enabled; matching excludes disabled instances unless requested. | review; consumer tests |
| API-10 | Public Go/Python bindings publish from api workflows. Provider bindings publish from server provider protos. Do not regenerate public copies in SDK/server `gen/` as a replacement. | CI; workflow/consumer review |
| API-11 | Retain `buf.lock` and review generator/dependency updates explicitly. Routine generation must not silently run `buf dep update`. | review |
| API-12 | Retain XOF/batch bounds and independent negative catalog/validation cases. Run catalog scripts as well as Buf checks when catalog semantics change. | review; local tests, not publication CI |
| API-13 | Treat wire package version, source/binding Git tags and artifact `api_version` separately. Record source SHA/ref in publication review. | CI templates; review |
| R1.6 | Put proto/domain conversion in core, not generated bindings or new server-side conversion layers. | review |
| R1.10 | Do not stage the git-ignored `gen/` tree or `graphify-out/`. Generated-only binding repos are the upstream workflow's publication exception. | review; `api/.gitignore` |
| R3.2 | Check that an added field is consumed or explicitly rejected; never promise silent acceptance as support. | review |
| R4.4 | Every new check gets a negative control that fails, then a byte-for-byte restoration. | review |
| R4.5 | Never weaken existing tests to pass. Changed expectations need a traced behavior change; agents do not edit conformance cases. | review |
| R5.5 | Do not log key bytes, PINs or credentials. Use secret references in provider-instance configuration, not per-operation credential values; the server rejects `CreateKeyRequest.provider_configuration`. | review |
| R6.1 | Comments explain semantics and rationale. Do not add plan/ticket IDs or phase/next-commit notes to code. | review here; no local comment hook |
| R6.6 | Stage explicit paths; do not bypass hooks or amend; push only when asked. Use actual publication checks here, not nonexistent `make ci`. | review |