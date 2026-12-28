# AGENTS.md

## About this repo

<!-- Owned by people. Agents propose changes by pull request (factory-knowledge skill). Written from main @ bcf0790 and its code graph. -->

- **Purpose:** The protobuf source of truth for the public Citius API (package `caas.crypto.v1`): seven gRPC services with REST annotations, plus the standard algorithm catalog. It holds no implementation; its workflows generate the Go and Python bindings that the other repos use.
- **Layout:**
  - `proto/services/` - the seven service definitions with HTTP annotations.
  - `proto/messages/` - request and response messages per operation family.
  - `proto/types/` - scopes, templates, algorithm and operation parameters, provider properties.
  - `proto/api.proto` - barrel file that imports everything.
  - `proto/standard_algorithms.json` - the template catalog (data, not schema).
  - `proto/buf.yaml`, `proto/buf.gen.yaml`, `proto/buf.gen.python.yaml` - Buf lint and breaking config, Go and Python generators.
  - `scripts/` - the HTTP route-clash checker `check_http_routes.py` and its tests, the catalog validator and its tests, the Python packager, and `scripts/templates/` (workflows copied into the binding repos).
- **Build and test:** No Makefile.
  - `.github/workflows/check.yml` runs on every pull request and on push to `main` (`.github/workflows/check.yml:7-10`): in `proto/`, `buf lint` and `buf build --exclude-imports -o image.json`; then `python3 -B scripts/test_check_http_routes.py` and `python3 -B scripts/check_http_routes.py image.json`, which fails on two routes with the same HTTP method that match one URL.
  - `.github/workflows/publish-citius-api-go.yml` and `publish-citius-api-python.yml` run on push to `main`, `v*` tags or manual dispatch (`.github/workflows/publish-citius-api-go.yml:10-14`). Both repeat lint and the route check (`.github/workflows/publish-citius-api-go.yml:50-52`), then generate, build, and open a PR to citius-api-go or citius-api-python.
  - Not in CI, run by hand: `python3 -B scripts/validate_standard_algorithms.py` and `python3 -B scripts/test_validate_standard_algorithms.py`.
  - Needs the Buf CLI with network access (remote BSR plugins and deps; CI pins 1.76.0, `.github/workflows/check.yml:29`) and Python 3.12. No protoc, cgo or OpenSSL.
- **Uses / used by:** Uses no agile-crypto repo. Generates citius-api-go and citius-api-python; through them it is used by citius-provider-go, citius-core, citius-server, citius-go-sdk, citius-python-sdk and citius-ui. citius-c-api and citius-rust copy its descriptor and catalog by hand; citius-php generates PHP stubs from a git submodule of the protos. Provider-side protos (`caas.provider.v1`) live in citius-server, not here.
- **Pitfalls:**
  - `gen/` is git-ignored (`.gitignore:1`); never commit generated output. The README layout still lists `gen/` (`README.md:132`).
  - Generate with `buf generate` in `proto/`, as CI does. `proto/build_proto.sh` runs `buf dep update` first (`proto/build_proto.sh:87`), which can change `buf.lock`, and it exits if `protoc` is missing although it does not use it (`proto/build_proto.sh:30`).
  - Go import paths are per directory, e.g. `github.com/agile-crypto/citius-api-go/gen/go/types` (`proto/types/common.proto:7`); the Buf `PACKAGE_DIRECTORY_MATCH` lint rule is off on purpose (`proto/buf.yaml:16`). Do not run `proto/add_go_package.sh`: it writes an old `github.ibm.com` path (`proto/add_go_package.sh:31`).
  - A new or changed `google.api.http` route must not clash with an existing one; `check_http_routes.py` fails closed (exit 2) on a template it cannot parse (`scripts/check_http_routes.py:12-13`). Custom verbs such as `POST /v1/verify:publickey` (`proto/services/crypto_service.proto:138`) are how two RPCs share a path prefix.
  - `FILE` breaking rules are configured (`proto/buf.yaml:5-7`) but no workflow runs `buf breaking`. Run it yourself on a branch: `buf breaking --against '../.git#ref=main,subdir=proto'` from `proto/`.
  - Trust the `.proto` files over prose: the README RPC counts for `CryptoService` (12) and `CryptoPolicyService` (7) are out of date (`README.md:57`, `README.md:60`); the protos define 13 and 8.
  - Merging to `main` does not release: consumers pin tags or commits of the generated repos, and the latest tag here is `v0.3.0`.
- **Ask the graph:** The graph covers only `scripts/` and the Markdown docs; it does not index the 30 `.proto` files (`graphify-out/GRAPH_REPORT.md`, "Unclassified"). For the schema, read `proto/services/*.proto` first, then the `messages/` and `types/` files they import.
  - `graphify query "route clash checker" --budget 1500`
  - `graphify query "how are python bindings packaged" --budget 1500`
  - `graphify explain "validate()"` (the catalog validator in `scripts/validate_standard_algorithms.py`)
  - `graphify-out/` is not in `.gitignore`; never commit it.
