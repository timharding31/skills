---
name: show-me
description: Explain the current topic visually with pseudocode, call trees, file trees, shape diffs, Mermaid, or one focused Artifact.
user_invocable: true
disable-model-invocation: true
---

Adapted from HumanLayer's show-me (https://github.com/humanlayer/skills/blob/main/plugins/show-me/skills/show-me/SKILL.md).

Explain the current topic visually. Skip the preamble and keep prose short. Pick the smallest view that makes the key point clear.

## Views

- Logic or an algorithm as pseudocode:

```text
on(reconcile)
  if desired == observed
    return
  apply delta
  requeue after backoff
```

- Runtime control flow as a call tree:

```text
CreateVM
  validateQuota
  reserveCapacity
    pickHost
  enqueueProvision
```

- Package or file responsibility as a shallow file tree:

```text
internal/
├── api/          # parses and validates requests
├── scheduler/    # picks hosts
└── store/        # owns persistence
```

- A type, schema, or API contract when the data shape is the point:

```go
type Reservation struct {
    HostID    string
    ExpiresAt time.Time
}
```

- UI structure as a component tree, with the state and package boundaries that matter:

```text
<InstancesPage> (web/src/routes/instances.tsx)
  useInstances()
  <InstanceTable>
    <StatusBadge> (packages/ui)
```

- Interaction or data flow between components with Mermaid:

```mermaid
sequenceDiagram
    participant API
    participant Scheduler
    participant Host
    API->>Scheduler: reserve(vm)
    Scheduler->>Host: claim slot
    Host-->>Scheduler: ack
```

- `diff` when the point is what changes and the surrounding shape already exists. Use the same kind of view as above, with `+`/`-` lines:

```diff
 CreateVM
   validateQuota
   reserveCapacity
+    checkHostDrain
     pickHost
-  enqueueProvision
+  enqueueProvision
+    emitAuditEvent
```

```diff
 internal/
 ├── api/
-└── store.go
+└── store/
+    ├── reservations.go
+    └── migrations/
```

- The whole block, not a diff, when most of it is new, when a diff would hide ownership or order, or when the user needs a target shape to copy.

- An Artifact for a UI, a layout, a side-by-side state comparison, or anything too dense for Mermaid. Make one focused page: a diagram, an infographic, or a short deck. Use real labels and data, and match the product's look when it has one. Publish it with the Artifact tool. Do not `open` a local HTML file; the sandbox blocks it.

## Guidance

Put each view next to the one or two lines of text it supports. Keep only the calls, files, types, states, and boundaries needed to answer the current question or settle the current decision.

Use one view, or a few. Do not use all of them.
