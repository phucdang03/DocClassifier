"""Pure previews. The caller checks permissions and owns all writes."""

from collections.abc import Iterable


def preview_changes(
    current: Iterable[str],
    current_folder: str | None,
    *,
    matches: bool,
    targets: Iterable[str] = (),
    folder: str | None = None,
) -> dict:
    """Compare canonical label names in a single label set, preserving order."""
    labels = list(current)
    before = dict(folder=current_folder, labels=labels)
    after = dict(folder=current_folder, labels=labels.copy())
    actions = []
    requested = list(dict.fromkeys(name for name in targets if name))
    if not matches:
        state = "clarify"
    else:
        additions = [name for name in requested if name not in labels]
        if additions:
            actions.append("assign_labels")
            after["labels"].extend(additions)
        if folder and folder != current_folder:
            actions.append("move_document")
            after["folder"] = folder
        state = "change" if actions else ("skip" if requested or folder else "read")
    return dict(before=before, after=after, actions=actions, state=state)
