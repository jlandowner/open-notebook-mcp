import asyncio

import pytest

from open_notebook_mcp import server


@pytest.mark.parametrize(("offset", "expected"), [(1, [1, 2]), (3, [3]), (5, [])])
@pytest.mark.parametrize("paginated", [True, False])
def test_list_notes_page(monkeypatch, offset, expected, paginated):
    async def request(method, endpoint, *, params):
        assert (method, endpoint) == ("GET", "/api/notes")
        assert params["notebook_id"] == "notebook:abc"
        notes = [{"id": i} for i in range(4)]
        if paginated:
            start = params["offset"]
            return notes[start:start + params["limit"]]
        return notes

    monkeypatch.setattr(server, "make_request", request)
    page = asyncio.run(server.list_notes("notebook:abc", limit=2, offset=offset))
    assert [n["id"] for n in page["notes"]] == expected
    assert page["count"] == len(expected)
