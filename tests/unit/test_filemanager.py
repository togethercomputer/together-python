"""Tests for DownloadManager size-mismatch detection.

Regression for: https://github.com/togethercomputer/together-python/issues/497
DownloadError was constructed but never raised, so a truncated download was
moved into place as a valid file with no warning.
"""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from requests.structures import CaseInsensitiveDict

from together.error import DownloadError


def _make_download_manager():
    from together.filemanager import DownloadManager

    client = MagicMock()
    client.api_key = "test-key"
    return DownloadManager(client=client)


def _mock_response(
    body: bytes, claimed_size: int | None, content_encoding: str | None = None
):
    """Build a mock requests.Response that streams `body`."""
    response = MagicMock()
    response.raise_for_status = MagicMock()
    response.iter_content = MagicMock(return_value=iter([body]))
    response.headers = CaseInsensitiveDict()
    if claimed_size is not None:
        response.headers["Content-Length"] = str(claimed_size)
    if content_encoding is not None:
        response.headers["Content-Encoding"] = content_encoding
    return response


class TestDownloadSizeMismatch:
    def _run(
        self,
        tmp_path: Path,
        body: bytes,
        file_size: int,
        content_encoding: str | None = None,
    ):
        """Call dm.download() with a fake HTTP response and return (path, size)."""
        dm = _make_download_manager()
        output_path = tmp_path / "out.bin"
        response = _mock_response(body, file_size, content_encoding)

        with (
            patch("together.filemanager.api_requestor.APIRequestor") as MockRequestor,
            patch.object(
                dm, "get_file_metadata", return_value=(output_path, file_size)
            ),
        ):
            mock_req = MagicMock()
            mock_req.request_raw.return_value = response
            MockRequestor.return_value = mock_req
            return (
                dm.download("http://example.com/f.bin", str(output_path)),
                output_path,
            )

    def test_size_match_succeeds(self, tmp_path):
        """A download whose size matches Content-Length succeeds and writes the file."""
        body = b"hello world"
        (path, _), output_path = self._run(tmp_path, body, file_size=len(body))
        assert output_path.exists()
        assert output_path.read_bytes() == body

    def test_size_mismatch_raises_download_error(self, tmp_path):
        """A download shorter than Content-Length raises DownloadError.

        Regression: previously DownloadError was constructed but not raised, so the
        corrupt partial file was silently moved to the output path.
        """
        body = b"hi"  # 2 bytes received
        claimed = 999  # server claims 999 bytes

        with pytest.raises(DownloadError):
            self._run(tmp_path, body, file_size=claimed)

        # The corrupt file must NOT end up at the final output path
        output_path = tmp_path / "out.bin"
        assert (
            not output_path.exists()
        ), "DownloadManager must not move a size-mismatched file to the output path"

    def test_no_content_length_does_not_raise(self, tmp_path):
        """When file_size is 0 (Content-Length absent), no error is raised."""
        body = b"partial data with unknown length"
        result, output_path = self._run(tmp_path, body, file_size=0)
        assert output_path.exists()

    def test_content_encoded_download_does_not_raise(self, tmp_path):
        """With Content-Encoding (e.g. gzip), iter_content yields decoded bytes, so
        their count differs from the encoded Content-Length; that is not an error."""
        body = b"decoded body, longer than the compressed transfer"
        _, output_path = self._run(
            tmp_path, body, file_size=20, content_encoding="gzip"
        )
        assert output_path.read_bytes() == body
