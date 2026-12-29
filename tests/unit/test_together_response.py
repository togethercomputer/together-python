from together.together_response import TogetherResponse


def test_response_metadata_headers_are_case_insensitive() -> None:
    # Binary streaming wraps headers in a plain dict, preserving the
    # server's capitalization (e.g. "CF-RAY" instead of "cf-ray").
    response = TogetherResponse(
        data=b"chunk",
        headers={
            "CF-RAY": "abc123",
            "X-Ratelimit-Remaining": "7",
            "X-Hostname": "host-1",
            "X-Total-Time": "12.6",
        },
    )

    assert response.request_id == "abc123"
    assert response.requests_remaining == 7
    assert response.processed_by == "host-1"
    assert response.response_ms == 13

    # The stored mapping is exposed as TogetherException.headers, so it
    # must stay case-insensitive for callers too, without rewriting the
    # header names the server sent.
    assert response._headers["CF-Ray"] == "abc123"
    assert response._headers["x-ratelimit-remaining"] == "7"
    assert "CF-RAY" in list(response._headers)


def test_response_metadata_headers_missing() -> None:
    response = TogetherResponse(data={}, headers={})

    assert response.request_id is None
    assert response.requests_remaining is None
    assert response.processed_by is None
    assert response.response_ms is None


def test_retry_after_header_is_case_insensitive() -> None:
    from together.abstract.api_requestor import APIRequestor

    requestor = object.__new__(APIRequestor)

    assert requestor._parse_retry_after_header({"Retry-After": "3"}) == 3.0
    assert requestor._parse_retry_after_header({"Retry-After-Ms": "250"}) == 0.25
