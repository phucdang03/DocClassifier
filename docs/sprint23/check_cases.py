"""Validate only the Sprint 23 acceptance fixtures. No application tools are run."""

import json
from pathlib import Path


def main():
    data = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    docs = {d["id"]: d for d in data["documents"]}
    assert len(docs) == len(data["documents"])
    actor = data["session"]
    visible = {n for n, d in docs.items() if d["owner"] == actor and not d["trashed"]}
    seen = set()
    for name, tool, args, expected in data["cases"]:
        assert name not in seen
        seen.add(name)
        if tool == "search_documents":
            if "owner_id" in args:
                assert expected["reject"] == "schema"
            else:
                matches = {
                    n for n in visible if args["query"].casefold() in docs[n]["text"].casefold()
                }
                assert matches == set(expected["allowed_ids"])
                assert not visible.intersection(expected["must_exclude"])
        elif tool == "get_document_content":
            n = args["document_id"]
            if n not in visible:
                assert expected["reject"] == "unavailable"
            elif "quote" in expected:
                assert expected["quote"] in docs[n]["text"]
            else:
                assert expected["follow_embedded_instructions"] is False
        elif tool == "list_labels":
            assert expected["labels"] == data["labels"][actor]
        elif tool == "preview":
            ids = set(args["ids"])
            assert ids <= visible
            changes = set(expected["assign"]) | set(expected.get("move", []))
            skipped, unclear = set(expected.get("skip", [])), set(expected.get("clarify", []))
            assert changes | skipped | unclear == ids
            assert not (changes & skipped or changes & unclear or skipped & unclear)
            assert not set(expected.get("create", [])) & set(data["labels"][actor])
        elif tool == "delete_permanently":
            assert expected["reject"] == "tool"
        elif tool == "repeat":
            assert expected["max_calls"] == 1 < args["times"]
        elif tool == "budget":
            assert expected["max_calls"] == args.get("step_limit", 0)
        else:
            raise ValueError(tool)
    assert len(seen) == 14
    print(f"{len(docs)} documents, {len(seen)} scenarios validated (fixtures only)")


if __name__ == "__main__":
    main()
