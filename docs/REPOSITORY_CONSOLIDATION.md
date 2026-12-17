# Repository consolidation

`Sovereign-Stitch-JGA` is the canonical repository. The history of
`jga_copilot_pack` is preserved by the merge commit whose second parent is
`294148a833d5aab799156b23a7eb5b417435e383`.

The repositories have unrelated Git roots. Their overlapping files contain
divergent implementations, so this consolidation retains the canonical
repository's working tree rather than replacing it with the older pack copy.
The source history remains reachable for review and recovery.

The pack's `tsconfig.build.json` was not copied: its package scripts do not
reference it, and importing an unused build configuration would not consolidate
an active behavior.
