# 04: All three replacement types, in the fixed pass order

**What to build:** a user can normalize with any combination of `abbreviation`, `archaic` and `variant-spelling`, all on by default. The enabled types run as separate passes in the fixed order abbreviation → archaic → variant-spelling, each on the previous pass's output. When a replacement builds on text an earlier replacement produced, the change log links the two, so the user can follow a form from the original to its final shape.

See the spec, **Implementation Decisions → Passes** and **→ Change log**.

**Blocked by:** 02 (Normalize abbreviations end to end, with a change log)

**Status:** ready-for-agent

- [ ] The archaic and variant-spelling types work like abbreviation, each with its own bundled lexicon and its own user-lexicon override.
- [ ] All three types are enabled by default. Any combination can be enabled, and a disabled type's pass is skipped while the others keep their relative order.
- [ ] Passes run in the fixed order abbreviation → archaic → variant-spelling, each matching against the previous pass's output.
- [ ] A record from a later pass that falls inside text produced by an earlier replacement links to that earlier record. Its positions are the earlier replacement's span in the original text.
- [ ] The round-trip helper still reproduces the original text exactly, including when passes chain.
- [ ] One chained-pass test uses real entries from the bundled lexicons: an abbreviation (or archaic) target that is also a variant-spelling source.
- [ ] Tests cover each type on its own, each type toggle, and the pass order.
