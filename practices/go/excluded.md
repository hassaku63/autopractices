# Excluded from go

Ideas considered and rejected, so they are not proposed again. One line each: the idea, the reason, and the issue or pull request. A line may end with "Reconsider when:" and the condition that reopens it; when the condition holds, remove the line and propose the idea as a candidate. "General knowledge" is a reason only when the line says what shows that models already follow the practice without being told; a bare label is not a reason.

- Range over integers (Go 1.22) as its own item: folded into go-range-over-func-iterators to avoid a near-trivial standalone item. (#15)
- new(expr) (Go 1.26): confirmed in go1.26 release notes, but it is a convenience with no common wrong pattern to correct beyond "use a helper ptr function"; weak as a practice. (#15)
- go fix modernizers (Go 1.26/1.27): useful tooling, but the release notes do not list which rewrites exist in enough detail to state a precise practice; revisit when the promised blog posts are opened. (#15)
- go.mod ignore directive (Go 1.25): niche; few agents would get it wrong in a way that matters. (#15)
- stdversion vet check in go test (Go 1.27): supports go-mod-go-line-is-minimum but is a single tool behavior, not a practice on its own. (#15)
- Generic type aliases (Go 1.23 preview / later): preview-gated in 1.23; did not open later notes on its final status, so not cited. (#15)
- encoding/json/v2 (GOEXPERIMENT in Go 1.25): experimental, status may change; not a stable practice. (#15)
