# Minecraft notes

**When to use:** touching the Minecraft releases.

**Prerequisites:** `kubectl` access; app README in `apps/`.

## Steps

The Bedrock chart's probes are patched by hand (NetherNet transport). **Don't** run
`helm upgrade` on the minecraft releases without re-applying the patch, see the note at the
bottom of `apps/projects/minecraft/values.yaml`.

## Verify

App answers on its URL; pods Ready.

## Undo

See the change rows of the app in [../changes/INDEX.md](../changes/INDEX.md).

## Related

[incidents](../incidents/README.md)
